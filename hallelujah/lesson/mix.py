"""Mix the licensed recording, generated exercises and original bell cues."""

import re
import subprocess
from paths import BUILD, RECORDING

import numpy as np
from scipy.io import wavfile

from render import SR, render_part, room, smooth
from synth import sample, render_exercise
from timeline import EXERCISES, DURATION, cuts

CLIPS = [(src, start, end - start) for start, end, src in cuts]


def db(level):
    return 10 ** (level / 20.0)


def fade(y, attack, release):
    t = np.arange(len(y)) / SR
    return y * (smooth(t / attack) * smooth((len(y) / SR - t) / release))[:, None]


def meter(x):
    args = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-f",
        "f32le",
        "-ar",
        str(SR),
        "-ac",
        "2",
        "-i",
        "-",
        "-af",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(
        args, input=x.astype("<f4").tobytes(), capture_output=True, check=True
    ).stderr.decode()
    summary = log.split("Summary:")[-1]
    return float(re.search(r"I:\s+([-\d.]+) LUFS", summary)[1]), float(
        re.search(r"Peak:\s+([-\d.]+) dBFS", summary)[1]
    )


def concert():
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(RECORDING),
        "-vn",
        "-t",
        str(max(src + length for src, _, length in CLIPS) + 1),
        "-ar",
        str(SR),
        "-ac",
        "2",
        "-f",
        "f32le",
        "-",
    ]
    return np.frombuffer(subprocess.check_output(args), "<f4").reshape(-1, 2)


def chime(midi, t, rng):
    """Paired tuned metal bars, a softly struck bell and its lower hum tone."""
    hz = 440 * 2 ** ((midi - 69) / 12)
    y = np.zeros_like(t)
    for ratio, level, decay in (
        (0.5, 0.14, 0.83),
        (1.0, 1.0, 0.86),
        (2.001, 0.31, 0.64),
        (2.407, 0.049, 0.285),
        (3.014, 0.103, 0.385),
        (4.03, 0.076, 0.255),
        (5.35, 0.065, 0.205),
        (7.09, 0.044, 0.18),
        (8.42, 0.026, 0.09),
        (11.26, 0.019, 0.074),
    ):
        phase0 = rng.uniform(0, 2 * np.pi)
        for trim, detune in [(1.0, 0.0), (0.255, 0.0022)]:
            y += (
                trim
                * level
                * np.cos(2 * np.pi * hz * t * ratio * (1.0 + detune) + phase0)
                * np.exp(-t / decay)
            )
    return y * smooth(t / 0.008) * smooth((t[-1] - t) / 0.35)


