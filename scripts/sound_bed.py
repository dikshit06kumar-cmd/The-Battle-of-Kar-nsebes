"""Kaz Documentary drone, pulse and softened synthetic effects (no downloads).

Usage: python3 sound_bed.py cues.json out.wav
cues.json = {"duration": 92.6, "whoosh": [..s], "type": [[start_s, n_chars], ...],
             "thud": [..s], "shot": [..s], "scratch": [[start_s, dur_s], ...],
             "tension": [..s peaks], "film": [[start_s, end_s], ...], "engine": [[start_s, end_s], ...]}
"""
import argparse
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile
import wave

import numpy as np


RATE = 48000
EDGE = 144  # 3 ms
BLOCK = 4 * RATE
MAX_PEAK = 0.22


def validate_cues(cues):
    def number(value, label):
        if type(value) not in (float, int) or not math.isfinite(value):
            raise ValueError(f"{label} must be a finite number")
        return value

    if not isinstance(cues, dict):
        raise ValueError("Cue sheet must be a JSON object")
    duration = number(cues.get("duration"), "duration")
    if duration < 1 / RATE:
        raise ValueError("duration must contain at least one 48 kHz sample")
    end = round(duration * RATE)
    result = {"duration": end}
    for key in ("whoosh", "type", "thud", "shot", "scratch", "tension", "film", "engine"):
        entries = cues.get(key, [])
        if not isinstance(entries, list):
            raise ValueError(f"{key} must be a list")
        result[key] = []
        for i, entry in enumerate(entries):
            label = f"{key}[{i}]"
            paired = key in {"type", "scratch", "film", "engine"}
            if paired and (not isinstance(entry, list) or len(entry) != 2):
                raise ValueError(f"{label} must contain two values")
            at = number(entry[0] if paired else entry, label)
            if not 0 <= at <= duration:
                raise ValueError(f"{label} starts outside the bed")
            start = min(end, round(at * RATE))
            if not paired:
                result[key].append(start)
                continue
            if key == "type":
                characters = entry[1]
                if type(characters) is not int or characters < 0:
                    raise ValueError(f"{label} character count must be a nonnegative integer")
                result[key].append((start, min(characters, math.ceil((end - start) * 22 / RATE))))
                continue
            bound = number(entry[1], label)
            until = at + bound if key == "scratch" else bound
            if until <= at:
                raise ValueError(f"{label} must have a positive duration")
            result[key].append((start, round(min(until, duration) * RATE)))
    return result


