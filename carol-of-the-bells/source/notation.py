"""Engrave the practice score as MusicXML and a browser-ready SVG page."""

import re

import verovio
from lxml import etree as ET
from plan import payload

names = ["Upper", "Lower", "Pulse", "Bass", "Percussion"]
abbr = ["U", "L", "P", "B", "Perc."]
voices = ["Upper", "Lower", "Pulse", "Bass", "Perc."]
sections = [
    ("A", "Two against three", "0:01"),
    ("B", "Parallel tenths", "0:04"),
    ("C", "Close thirds", "0:08"),
]
circle = [
    "Ab",
    "Eb",
    "Bb",
    "F",
    "C",
    "G",
    "D",
    "A",
    "E",
    "B",
    "F#",
    "C#",
    "G#",
    "D#",
    "A#",
]
letters = "CDEFGAB"
diatonic = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def choose_key(name):
    tonic = name.split()[0].replace("♯", "#").replace("♭", "b")
    fifths = circle.index(tonic) - 7
    default = {x: 0 for x in letters}
    if fifths < 0:
        for x in "BEADGCF"[:-fifths]:
            default[x] = -1
    else:
        for x in "FCGDAEB"[:fifths]:
            default[x] = 1
    start = diatonic[tonic[0]] + default[tonic[0]]
    pitch_names = {}
    for offset, steps in enumerate([0, 1, 1, 2, 2, 3, 3, 4, 5, 5, 6, 6]):
        step = letters[(letters.index(tonic[0]) + steps) % 7]
        fractional = (start + offset - diatonic[step] + 6) % 12 - 6
        pitch_names[(start + offset) % 12] = step, fractional
    return fifths, default, pitch_names


drums = {36: ("F", 4, "Kick"), 38: ("C", 5, "Snare"), 42: ("G", 5, "Closed hi-hat")}
length = {
    0.25: "16th",
    0.5: "eighth",
    0.75: "eighth",
    1: "quarter",
    1.5: "quarter",
    2: "half",
    3: "half",
}


def el(parent, tag, value=None, **args):
    r = ET.SubElement(
        parent, tag, attrib={k.replace("_", "-"): str(v) for k, v in args.items()}
    )
    if value is not None:
        r.text = str(value)
    return r


