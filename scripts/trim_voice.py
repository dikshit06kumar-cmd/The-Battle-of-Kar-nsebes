"""Shorten quiet gaps in narration with sample-accurate FFmpeg crossfades."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


RATE = 48000
FADE = 192  # 4 ms at RATE
EDGE = 2400  # 50 ms at RATE
MIN_PAUSE = 9600  # 200 ms at RATE
BATCH_SIZE = 48
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
SILENCE_EVENT = re.compile(rf"silence_(start|end):\s*({NUMBER})(?:\s*\|\s*silence_duration:\s*({NUMBER}))?")


def checked_run(*command):
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise ValueError(f"{command[0]} exited with status {error.returncode}: {error.stderr.strip()}") from error


def audio_duration(path):
    """Use stream ticks when available to preserve the exact PCM sample count."""
    output = checked_run(
        "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
        "stream=duration_ts,time_base,duration:format=duration", "-of", "json", str(path),
    )
    data = json.loads(output.stdout)
    streams = data.get("streams", [])
    if not streams:
        raise ValueError(f"No audio stream in {path}")
    stream = streams[0]
    if all(stream.get(field) not in (None, "N/A") for field in ("duration_ts", "time_base")):
        duration = Fraction(stream["duration_ts"]) * Fraction(stream["time_base"])
        if duration > 0:
            return duration
    for value in (stream.get("duration"), data.get("format", {}).get("duration")):
        if value not in (None, "N/A") and Fraction(value) > 0:
            return Fraction(value)
    raise ValueError(f"No positive audio duration in {path}")


def parse_silences(log, duration):
    intervals = []
    pending = None
    for kind, value, length in SILENCE_EVENT.findall(log):
        stamp = float(value)
        if kind == "start":
            pending = stamp if pending is None else min(pending, stamp)
            continue
        if pending is not None:
            intervals.append((pending, stamp))
        elif length:
            intervals.append((stamp - float(length), stamp))
        pending = None
    if pending is not None:
        intervals.append((pending, duration))

    result = []
    for start, end in sorted(intervals):
        start = 0.0 if start <= 0.000001 else start
        end = duration if end >= duration - 0.000001 else end
        if start >= end:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def detect_silences(path, duration, minimum):
    result = checked_run(
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-i", str(path),
        "-map", "0:a:0", "-af",
        f"aformat=channel_layouts=mono,asetpts=N/SR/TB,silencedetect=n=-40dB:d={minimum}",
        "-f", "null", "-",
    )
    return parse_silences(result.stderr, float(duration))


def keep_segments(intervals, total):
    cuts = []
    for start, end in intervals:
        pause = end - start
        if start == 0 and end == total:
            raise ValueError("Voiceover is silent at the detection threshold (-40 dBFS)")
        if start == 0 and pause > EDGE:
            cuts.append((0, end - EDGE, "leading"))
        elif end == total and pause > EDGE:
            cuts.append((start + EDGE, total, "trailing"))
        elif start > 0 and end < total and pause >= MIN_PAUSE:
            target = EDGE * 2 + (3 * (pause - EDGE * 2) + 5) // 10
            # Retain an extra FADE samples, which the crossfade will overlap.
            removed = pause - target - FADE
            left = start + (target + FADE) // 2
            cuts.append((left, left + removed, "pause"))
    segments = []
    cursor = 0
    for start, end, _ in cuts:
        if cursor < start:
            segments.append((cursor, start))
        cursor = end
    if cursor < total:
        segments.append((cursor, total))
    return segments, cuts


def render_batch(source, segments, output, fade_in, fade_out):
    # Seek in the fixed-rate PCM first, then trim in sample coordinates.
    origin = segments[0][0]
    # One sample on either side of FFmpeg's microsecond precision is
    # distinguishable at 48 kHz. PCM seeking rounds this time to the sample.
    start_at = f"{origin / RATE:.6f}"
    count = len(segments)
    branches = "".join(f"[s{i}]" for i in range(count))
    filters = [f"[0:a]asplit={count}{branches}"] if count > 1 else []
    for i, (start, end) in enumerate(segments):
        src = f"[s{i}]" if count > 1 else "[0:a]"
        chain = f"{src}atrim=start_sample={start-origin}:end_sample={end-origin},asetpts=N/SR/TB"
        fade = min(FADE, (end - start) // 2)
        if i == 0 and fade_in and fade:
            chain += f",afade=t=in:ns={fade}"
        if i == count - 1 and fade_out and fade:
            chain += f",afade=t=out:ss={end-start-fade}:ns={fade}"
        filters.append(chain + f"[p{i}]")
    current = "[p0]"
    for i in range(1, count):
        previous_length = segments[i - 1][1] - segments[i - 1][0]
        next_length = segments[i][1] - segments[i][0]
        length = min(FADE, previous_length // 2, next_length // 2)
        # Internal boundaries have at least half a retained pause on each side.
        if length != FADE:
            raise ValueError("Insufficient samples around an internal pause cut")
        filters.append(f"{current}[p{i}]acrossfade=ns={length}:c1=tri:c2=tri[j{i}]")
        current = f"[j{i}]"
    checked_run(
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_complex_threads", "1",
        "-ss", start_at, "-i", str(source), "-filter_complex", ";".join(filters),
        "-map", current, "-c:a", "pcm_s16le", str(output),
    )


def render_trim(source, segments, destination, total):
    # Bound graph size for long narrations. Split a kept region at the batch
    # boundary so a crossfade is never replaced by a hard join across a cut.
    remaining = list(reversed(segments))
    batches = []
    while len(remaining) > BATCH_SIZE:
        batch = [remaining.pop() for _ in range(BATCH_SIZE - 1)]
        start, end = remaining.pop()
        split = (start + end) // 2
        batch.append((start, split))
        batches.append(batch)
        remaining.append((split, end))
    batches.append(list(reversed(remaining)))

    parts = []
    for i, batch in enumerate(batches):
        part = destination if len(batches) == 1 else destination.parent / f"part-{i:04d}.wav"
        render_batch(
            source, batch, part,
            i == 0 and batch[0][0] > 0,
            i == len(batches) - 1 and batch[-1][1] < total,
        )
        parts.append(part)
    if len(parts) > 1:
        manifest = destination.parent / "parts.ffconcat"
        manifest.write_text("".join(f"file '{part.name}'\n" for part in parts), encoding="utf-8")
        checked_run(
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "concat", "-i",
            str(manifest), "-map", "0:a:0", "-c:a", "copy", str(destination),
        )


def trim_voice(source, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".trim-voice-", dir=out_dir) as scratch:
        scratch = Path(scratch)
        normalized = scratch / "source.wav"
        checked_run(
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(source),
            "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le",
            str(normalized),
        )
        duration = audio_duration(normalized)
        total = round(duration * RATE)
        intervals = [
            (round(start * RATE), round(end * RATE))
            for start, end in detect_silences(normalized, duration, 0.049)
        ]
        segments, cuts = keep_segments(intervals, total)
        output = scratch / "voiceover-trimmed.wav"
        overlap = FADE * sum(kind == "pause" for _, _, kind in cuts)
        expected = sum(end - start for start, end in segments) - overlap
        if not cuts:
            normalized.rename(output)
        else:
            render_trim(normalized, segments, output, total)
        actual = audio_duration(output) * RATE
        if actual != expected:
            raise ValueError(f"Trimmed WAV has {actual} samples; expected {expected}")

        manifest = {
            "sample_rate": RATE, "input_samples": total, "output_samples": expected,
            "input_duration": total / RATE, "output_duration": expected / RATE,
            "crossfade_samples": FADE,
            "cuts": [
                {
                    "kind": kind, "start_sample": start, "end_sample": end,
                    "start": start / RATE, "end": end / RATE,
                    "overlap_samples": FADE if kind == "pause" else 0,
                }
                for start, end, kind in cuts
            ],
        }
        metadata = scratch / "cuts.json"
        metadata.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        output.replace(out_dir / output.name)
        metadata.replace(out_dir / metadata.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        trim_voice(args.source, args.out_dir)
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(1, f"trim_voice: {error}\n")


if __name__ == "__main__":
    main()
