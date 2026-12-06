#!/usr/bin/env bash
# Usage: mix_and_mux.sh video.mp4 voiceover.(mp3|wav) bed.wav out.mp4
# Duck the bed under narration and normalize the timed mix before AAC encoding.
set -euo pipefail
export LC_ALL=C

fail() { printf 'mix_and_mux: %s\n' "$*" >&2; exit 1; }
[[ $# -eq 4 ]] || fail "Usage: mix_and_mux.sh video.mp4 voiceover.(mp3|wav) bed.wav out.mp4"

duration=$(ffprobe -v error -select_streams v:0 -show_entries stream=duration \
  -of default=noprint_wrappers=1:nokey=1 -i "$1") || fail "Cannot probe video duration"
[[ $duration =~ ^[0-9]+([.][0-9]+)?$ && $duration =~ [1-9] ]] || fail "Video must have a known positive duration"

scratch=$(mktemp -d "$(dirname -- "$4")/.mix-and-mux.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
base="[0:a:0]aresample=48000,aformat=channel_layouts=mono,asetpts=N/SR/TB,apad,atrim=duration=$duration,asplit[v1][v2];"
base+="[1:a:0]aresample=48000,aformat=channel_layouts=mono,asetpts=N/SR/TB,apad,atrim=duration=$duration[b];"
base+="[b][v1]sidechaincompress=threshold=0.035:ratio=6:attack=15:release=250[bd];"
base+="[v2][bd]amix=inputs=2:duration=first:normalize=0,"
target='loudnorm=I=-14:TP=-1.0:LRA=7'

loudness_fields() {
  python3 - "$1" "$2" <<'PY'
import json
import math
from pathlib import Path
import re
import sys

report = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
matches = re.findall(r'\{\s*"input_i".*?\}', report, re.S)
if not matches:
    sys.exit("No loudness measurements in FFmpeg output")
data = json.loads(matches[-1])
try:
    values = [float(data[field]) for field in sys.argv[2].split(",")]
except (KeyError, ValueError) as error:
    sys.exit(f"Invalid loudness report: {error}")
if not all(math.isfinite(value) for value in values):
    sys.exit("Audio is too quiet to normalize or measure")
print(" ".join(f"{value:.3f}" for value in values))
PY
}

if ! ffmpeg -nostdin -hide_banner -nostats -xerror -i "$2" -i "$3" \
  -filter_complex "${base}${target}:print_format=json[a]" -map '[a]' -f null - \
  2>"$scratch/measure.log"; then
  cat "$scratch/measure.log" >&2
  fail "Could not analyze the mix"
fi
metrics=$(loudness_fields "$scratch/measure.log" 'input_i,input_tp,input_lra,input_thresh,target_offset') \
  || fail "Could not read loudness measurements"
read -r integrated peak range threshold offset <<< "$metrics"
normalize="$target:measured_I=$integrated:measured_TP=$peak:measured_LRA=$range:measured_thresh=$threshold:offset=$offset"
correction=0
for attempt in 1 2 3; do
  ffmpeg -nostdin -v error -y -xerror -i "$2" -i "$3" \
    -filter_complex "${base}${normalize},volume=${correction}dB[a]" \
    -map '[a]' -ar 48000 -c:a aac -b:a 192k "$scratch/mix.m4a"
  if ! ffmpeg -nostdin -hide_banner -nostats -xerror -i "$scratch/mix.m4a" \
    -map 0:a:0 -af "$target:print_format=json" -f null - 2>"$scratch/verify.log"; then
    cat "$scratch/verify.log" >&2
    fail "Could not analyze encoded AAC"
  fi
  encoded_peak=$(loudness_fields "$scratch/verify.log" 'input_tp') || fail "Could not read encoded true peak"
  if awk -v peak="$encoded_peak" 'BEGIN { exit !(peak <= -1.0) }'; then
    break
  fi
  (( attempt < 3 )) || fail "Encoded AAC still exceeds -1.0 dBTP ($encoded_peak dBTP)"
  # Reserve a small extra margin if the codec adds true-peak overshoot.
  correction=$(awk -v gain="$correction" -v peak="$encoded_peak" \
    'BEGIN { printf "%.3f", gain - (peak + 1.0) - 0.15 }')
done

ffmpeg -nostdin -v error -xerror -i "$1" -i "$scratch/mix.m4a" \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -preset veryfast -crf 24 -pix_fmt yuv420p \
  -c:a copy -movflags +faststart "$scratch/final.mp4"
mv -f -- "$scratch/final.mp4" "$4"
