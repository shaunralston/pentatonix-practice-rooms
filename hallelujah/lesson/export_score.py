"""Export the four selected ensemble passes to the static score."""
import json
from pathlib import Path

from timeline import events

PASSES = [(21, 4, [1, 2, 3]), (54, 4, [2, 0, 1, 3]), (72.5, 4.5, [0, 2, 3]), (94, 4, [0, 1, 3])]


def export():
    result = []
    for start, length, parts in PASSES:
        lanes = {}
        for part in parts:
            lanes[part] = [
                [round(e["start"] - start, 5), round(e["end"] - start, 5), e["midi"]]
                for e in events
                if e["part"] == part and start <= e["start"] < start + length
            ]
        result.append(lanes)
    path = Path(__file__).resolve().parents[1] / "web" / "score.js"
    label = "// [onset in seconds, release in seconds, MIDI pitch], grouped by exercise and part."
    path.write_text(label + "\nconst notes = " + json.dumps(result, indent=1) + ";\n")


if __name__ == "__main__":
    export()
