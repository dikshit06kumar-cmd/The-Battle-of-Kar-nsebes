#!/usr/bin/env bash
# Replace frames [start_frame, end_frame) with a same-size, same-fps insert.
# Usage: splice.sh board.mp4 insert.mp4 start_frame end_frame out.mp4
set -euo pipefail

fail() { printf 'splice: %s\n' "$*" >&2; exit 1; }

[[ $# -eq 5 ]] || fail "Usage: splice.sh board.mp4 insert.mp4 start_frame end_frame out.mp4"
[[ $3 =~ ^[0-9]{1,9}$ && $4 =~ ^[0-9]{1,9}$ ]] || fail "Frame indices must be nonnegative integers"
start=$((10#$3))
end=$((10#$4))
(( end > start )) || fail "End frame must follow start frame"

video_info() {
  ffprobe -v error -select_streams v:0 -count_frames \
    -show_entries stream=width,height,r_frame_rate,nb_read_frames \
    -of csv=p=0 -i "$1"
}

board_info=$(video_info "$1") || fail "Cannot probe board video"
insert_info=$(video_info "$2") || fail "Cannot probe insert video"
IFS=, read -r width height rate frames <<< "$board_info"
IFS=, read -r insert_width insert_height insert_rate insert_frames <<< "$insert_info"

[[ $frames =~ ^[0-9]+$ && $insert_frames =~ ^[0-9]+$ && $rate =~ ^[1-9][0-9]*/[1-9][0-9]*$ ]] \
  || fail "Could not read video frame count or frame rate"
(( end <= frames )) || fail "Frame range exceeds the board's $frames frames"
(( insert_frames == end - start )) \
  || fail "Insert has $insert_frames frames, expected $((end - start)) for [$start, $end)"
[[ $width == "$insert_width" && $height == "$insert_height" && $rate == "$insert_rate" ]] \
  || fail "Board and insert must have the same dimensions and frame rate"

graph='[1:v:0]setpts=PTS-STARTPTS,setsar=1[insert];'
inputs='[insert]'
parts=1
if (( start > 0 )); then
  graph+="[0:v:0]trim=end_frame=$start,setpts=PTS-STARTPTS,setsar=1[before];"
  inputs="[before]$inputs"
  parts=$((parts + 1))
fi
if (( end < frames )); then
  graph+="[0:v:0]trim=start_frame=$end,setpts=PTS-STARTPTS,setsar=1[after];"
  inputs+='[after]'
  parts=$((parts + 1))
fi
graph+="${inputs}concat=n=$parts:v=1:a=0,settb=AVTB,setpts=N/(($rate)*TB)[v]"

scratch=$(mktemp -d "$(dirname -- "$5")/.splice.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
ffmpeg -nostdin -v error -xerror -i "$1" -i "$2" -filter_complex "$graph" \
  -map '[v]' -r "$rate" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p "$scratch/spliced.mp4"
result=$(video_info "$scratch/spliced.mp4") || fail "Cannot probe spliced video"
IFS=, read -r result_width result_height result_rate result_frames <<< "$result"
[[ $result_frames == "$frames" && $result_width == "$width" && $result_height == "$height" && $result_rate == "$rate" ]] \
  || fail "Spliced video has $result_frames frames at $result_rate, expected $frames at $rate"
mv -f -- "$scratch/spliced.mp4" "$5"
