"""Validate lesson timing, local inputs or a finished export without rendering frames."""

import argparse
import json
import shutil
import subprocess

from analysis_data import etudes, live, instructions, explanations
from export_web import LOOPS
from paths import ROOT, RECORDING, BUILD, font_paths
from timeline import FPS, DURATION, EXERCISES, cuts, events


def check_timing():
    spans = sorted([(0, 5), (110, DURATION), *EXERCISES, *[(a, b) for a, b, _ in cuts]])
    assert all(left[1] == right[0] for left, right in zip(spans, spans[1:]))
    assert [
        int(x.partition("=")[2])
        for x in (ROOT / "chapters.txt").read_text(encoding="utf8").splitlines()
        if x.startswith("START=")
    ] == [round(a * 1000) for a, _ in spans]
    for p in range(4):
        line = [e for e in events if e["part"] == p]
        assert all(e["end"] <= f["start"] for e, f in zip(line, line[1:]))
    for e in events:
        assert e["part"] in range(4)
        assert any(a <= e["start"] < e["end"] <= b for a, b in EXERCISES)
    for (a, b, d, parts), text in zip(etudes, instructions, strict=True):
        assert (a, b) in EXERCISES and d * len(text) == b - a
        assert set(parts) == {e["part"] for e in events if a <= e["start"] < b}
    for (a, b, offset), part, text in zip(cuts, live, explanations, strict=True):
        assert text[0][0] == 0 and text[-1][0] < b - a
        assert all(offset <= u < v <= offset + b - a + 1e-6 for u, v, _, _ in part)
    assert (
        sum(len({e["part"] for e in events if u <= e["start"] < v}) for _, u, v, _, _ in LOOPS)
        == 14
    )
    print(f"Timeline OK. {len(events)} notes, {len(spans)} chapters, {DURATION * FPS} frames.")


def probe(path):
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
        )
    )


def check_inputs():
    paths = [RECORDING, *font_paths().values()]
    missing = [str(p.relative_to(ROOT)) for p in paths if not p.is_file()]
    missing.extend(tool for tool in ("ffmpeg", "ffprobe") if not shutil.which(tool))
    if missing:
        raise SystemExit("Missing inputs or tools\n" + "\n".join(missing))
    import skia as sk

    for p in font_paths().values():
        if sk.Typeface.MakeFromFile(str(p)) is None:
            raise SystemExit(f"Could not read {p.name}")
    data = probe(RECORDING)
    assert float(data["format"]["duration"]) > 262.05
    assert {"video", "audio"} <= {s["codec_type"] for s in data["streams"]}
    print("Source and fonts are readable. Verify that the edit matches the source offsets.")


def check_output():
    source = probe(BUILD / "Hallelujah.mp4")
    video = next(s for s in source["streams"] if s["codec_type"] == "video")
    audio = next(s for s in source["streams"] if s["codec_type"] == "audio")
    assert (video["width"], video["height"]) == (1920, 1080)
    assert int(video["nb_frames"]) == FPS * DURATION
    assert int(audio["sample_rate"]) == 48000 and audio["channels"] == 2
    assert abs(float(audio["duration"]) - DURATION) < 0.05
    print("Export OK. 1080p picture, 48 kHz stereo, 114 seconds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", action="store_true")
    parser.add_argument("--output", action="store_true")
    args = parser.parse_args()
    check_timing()
    if args.inputs:
        check_inputs()
    if args.output:
        check_output()