def xmlscore(bars, mode="full"):
    full = mode == "full"
    root = ET.Element("score-partwise", version="4.0")
    score_title = "Carol of the Bells"
    el(el(root, "work"), "work-title", score_title)
    el(root, "movement-title", score_title)
    ident = el(root, "identification")
    el(ident, "creator", "Traditional Ukrainian melody", type="composer")
    el(ident, "creator", "After Mykola Leontovych’s Shchedryk", type="arranger")
    enc = el(ident, "encoding")
    el(enc, "software", "Rehearsal score")
    el(enc, "supports", type="yes", element="print", attribute="new-system").set(
        "value", "yes"
    )
    el(ident, "source", "Pentatonix • Home & Family • Hallmark Channel")
    el(
        el(ident, "miscellaneous"),
        "miscellaneous-field",
        "Practice reduction with simplified rhythms and extended holds.",
        name="description",
    )
    plist = el(root, "part-list")
    pgroup = el(plist, "part-group", type="start", number=1)
    el(pgroup, "group-symbol", "bracket")
    el(pgroup, "group-barline", "no")
    for p in range(5):
        pid = "P" + str(p + 1)
        part = el(plist, "score-part", id=pid)
        el(part, "part-name", names[p] if full else "")
        el(part, "part-abbreviation", abbr[p] if full else "")
        if p == 4:
            for k, (_, __, title) in drums.items():
                instrument = el(part, "score-instrument", id=pid + "-I" + str(k))
                el(instrument, "instrument-name", title)
            for k in drums:
                instrument = el(part, "midi-instrument", id=pid + "-I" + str(k))
                el(instrument, "midi-channel", 10)
                el(instrument, "midi-program", 1)
                el(instrument, "midi-unpitched", k + 1)
        else:
            instrument = el(part, "score-instrument", id=pid + "-I1")
            el(instrument, "instrument-name", names[p])
            instrument = el(part, "midi-instrument", id=pid + "-I1")
            el(instrument, "midi-channel", p + 1)
            el(instrument, "midi-program", 53)
    el(plist, "part-group", type="stop", number=1)
    for p in range(5):
        pid = "P" + str(p + 1)
        part = el(root, "part", id=pid)
        for i, bar in enumerate(bars):
            m = el(part, "measure", number=i + 1)
            if i and i % 4 == 0:
                el(m, "print", new_system="yes")
            if not i:
                attr = el(m, "attributes")
                el(attr, "divisions", 4)
                if p < 4:
                    key = el(attr, "key")
                    el(key, "fifths", fifths)
                    el(key, "mode", "minor")
                time = el(attr, "time")
                el(time, "beats", 3)
                el(time, "beat-type", 4)
                clef = el(attr, "clef")
                el(clef, "sign", ["G", "G", "F", "F", "percussion"][p])
                if p != 4:
                    el(clef, "line", [2, 2, 4, 4][p])
                if not p and full:
                    d = el(m, "direction", placement="above")
                    metro = el(el(d, "direction-type"), "metronome")
                    el(metro, "beat-unit", "quarter")
                    el(metro, "per-minute", bpm)
                    el(d, "sound", tempo=bpm)
                if p == 4 and full:
                    d = el(m, "direction", placement="above")
                    el(el(d, "direction-type"), "words", "x = closed hi-hat (“tss”)")
            if full and not p and i % 4 == 0:
                letter, title, at = sections[i // 4]
                d = el(m, "direction", placement="above")
                el(el(d, "direction-type"), "rehearsal", letter)
                el(el(d, "direction-type"), "words", title + "   (" + at + ")")
            pos = 0
            acc = {}
            seq = bar[p]
            for j, (pitch, dur) in enumerate(seq):
                n = el(m, "note")
                accidental = None
                if pitch is None:
                    if dur == 3:
                        el(n, "rest", measure="yes")
                    else:
                        el(n, "rest")
                elif p == 4:
                    ip = el(n, "unpitched")
                    step, octav, _ = drums[pitch]
                    el(ip, "display-step", step)
                    el(ip, "display-octave", octav)
                else:
                    ip = el(n, "pitch")
                    step, alter = pitch_names[pitch % 12]
                    octav = (pitch - alter) // 12 - 1
                    default = signature[step]
                    if acc.get((step, octav), default) != alter:
                        accidental = {
                            -2: "flat-flat",
                            -1: "flat",
                            0: "natural",
                            1: "sharp",
                            2: "double-sharp",
                        }[alter]
                    acc[(step, octav)] = alter
                    el(ip, "step", step)
                    if alter:
                        el(ip, "alter", alter)
                    el(ip, "octave", octav)
                el(n, "duration", int(dur * 4))
                if pitch is not None and p == 4:
                    el(n, "instrument", id=pid + "-I" + str(pitch))
                el(n, "voice", 1)
                if pitch is not None or dur != 3:
                    el(n, "type", length[dur])
                    if dur in (3, 1.5, 0.75):
                        el(n, "dot")
                if accidental:
                    el(n, "accidental", accidental)
                if p == 4 and pitch is not None:
                    el(n, "stem", "up")
                    if pitch == 42:
                        el(n, "notehead", "x")
                if dur == 0.5 and pitch is not None:
                    if (
                        pos % 1 == 0
                        and j + 1 < len(seq)
                        and seq[j + 1][1] == 0.5
                        and seq[j + 1][0] is not None
                    ):
                        el(n, "beam", "begin", number=1)
                    if (
                        pos % 1 == 0.5
                        and j > 0
                        and seq[j - 1][1] == 0.5
                        and seq[j - 1][0] is not None
                    ):
                        el(n, "beam", "end", number=1)
                pos += dur
            assert pos == 3, (i, p, pos)
            if i == len(bars) - 1:
                el(el(m, "barline", location="right"), "bar-style", "light-heavy")
    return ET.tostring(
        root,
        encoding="utf-8",
        pretty_print=True,
        xml_declaration=True,
        doctype='<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
    )


def engrave(xml):
    k = verovio.toolkit()
    k.setOptions(
        {
            "breaks": "encoded",
            "xmlIdSeed": 27,
            "pageWidth": 2250,
            "pageHeight": 5000,
            "pageMarginBottom": 0,
            "pageMarginLeft": 0,
            "pageMarginTop": 0,
            "pageMarginRight": 0,
            "header": "none",
            "footer": "none",
            "spacingStaff": 10,
            "spacingBracketGroup": 10,
            "spacingSystem": 15,
            "adjustPageHeight": True,
            "mnumInterval": 0,
            "font": "Bravura",
            "svgViewBox": True,
            "minLastJustification": 0,
            "staffLineWidth": 0.13,
        }
    )
    if not k.loadData(xml.decode()):
        raise ValueError("Could not engrave the generated MusicXML.")
    assert k.getPageCount() == 1
    svg = k.renderToSVG(1)

    return svg


key_name = payload["key"]
bpm = payload["tempo"]
fifths, signature, pitch_names = choose_key(key_name)

ink = "#09242b"
accent = "#945E19"
secondary = "#365962"


def mk_layout(svg):
    r = ET.fromstring(svg)
    v = r.xpath('./*[@class="definition-scale"]')[0]
    v.set("fill", ink)
    v.set("color", ink)
    systems = v.xpath('.//*[@class="system"]')
    assert len(systems) == 3
    for a in r.xpath(
        '//*[starts-with(@class,"mNum") or contains(@class,"placeholder")]'
    ):
        a.getparent().remove(a)
    measured = []
    w = 22500
    h = 0
    for index, system in enumerate(systems):
        measures = system.xpath('./*[@class="measure"]')
        assert len(measures) == 4

        def staff_coords(m):
            staves = m.xpath('./*[@class="staff"]')
            return [
                list(map(int, re.findall(r"[0-9]+", a[0].get("d")))) for a in staves
            ]

        starts = [staff_coords(m)[0][0] for m in measures]
        rowYs = [a[1] for a in staff_coords(measures[0])]
        # Allow the low concert-pitch treble line in B to breathe.
        if index == 1:
            rowYs[1] -= 160
            for m in measures:
                m.xpath('./*[@class="staff"]')[1].set("transform", "translate(0,-160)")
                m.xpath('./*[@class="barLine"]')[0][1].set(
                    "transform", "translate(0,-160)"
                )
        measured.append((starts, rowYs))
        h = max(h, rowYs[-1] + 720)
    r.remove(v)
    r.extend(list(v))
    r.set("color", ink)
    r.set("fill", ink)
    r.set("viewBox", f"-500 -400 {w + 900} {h + 1250}")
    r.set("width", str((w + 900) / 10))
    r.set("height", str((h + 1250) / 10))
    return r, measured, w, h
