"""Assemble the chimes, live cuts and synthetic rehearsal tracks."""

import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from render import SR, render_part, room, smooth
from scipy.io import wavfile

root = Path(__file__).resolve().parent.parent


def sample(t):
    return round(t * SR)


def db(x):
    return 10 ** (x / 20)


def mono(y):
    return np.column_stack((y, y))


def fade(y, attack, release):
    t = np.arange(len(y)) / SR
    return y * (smooth(t / attack) * smooth((len(y) / SR - t) / release))[:, None]


def loudness(x):
    cmd = [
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
        cmd, input=x.astype("<f4").tobytes(), capture_output=True, check=True
    ).stderr.decode()
    summary = log.split("Summary:")[-1]
    if "-inf" in summary.split("Integrated loudness:")[-1].split("Threshold:")[0]:
        raise ValueError(
            "A section has no measurable audio. Check the source and offset."
        )
    return float(re.search(r"I:\s+([-\d.]+) LUFS", summary)[1]), float(
        re.search(r"Peak:\s+([-\d.]+) dBFS", summary)[1]
    )


def concert(path, offset, duration):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-ss",
        str(offset),
        "-i",
        str(path),
        "-map",
        "0:a:0",
        "-vn",
        "-t",
        str(duration),
        "-ar",
        str(SR),
        "-ac",
        "1",
        "-f",
        "f32le",
        "-",
    ]
    clip = np.frombuffer(subprocess.check_output(cmd), "<f4")
    if len(clip) < sample(duration):
        raise ValueError(
            "Audio ends before the end of a required clip. Check the source and offset."
        )
    return mono(clip[: sample(duration)])


def chime(midi, t, rng):
    """A struck chime with paired detuned bars and a darker, slower-decaying hum."""
    hz = 440 * 2 ** ((midi - 69) / 12)
    y = np.zeros_like(t)
    for ratio, level, decay in (
        (0.5, 0.12, 0.86),
        (1.0, 1.0, 1.04),
        (2.001, 0.31, 0.74),
        (2.408, 0.048, 0.37),
        (3.010, 0.127, 0.47),
        (4.03, 0.077, 0.29),
        (5.35, 0.065, 0.21),
        (7.09, 0.041, 0.185),
        (8.42, 0.026, 0.092),
        (11.26, 0.018, 0.081),
    ):
        phase0 = rng.uniform(0, 2 * np.pi)
        for trim, detune in [(1.0, 0.0), (0.31, 0.0023)]:
            y += (
                trim
                * level
                * np.cos(2 * np.pi * hz * t * ratio * (1.0 + detune) + phase0)
                * np.exp(-t / decay)
            )
    return y * smooth(t / 0.006) * smooth((t[-1] - t) / 0.36)


