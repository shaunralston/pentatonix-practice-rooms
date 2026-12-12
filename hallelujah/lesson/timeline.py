"""Rehearsal notes and edit points. All times are seconds on the lesson timeline."""

import json
from paths import BUILD

DURATION = 114
FPS = 24
EXERCISES = [(13, 29), (46, 58), (68, 77), (86, 98)]
# A video cut maps [start, end) in the lesson to an offset in the recording.
cuts = [(5, 13, 37.12), (29, 46, 49.04), (58, 68, 111.62), (77, 86, 160.90), (98, 110, 240.91)]
events = []


def n(p, m, b, e, v=0.8, sy="oo", shape="even"):
    events.append(dict(part=p, start=b, end=e, midi=m, strength=v, syllable=sy, shape=shape))


for rep in range(4):
    start = 13 + 4 * rep
    for i in range(2):
        t = start + 2 * i
        if rep != 3:
            n(1, 58, t, t + 1.83, 0.84, "oo", "even")
        if rep > 0:
            n(3, [39, 43][i], t, t + 1.83, 0.83, "oh", "even")
        if rep >= 2:
            n(2, [55, 50][i], t, t + 1.83, 0.77, "oh", "even")
for rep in range(3):
    t = 46 + 4 * rep
    for j, (m, b, e) in enumerate(
        [
            (46, 0, 1.23),
            (46, 4 / 3, 1.575),
            (45, 5 / 3, 1.93),
            (43, 2, 3.23),
            (43, 10 / 3, 3.575),
            (45, 11 / 3, 3.925),
        ]
    ):
        n(3, m, t + b, t + e, 0.91, "dum" if e - b < 0.5 else "oh")
    if rep > 0:
        for j, m in enumerate([62, 58]):
            n(j, m, t + 1, t + 1.53, 0.74, "ah", "taper")
            n(j, m, t + 3, t + 3.53, 0.74, "ah", "taper")
    if rep == 2:
        for j, (m, b, e) in enumerate(
            [
                (53, 0, 0.29),
                (55, 0.333, 0.60),
                (53, 0.667, 1.47),
                (50, 1.67, 1.97),
                (48, 2, 3.26),
                (50, 3.5, 3.91),
            ]
        ):
            n(2, m, t + b, t + e, 0.86, "oh", "bloom" if e - b > 0.6 else "even")
for rep in range(2):
    t = 68 + rep * 4.5
    for m, b, e in [
        (62, 0, 0.31),
        (63, 0.34, 0.48),
        (65, 0.50, 1.42),
        (65, 1.5, 1.87),
        (65, 2, 2.43),
        (67, 2.5, 3.92),
    ]:
        n(0, m, t + b, t + e, 0.86, "da" if e - b < 0.55 else "ah", "taper" if m == 67 else "even")
    if rep:
        for m, b, e in [(45, 0.08, 0.45), (46, 0.50, 2.07), (45, 2.16, 2.42), (43, 2.5, 4.06)]:
            n(3, m, t + b, t + e, 0.78, "oh")
        n(2, 53, t + 0.50, t + 2.38, 0.60, "oo")
        n(2, 50, t + 2.5, t + 4.06, 0.60, "oo")
for rep in range(3):
    t = 86 + 4 * rep
    for j, (m, b, e) in enumerate(
        [(62, 0, 0.36), (65, 0.4, 1.9), (65, 2, 2.31), (67, 2.4, 3.55 if rep else 3.94)]
    ):
        shape = "even" if rep == 0 else ["even", "bloom", "even", "taper"][j]
        strength = [0.87, 0.87, 0.87, 0.87] if not rep else [0.55, 0.82, 0.69, 0.70]
        n(0, m, t + b, t + e, strength[j], "da" if j in [0, 2] else "ah", shape)
    if rep == 2:
        n(1, 58, t, t + 3.55, 0.56, "mm", "taper")
        n(3, 46, t, t + 2.3, 0.64, "oo")
        n(3, 43, t + 2.4, t + 3.55, 0.55, "oo", "taper")
events.sort(key=lambda a: a["start"])
if __name__ == "__main__":
    for p in range(4):
        line = [e for e in events if e["part"] == p]
        assert all(e["end"] <= f["start"] for e, f in zip(line, line[1:])), p
    BUILD.mkdir(exist_ok=True)
    (BUILD / "notes.json").write_text(
        json.dumps({"events": events, "duration": DURATION}, indent=1), encoding="utf8"
    )
