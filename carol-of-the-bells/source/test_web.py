"""Verify the static room against the rehearsal data without opening a browser."""

import base64
import json
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

from plan import ROOT, bars, events


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bodies = 0
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "body":
            self.bodies += 1
        if tag == "script":
            self.assets.append(attrs["src"])
        if tag == "link" and attrs.get("rel") in ("stylesheet", "icon"):
            self.assets.append(attrs["href"])


def verify():
    web = ROOT / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    page = Page()
    page.feed(html)
    assert page.bodies == 1, "Unexpected HTML wrapper inside the score"
    assert page.assets == [
        "./icon.svg",
        "./style.css",
        "./practice-data.js",
        "./player.js",
    ]
    assert all((web / asset).is_file() for asset in page.assets)
    assert (
        json.loads((ROOT / "data/score.json").read_text(encoding="utf-8"))["events"]
        == events
    )

    svg = html.split("<!-- BEGIN GENERATED SCORE -->")[1].split(
        "<!-- END GENERATED SCORE -->"
    )[0]
    systems = ET.fromstring(svg).findall('.//*[@class="system"]')
    assert len(systems) == 3
    for i, system in enumerate(systems):
        measures = system.findall('./*[@class="measure"]')
        assert len(measures) == 4
        for j, measure in enumerate(measures):
            for p, notes in enumerate(bars[4 * i + j]):
                staff = measure.find(f'./*[@data-part="{p}"]')
                highlights = staff.findall('.//*[@class="note"]')
                actual = [
                    (float(n.get("data-from")), float(n.get("data-to")))
                    for n in highlights
                ]
                expected = []
                beat = 3 * j
                for pitch, duration in notes:
                    if pitch is not None:
                        expected.append((beat, beat + duration))
                    beat += duration
                assert actual == expected, (i, j, p, actual, expected)
    data_js = (web / "practice-data.js").read_text(encoding="utf-8")
    packed = json.loads(data_js.split(",data=", 1)[1].strip().removesuffix(";"))
    assert len(packed) == 5
    for part, track in enumerate(packed):
        buffer = bytearray(1080000)
        last = 0
        for start, chunk in track:
            samples = base64.b64decode(chunk, validate=True)
            assert last <= start < start + len(samples) <= len(buffer)
            last = start + len(samples)
            buffer[start:last] = samples
        for i, bar in enumerate(bars):
            # Interior 80% of each bar excludes boundaries affected by resampling.
            samples = buffer[i * 90000 + 9000 : (i + 1) * 90000 - 9000]
            is_sounding = any(note is not None for note, _ in bar[part])
            assert any(samples) == is_sounding, (i, part)
    print("Verified local assets, 12 bars of notation and five synthesized tracks.")


if __name__ == "__main__":
    verify()
