"""Expand the 12 practice bars into the timed warm-ups and exercises in the film."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
payload = json.loads((ROOT / "data/bars.json").read_text(encoding="utf-8"))
bars = payload["bars"]
Q = 60 / payload["tempo"]
BAR = Q * 3
START = 14.5
# Each interactive exercise begins at one of these zero-based practice bar offsets.
WEB_OFFSETS = (4, 10, 20)

if len(bars) != 12 or payload["tempo"] != 96:
    raise ValueError("This edition expects 12 bars in 3/4 at 96 BPM.")
for bar in bars:
    if len(bar) != 5 or any(sum(length for _, length in part) != 3 for part in bar):
        raise ValueError("Each bar needs five parts of three quarter beats apiece.")


def only(index, parts):
    """Keep the selected lines. Other parts have a full bar of rest."""
    return [
        notes if part in parts else [[None, 3]]
        for part, notes in enumerate(bars[index])
    ]


def pair(index, parts):
    return [only(index, parts), only(index + 1, parts)]


# Eight bars per lesson section, including the warm-ups and repeated bars.
rehearse = (
    [only(1, [2])] * 2
    + [only(2, [2, 4])] * 2
    + bars[:4]
    + pair(6, [1])
    + bars[4:8]
    + bars[6:8]
    + pair(8, [1])
    + pair(8, [0])
    + bars[8:12]
)
syllables = ("da", "da", "dum", "oh", "ts")
gate_seconds = (0.022, 0.022, 0.145, 0.05, 0.72)
strengths = (0.95, 0.91, 0.85, 0.76, 1.12)


def perform():
    for i, bar in enumerate(rehearse):
        for part, notes in enumerate(bar):
            start = START + i * BAR
            for j, (midi, beats) in enumerate(notes):
                duration = beats * Q
                if midi is not None:
                    gate = gate_seconds[part] if beats <= 1.5 else 0.09
                    yield {
                        "part": part,
                        "start": start,
                        "end": start + duration - gate,
                        "midi": midi,
                        "strength": strengths[part] * (0.92 if j > 0 else 1),
                        "syllable": syllables[part],
                    }
                start += duration


events = sorted(perform(), key=lambda event: event["start"])


def write_score():
    path = ROOT / "data/score.json"
    path.write_text(json.dumps({"events": events, "duration": 74.5}), encoding="utf-8")
    return path


if __name__ == "__main__":
    write_score()