def cue(outro=False):
    dur = 5.3 if outro else 4.0
    n = sample(dur)
    rng = np.random.default_rng(833 + outro)
    bells = np.zeros((n, 2))

    def strike(at, midi, level, pan):
        t = np.arange(n - sample(at)) / SR
        x = chime(midi, t, rng) * level
        bells[sample(at) :] += np.outer(x, np.sqrt([(1 - pan) / 2, (1 + pan) / 2]))

    # The four-note cell previews the closing passage at the 96 bpm rehearsal tempo.
    st = 0.015 if outro else 0.09
    for time, midi, level, pan in [
        (0, 75, 0.81, -0.14),
        (0.625, 74, 0.56, 0.07),
        (0.9375, 75, 0.64, 0.18),
        (1.25, 72, 0.93, -0.04),
    ]:
        strike(st + time, midi, level, pan)
    strike(st, 48, 0.41, 0.04)
    if outro:
        strike(st + 1.25, 48, 0.59, -0.06)
        strike(st + 1.285, 55, 0.24, 0.10)
        strike(st + 1.33, 67, 0.22, -0.16)
        strike(st + 1.875, 79, 0.135, 0.28)
        strike(st + 2.19, 84, 0.103, -0.19)
    else:
        strike(st + 0.035, 55, 0.29, 0.12)
        strike(st + 1.25, 60, 0.38, 0.12)
        strike(st + 1.86, 79, 0.143, 0.33)
        strike(st + 2.16, 84, 0.097, -0.25)
    bells = room(bells, -1 if outro else 5)
    # Soft hum underneath the opening chimes. The final cue walks through
    # A-flat major and G major before settling into a long C minor chord.
    if outro:
        chords = [
            (0.012, 0.615, (72, 63, 56, 44), 0.31),
            (0.621, 1.23, (71, 62, 55, 43), 0.29),
            (1.25, 4.30, (67, 63, 55, 48), 0.35),
        ]
    else:
        chords = [(0.085, 2.69, (67, 63, 55, 48), 0.128)]
    choir = np.zeros_like(bells)
    for p in range(4):
        notes = [
            {
                "start": a,
                "end": b,
                "midi": notes[p],
                "strength": strength,
                "syllable": "oo" if p < 3 else "oh",
            }
            for a, b, notes, strength in chords
        ]
        choir += render_part(notes, p, n)
    t = np.arange(n) / SR
    choir *= np.interp(
        t,
        [0.0, 0.24, 1.25, 1.58, 2.4, 4.4, 5.5],
        [0.21, 0.68, 0.76, 0.85, 0.72, 0.15, 0.0],
    )[:, None]
    return fade(bells + choir, 0.006, 1.15 if outro else 0.75)


def practice(work):
    guide = work / "guide.wav"
    subprocess.run(
        [
            sys.executable,
            str(root / "source/render.py"),
            str(root / "data/score.json"),
            str(guide),
            "--stems",
            str(work),
        ],
        check=True,
    )
    rate, g = wavfile.read(guide)
    _, hat = wavfile.read(work / "part-4.wav")
    assert rate == SR and len(g) >= sample(60.0)
    # The high-frequency articulation needs a little lift over held voices.
    a = sample(14.5)
    b = sample(60.0)
    x = (g[a:b].astype(float) + 0.845 * hat[a:b]) / 32768
    t = np.arange(len(x)) / SR
    # Support the opening pulse and single-part trials, then ease the mix as the
    # ensemble grows. Changes align with rehearsal bars.
    xp = []
    yp = []
    for i, d in [
        (0, 2.9),
        (4, 1.1),
        (5, 0.14),
        (8, 1.2),
        (12, 0.0),
        (16, 1.0),
        (20, 0.0),
        (22, -0.65),
    ]:
        xp.extend([i * 1.875 - 0.08, i * 1.875 + 0.03])
        yp.extend([yp[-1] if yp else d, d])
    x *= db(np.interp(t, xp, yp))[:, None]
    return fade(x, 0.004, 0.31)


def master(media, offset, clips, fps, work):
    def excerpt(n):
        start, frames = clips[n]
        return concert(media, start + offset, frames / fps)

    master = np.zeros((sample(76.0), 2))

    def lay(at, y, target, name):
        l, p = loudness(y)
        lift = min(target - l, -1.7 - p)
        print(
            f"{name:16s} @ {at:6.3f} s, length {len(y) / SR:.3f}s, measured {l:.1f} LUFS / {p:.1f} dBTP, gain {lift:+.1f} dB",
            flush=True,
        )
        master[sample(at) : sample(at) + len(y)] += y * db(lift)

    lay(0, cue(), -18.4, "Opening")
    lay(4, fade(excerpt(0), 0.023, 0.084), -16.4, "Live opening")
    lay(14.5, practice(work), -16.7, "Rehearsal")
    lay(60, fade(excerpt(1), 0.038, 0.217), -16.4, "Live motif")
    lay(70.7, cue(True), -18.3, "Cadence")
    l, p = loudness(master)
    print(f"Master {len(master) / SR:.3f}s, {l:.1f} LUFS, {p:.1f} dBTP", flush=True)
    assert p <= -1.35 and np.isfinite(master).all()
    wavfile.write(work / "master.wav", SR, np.rint(master * 32767).astype("<i2"))