def cue(outro=False):
    dur = 4.0 if outro else 5.0
    n = sample(dur)
    rng = np.random.default_rng(789 + outro)
    bells = np.zeros((n, 2))

    def strike(at, midi, level, pan):
        t = np.arange(n - sample(at)) / SR
        x = chime(midi, t, rng) * level
        bells[sample(at) :] += np.outer(x, np.sqrt([(1 - pan) / 2, (1 + pan) / 2]))

    if outro:
        # The G minor third and fifth remain as the B-flat tonic and third.
        notes = [
            (0.017, 55, 0.32, -0.06),
            (0.027, 67, 0.58, 0.16),
            (0.353, 74, 0.59, -0.22),
            (0.72, 65, 0.21, -0.1),
            (1.34, 58, 0.49, 0.04),
            (1.368, 70, 0.68, -0.08),
            (1.45, 77, 0.19, 0.25),
            (2.03, 82, 0.092, -0.26),
        ]
        chords = [(0.012, 1.324, (65, 62, 58, 43), 0.23), (1.33, 3.15, (65, 62, 58, 46), 0.29)]
    else:
        notes = [
            (0.065, 58, 0.36, 0.08),
            (0.082, 70, 0.67, -0.12),
            (0.416, 74, 0.49, 0.21),
            (0.749, 77, 0.52, -0.26),
            (1.415, 72, 0.49, 0.18),
            (1.749, 75, 0.48, -0.21),
            (2.08, 65, 0.27, 0.04),
            (2.42, 74, 0.60, 0.13),
            (2.74, 65, 0.17, -0.11),
            (3.08, 70, 0.59, -0.08),
            (3.13, 58, 0.35, 0.06),
            (3.74, 82, 0.096, 0.22),
        ]
        chords = [
            (0.045, 1.395, (65, 62, 58, 46), 0.18),
            (1.404, 2.07, (67, 63, 58, 39), 0.25),
            (2.078, 2.41, (65, 60, 57, 41), 0.215),
            (2.413, 4.08, (65, 62, 58, 46), 0.24),
        ]
    for note in notes:
        strike(*note)
    bells = room(bells, 7 if outro else 6)
    choir = np.zeros_like(bells)
    for p in range(4):
        events = [
            dict(
                start=a,
                end=b,
                midi=pitches[p],
                strength=strength,
                syllable=("mm", "oo", "mm", "oh")[p],
                shape="bloom" if b - a > 1 else "even",
            )
            for a, b, pitches, strength in chords
        ]
        choir += render_part(events, p, n)
    t = np.arange(n) / SR
    choir *= (smooth(t / 0.26) * smooth((dur - t) / 1.78))[:, None]
    return fade(bells + choir, 0.01, 0.83)


def mixes():
    # Use the original recording's dynamics in full, including the sudden dip
    # in the fourth passage. Only short gain ramps smooth editorial cuts.
    concert_audio = concert()
    ramps = [(0.061, 0.119), (0.062, 0.093), (0.071, 0.094), (0.071, 0.135), (0.092, 0.25)]
    raw = {}
    for (src, at, length), (attack, release) in zip(CLIPS, ramps, strict=True):
        y = concert_audio[sample(src) : sample(src + length)]
        assert len(y) == sample(length)
        raw[at] = fade(y, attack, release)
    lufs, peak = meter(np.concatenate(list(raw.values())))
    common = min(-16.0 - lufs, -1.95 - peak)
    for at, y in raw.items():
        yield at, y * db(common), "Recording"
    # One constant gain per exercise, preserving intentional swells,
    # diminuendos and the space for a breath before part 3.
    for (start, end), target in zip(EXERCISES, [-17.0, -16.9, -16.8, -17.0], strict=True):
        stems = render_exercise(start, end)
        y = stems.sum(axis=0)
        y = fade(y, 0.008, 0.105)
        lufs, peak = meter(y)
        gain = min(target - lufs, -2.2 - peak)
        yield start, y * db(gain), "Practice"
    for at, outro, target in [(0, False, -18.0), (110, True, -18.5)]:
        music = cue(outro)
        lufs, peak = meter(music)
        yield at, music * db(min(target - lufs, -2.2 - peak)), "Title music"


def main():
    BUILD.mkdir(exist_ok=True)
    master = np.zeros((sample(DURATION), 2), np.float32)
    spans = []
    for at, y, name in mixes():
        spans.append((at, at + len(y) / SR))
        lufs, peak = meter(y)
        print(f"{name:12s} {at:3d}s–{spans[-1][1]:5.1f}s {lufs:6.1f} LUFS {peak:5.1f} dBTP", flush=True)
        master[sample(at) : sample(at) + len(y)] += y
    spans.sort()
    assert spans[0][0] == 0 and spans[-1][1] == DURATION
    assert all(a[1] == b[0] for a, b in zip(spans, spans[1:]))
    lufs, peak = meter(master)
    print(f"Master {len(master) / SR:.3f}s, {lufs:.1f} LUFS, {peak:.1f} dBTP", flush=True)
    assert peak <= -1.4 and np.isfinite(master).all()
    wavfile.write(BUILD / "master.wav", SR, np.rint(master * 32767).astype("<i2"))


if __name__ == "__main__":
    main()
