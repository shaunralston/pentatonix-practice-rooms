"""Generate browser-friendly rehearsal stems from the synthesized voices only."""

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import resample_poly

from paths import BUILD
from render import SR, smooth
from synth import sample, render_exercise
from timeline import events, EXERCISES

RATE = 24000
# Exercise number, first/last second, common gain, even solo variation.
LOOPS = [
    (1, 21, 25, 0.186, False),
    (2, 54, 58, 0.198, False),
    (3, 72.5, 77, 0.202, False),
    (4, 94, 98, 0.219, False),
    (4, 86, 90, 0.219, True),
]


def export(out):
    out.mkdir(parents=True, exist_ok=True)
    for number, start, end, gain, even in LOOPS:
        a, b = EXERCISES[number - 1]
        voices = render_exercise(a, b, (start, end))
        parts = sorted({e["part"] for e in events if start <= e["start"] < end})
        clips = []
        for p in parts:
            y = voices[p, sample(start - a) : sample(end - a)].mean(axis=1)
            x = resample_poly(y.astype(float), RATE, SR, window=("kaiser", 9.0))
            first = min(
                e["start"] - start for e in events if e["part"] == p and start <= e["start"] < end
            )
            t = np.arange(len(x)) / RATE
            x *= smooth((t - first) / 0.008) * smooth((end - start - t - 0.0003) / 0.055)
            x *= gain
            name = f"{number}-{'even' if even else p}.wav"
            if len(x) != round((end - start) * RATE) or x[0] or x[-1]:
                raise ValueError(f"Unexpected loop boundary in {name}")
            clips.append((name, x))
        peak = max(
            np.max(abs(resample_poly(sum(group), 4, 1)))
            for size in range(1, len(clips) + 1)
            for group in combinations([x for _, x in clips], size)
        )
        if not 0 < peak < 0.95:
            raise ValueError(f"Check the gain of exercise {number}. Peak {peak:.2f}")
        for name, x in clips:
            write(out / name, RATE, np.rint(x * 32767).astype("int16"))
            print(name, f"{len(x) / RATE:.1f} seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=BUILD / "audio", help="Directory for the 14 mono WAVs"
    )
    export(parser.parse_args().output)