def edge_ramp(t, length):
    fade = max(1, min(EDGE, length // 2))
    slope = np.minimum(t, length - 1 - t) / fade
    return np.sin(np.pi / 2 * np.clip(slope, 0, 1)) ** 2


def noise_band(signal, low, high):
    frequency = np.fft.rfftfreq(len(signal), 1 / RATE)
    ramp_up = np.clip((frequency - low / 2) / (low / 2), 0, 1)
    ramp_down = np.clip((high - frequency) / (high * 0.35), 0, 1)
    spectrum = np.fft.rfft(signal) * ramp_up * ramp_down
    return np.fft.irfft(spectrum, n=len(signal)).astype(np.float32)


def unit_peak(signal):
    return signal / max(1e-8, float(np.max(np.abs(signal))))


def add_cue(mix, waveform, start, gain):
    count = min(len(waveform), len(mix) - start)
    if count > 0:
        mix[start:start + count] += waveform[:count] * gain * edge_ramp(np.arange(count), count)


def window_blocks(start, stop):
    for first in range(start, stop, BLOCK):
        last = min(stop, first + BLOCK)
        index = np.arange(first - start, last - start)
        yield slice(first, last), index, edge_ramp(index, stop - start)


def add_noise_window(mix, rng, start, end, low, high, gain, flutter=0):
    margin = 960
    left = rng.standard_normal(margin)
    head = rng.standard_normal(margin)
    for area, offsets, envelope in window_blocks(start, end):
        count = len(offsets)
        if count >= margin:
            body = np.concatenate((head, rng.standard_normal(count - margin)))
            ahead = rng.standard_normal(margin)
        else:
            body = head[:count]
            ahead = np.concatenate((head[count:], rng.standard_normal(count)))
        noise = noise_band(np.concatenate((left, body, ahead)), low, high)[margin:margin + count]
        if flutter:
            envelope *= 0.75 + 0.25 * np.sin(2 * np.pi * flutter * offsets / RATE)
        mix[area] += gain * noise * envelope
        left = np.concatenate((left, body))[-margin:]
        head = ahead


def synthesize(cues):
    count = cues["duration"]
    duration = count / RATE
    rng = np.random.default_rng(3)
    mix = np.empty(count, dtype=np.float32)
    for start in range(0, count, BLOCK):
        stop = min(count, start + BLOCK)
        t = np.arange(start, stop) / RATE
        modulation = 2 * np.sin(2 * np.pi * 0.07 * t)
        pad = sum(
            gain * np.sin(2 * np.pi * frequency * t + modulation)
            for frequency, gain in ((55, 1), (65.4, .6), (82.4, .5), (110, .35), (130.8, .2))
        )
        pad *= (0.5 + 0.5 * np.sin(2 * np.pi * t / 23) ** 2)
        pad *= np.clip(t / 3, 0, 1) * np.clip((duration - t) / 2.5, 0, 1)
        swells = np.zeros(len(t))
        for point in cues["tension"]:
            center = point / RATE
            if t[0] - 15 <= center <= t[-1] + 15:
                swells += np.exp(-((t - center) / 5) ** 2)
        mix[start:stop] = 0.034 * pad * (1 + 0.45 * np.minimum(swells, 1))

    pulse_time = np.arange(RATE // 4) / RATE
    pulse = np.sin(2 * np.pi * 48 * pulse_time) * np.exp(-pulse_time * 18)
    for at in np.arange(15, duration - 2, 1.25):
        add_cue(mix, pulse, round(at * RATE), 0.035)

    def burst(seconds, low, high):
        length = round(seconds * RATE)
        margin = min(960, length)
        raw = rng.standard_normal(length + 2 * margin)
        return noise_band(raw, low, high)[margin:margin + length]

    whoosh = unit_peak(burst(.6, 90, 1200)) * np.sin(np.linspace(0, np.pi, int(.6 * RATE))) ** 2
    t = np.arange(int(1.2 * RATE)) / RATE
    thud = np.sin(2 * np.pi * (42 * t + 9 * (1 - np.exp(-6 * t)))) * np.exp(-t * 10)
    thud += 0.18 * burst(1.2, 60, 600) * np.exp(-t * 45)
    shot = 0.65 * np.sin(2 * np.pi * 56 * t) * np.exp(-t * 11)
    shot += 0.5 * burst(1.2, 90, 1500) * np.exp(-t * 20)
    for key, waveform, gain in (
        ("whoosh", whoosh, .045), ("thud", unit_peak(thud), .080), ("shot", unit_peak(shot), .083),
    ):
        for at in cues[key]:
            add_cue(mix, waveform, at, gain)

    click_time = np.arange(round(.030 * RATE)) / RATE
    clicks = [unit_peak(burst(.030, 180, 2300)) * np.exp(-click_time * 135) for _ in range(8)]
    for start, characters in cues["type"]:
        for i in range(characters):
            add_cue(mix, clicks[i % len(clicks)], start + round(i * RATE / 22), .023)
    for start, end in cues["scratch"]:
        add_noise_window(mix, rng, start, end, 140, 2200, .029, flutter=13)

    clatter_time = np.arange(round(.015 * RATE)) / RATE
    clatters = [unit_peak(burst(.015, 150, 1600)) * np.exp(-clatter_time * 190) for _ in range(6)]
    for start, end in cues["film"]:
        for area, _, envelope in window_blocks(start, end):
            mix[area] *= 1 - 0.5 * envelope
        add_noise_window(mix, rng, start, end, 210, 2300, .012)
        for at in range(start, end, RATE // 24):
            waveform = clatters[int(rng.integers(len(clatters)))][:end - at]
            add_cue(mix, waveform, at, .023)

    for start, end in cues["engine"]:
        for area, index, envelope in window_blocks(start, end):
            t = index / RATE
            putter = (0.5 + 0.5 * np.cos(2 * np.pi * 9 * t)) ** 2
            vibration = np.sin(2 * np.pi * 38 * t) + 0.18 * np.sin(2 * np.pi * 114 * t)
            mix[area] += .038 * vibration * putter * envelope
        add_noise_window(mix, rng, start, end, 75, 530, .014, flutter=9)

    peak = max(float(mix.max()), -float(mix.min()))
    return mix, min(1.0, MAX_PEAK / max(1e-8, peak))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cues", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    scratch = None
    try:
        cues = validate_cues(json.loads(args.cues.read_text(encoding="utf-8-sig")))
        mix, gain = synthesize(cues)
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as output:
            scratch = Path(output.name)
        with wave.open(str(scratch), "wb") as output:
            output.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            for start in range(0, len(mix), BLOCK):
                pcm = np.rint(mix[start:start + BLOCK] * (gain * 32767)).astype("<i2")
                output.writeframesraw(pcm.tobytes())
        scratch.replace(args.output)
    except (OSError, ValueError, OverflowError, MemoryError) as error:
        parser.exit(1, f"sound_bed: {error}\n")
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
