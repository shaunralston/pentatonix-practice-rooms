"""Build exercise parts with solved note timing and independent room tails."""

import numpy as np

from render import SR, render_part
from timeline import events


def sample(sec):
    return int(round(SR * sec))


def render_exercise(start, end, solo_pass=None):
    """Return four unmastered stereo parts for one exercise.

    With solo_pass=(a,b), mute all notes outside that interval before synthesis.
    The random seed and tone sequence then match the master, with no reverberation
    from earlier passes spilling into a new loop.
    """
    size = sample(end - start)
    stems = np.zeros((4, size, 2), np.float32)
    for p in range(4):
        notes = []
        for e in events:
            if e["part"] != p or e["start"] < start or e["end"] > end:
                continue
            strength = e["strength"]
            if solo_pass and not solo_pass[0] <= e["start"] < solo_pass[1]:
                strength = 0
            notes.append(dict(e, start=e["start"] - start, end=e["end"] - start, strength=strength))
        if any(e["strength"] for e in notes):
            stems[p] = render_part(notes, p, size)
    return stems
