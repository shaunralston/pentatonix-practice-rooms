"""Regenerate notation, timing and samples for the static practice room.

The hand-written parts of index.html and the CSS/JS controls are preserved.
No concert recording or network access is used during regeneration.
"""

import base64
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from lxml import etree
from notation import engrave, mk_layout, xmlscore
from plan import BAR, ROOT, START, WEB_OFFSETS, bars, write_score
from scipy.io import wavfile
from scipy.signal import resample_poly

WEB = ROOT / "web"
SOURCE = ROOT / "source"
BEGIN = "<!-- BEGIN GENERATED SCORE -->"
END = "<!-- END GENERATED SCORE -->"


def make_svg():
    """Attach quarter-beat positions and a highlight to each engraved note."""
    svg, systems, width, _ = mk_layout(engrave(xmlscore(bars, "print")))
    svg.set("overflow", "hidden")
    svg.set("role", "img")
    svg.set("aria-label", "Four bars of rehearsal notation with highlighted notes")
    for attr in ("width", "height"):
        del svg.attrib[attr]
    timings = []
    views = []
    for i, system in enumerate(svg.xpath('//*[@class="system"]')):
        lookup = {12: width + 2}
        system.set("data-group", str(i))
        views.append(systems[i][1][0] - 825)
        for j, measure in enumerate(system.xpath('./*[@class="measure"]')):
            for part, staff in enumerate(measure.xpath('./*[@class="staff"]')):
                staff.set("data-part", str(part))
                notes = iter(staff.xpath('.//*[@class="note"]'))
                beat = 3 * j
                for pitch, length in bars[i * 4 + j][part]:
                    if pitch is not None:
                        item = next(notes)
                        head = item.xpath('.//*[@class="notehead"]')[0]
                        x, y = map(
                            int,
                            re.findall(
                                r"translate\((\d+), (\d+)", head[0].get("transform")
                            )[0],
                        )
                        lookup[beat] = x + 95
                        item.set("data-from", str(beat))
                        item.set("data-to", str(beat + length))
                        item.insert(
                            0,
                            etree.Element(
                                "circle",
                                {
                                    "class": "ring",
                                    "cx": str(x + 95),
                                    "cy": str(y),
                                    "r": "214",
                                    "fill": "#ffcc69",
                                    "stroke": "none",
                                },
                            ),
                        )
                    beat += length
                if next(notes, None) is not None:
                    raise ValueError(
                        f"Unmatched notation in system {i}, bar {j}, part {part}"
                    )
        timings.append(sorted(lookup.items()))
        system.set("style", "display:none" if i else "")
    svg.set("viewBox", f"-400 {views[0]} 23200 8800")
    svg.append(
        etree.Element(
            "rect",
            {
                "id": "pointer",
                "width": "55",
                "x": "0",
                "y": "0",
                "height": "7850",
                "fill": "#ca8630",
                "opacity": ".85",
                "stroke": "none",
            },
        )
    )
    return etree.tostring(svg).decode(), timings, views


def blocks(pcm):
    """Skip long runs of zero bytes, retaining every other byte unchanged."""
    parts = []
    for m in re.finditer(b"(?:[^\x00]|\x00(?!\x00{499}))+", pcm):
        parts.append([m.start(), base64.b64encode(m[0]).decode("ascii")])
    return parts


def audio(track_folder):
    """Extract the three practice loops from the synthesized warm-up sequence."""
    result = []
    for part in range(5):
        sr, stereo = wavfile.read(track_folder / f"part-{part}.wav")
        if sr != 48000:
            raise ValueError("Expected 48 kHz stems.")
        mono = np.mean(stereo / 32768, axis=1)
        loops = []
        for exercise, offset in enumerate(WEB_OFFSETS):
            start = round(sr * (START + BAR * offset))
            cut = mono[start : start + round(sr * 4 * BAR)].copy()
            cut[:300] *= np.linspace(0, 1, 300)
            cut[-2200:] *= np.linspace(1, 0, 2200)
            for j in range(4):
                if all(pitch is None for pitch, _ in bars[exercise * 4 + j][part]):
                    cut[round(j * BAR * sr) : round((j + 1) * BAR * sr)] = 0
            loops.append(cut)
        mono24 = resample_poly(np.concatenate(loops), 1, 2)
        pcm = np.round(np.clip(mono24, -0.99, 0.99) * 32767).astype("<i2").tobytes()
        if len(pcm) != 1080000:
            raise ValueError("Unexpected length for three 7.5-second loops.")
        result.append(blocks(pcm))
    return result


def main():
    index = WEB / "index.html"
    html = index.read_text(encoding="utf-8")
    if html.count(BEGIN) != 1 or html.count(END) != 1:
        raise ValueError(
            "Expected one pair of generated score markers in web/index.html."
        )
    svg, grids, tops = make_svg()
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(
            [
                sys.executable,
                str(SOURCE / "render.py"),
                str(write_score()),
                str(tmp / "guide.wav"),
                "--stems",
                str(tmp),
            ],
            check=True,
        )
        samples = audio(tmp)
    src = "// Generated by source/build.py. Contains only synthetic PCM and playhead coordinates.\n"
    src += f"const grids={json.dumps(grids)},tops={json.dumps(tops)},data="
    src += json.dumps(samples, separators=(",", ":")) + ";\n"
    (ROOT / "scores/Carol-of-the-Bells.musicxml").write_bytes(xmlscore(bars))
    (WEB / "practice-data.js").write_text(src, encoding="utf-8")
    index.write_text(
        html.split(BEGIN)[0] + BEGIN + "\n" + svg + "\n" + END + html.split(END)[1],
        encoding="utf-8",
    )
    print("Regenerated interactive score, audio, timeline and MusicXML.")


if __name__ == "__main__":
    main()
