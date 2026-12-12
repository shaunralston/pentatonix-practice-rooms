"""Optional PDF layout. Supply the four typefaces described in the README."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from fontTools.ttLib import TTFont as ftFont
from fontTools.varLib.instancer import instantiateVariableFont
from lxml import etree as ET
from notation import (
    accent,
    bpm,
    engrave,
    ink,
    key_name,
    mk_layout,
    secondary,
    sections,
    voices,
    xmlscore,
)
from plan import ROOT, bars
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

key_label = key_name


def make_pdf(svg, out, fonts, temp):
    tree, systems, w, h = mk_layout(svg)
    svgfile = temp / "page.svg"
    ET.ElementTree(tree).write(svgfile)
    subprocess.run(
        ["inkscape", str(svgfile), "--export-filename=" + str(temp / "page.pdf")],
        check=True,
    )
    reg = ftFont(fonts / "CormorantGaramond.ttf")
    instantiateVariableFont(reg, {"wght": 600}, inplace=True)
    reg.save(temp / "display.ttf")
    pm.registerFont(TTFont("Corm", str(temp / "display.ttf")))
    for f, wgt in [("Body", "Regular"), ("Mid", "Semibold"), ("Bold", "Bold")]:
        pm.registerFont(TTFont(f, str(fonts / ("OpenSans-" + wgt + ".ttf"))))
    x0 = 77
    x1 = 580
    W, H = 612, 792
    scale = (x1 - x0) / w
    c = canvas.Canvas(str(temp / "frame.pdf"), pagesize=(W, H))
    c.setTitle("Carol of the Bells  |  Rehearsal score")
    c.setAuthor("Traditional Ukrainian melody")

    def txt(x, y, word, size, font="Body", color=ink, align="left", tracking=0):
        obj = c.beginText()
        obj.setFillColor(HexColor(color))
        obj.setFont(font, size)
        obj.setCharSpace(tracking)
        width = pm.stringWidth(word, font, size) + (len(word) - 1) * tracking
        left = x - {"left": 0, "right": 1, "center": 0.5}[align] * width
        obj.setTextOrigin(left, H - y)
        obj.textOut(word)
        obj.setCharSpace(0)
        c.drawText(obj)

    def line(a, b, x, y, color=ink, thick=0.55):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(thick)
        c.line(a, H - b, x, H - y)

    txt(32, 28, "PRACTICE REDUCTION", 8, "Bold", accent, tracking=1.63)
    txt(
        x1,
        28,
        "Pentatonix   •   Home & Family   •   Hallmark Channel",
        8.4,
        "Mid",
        secondary,
        align="right",
    )
    txt(30, 60, "Carol of the Bells", 36, "Corm")
    txt(
        x1,
        56,
        f"{key_label}     /     3/4     /     {bpm} bpm",
        10,
        "Mid",
        ink,
        align="right",
    )
    txt(
        32,
        76,
        "Traditional Ukrainian melody, after Mykola Leontovych’s Shchedryk",
        9.2,
        "Body",
        secondary,
    )
    line(32, 87, x1, 87, "#BE9C5F", 0.65)
    positions = [121, 326, 531]
    positionsPDF = []
    for i, (starts, ys) in enumerate(systems):
        yoffset = positions[i]
        for j, stY in enumerate(ys):
            y = yoffset + (stY - ys[0] + 360) * scale
            txt(x0 - 13, y + 2.6, voices[j], 8.2, "Mid", ink, align="right")
        letter, title, at = sections[i]
        txt(32, yoffset - 13, letter, 11.5, "Bold", accent)
        txt(49, yoffset - 13, title, 11, "Mid", ink)
        txt(
            x1,
            yoffset - 13,
            f"Bars {4 * i + 1}–{4 * i + 4}      /      Live {at}",
            8.5,
            "Mid",
            secondary,
            align="right",
        )
        positionsPDF.append((ys[0], ys[-1] + 720, yoffset))
    line(32, 730, x1, 730, "#BE9C5F", 0.65)
    txt(32, 747, "REHEARSAL NOTES", 7.8, "Bold", accent, tracking=1.2)
    txt(
        32,
        763,
        "This reduction simplifies rhythms and extends some holds.",
        8.6,
        "Body",
        secondary,
    )
    for i, (x, n, note) in enumerate(
        [(308, -0.5, "Say “tss” on beat 1 and the “and” of beat 2.")]
    ):
        y0 = 747
        for j in range(5):
            line(x, y0 + j * 3.5, x + 34, y0 + j * 3.5, ink, 0.28)
        ny = y0 + n * 3.5
        cx = x + 16
        c.setFillColor(HexColor(ink))
        c.circle(cx + 4.5, H - ny, 0.84, stroke=0, fill=1)
        if i == 0:
            line(cx - 1.8, ny - 1.8, cx + 1.8, ny + 1.8, ink, 0.9)
            line(cx - 1.8, ny + 1.8, cx + 1.8, ny - 1.8, ink, 0.9)
        else:
            c.saveState()
            c.translate(cx, H - ny)
            c.rotate(19)
            c.ellipse(-2.4, -1.71, 2.4, 1.71, fill=1, stroke=0)
            c.restoreState()
        line(cx + 2.05, ny, cx + 2.05, ny - 11, ink, 0.46)
        txt(x + 43, y0 + 10, note, 8.8, "Mid")
    c.showPage()
    c.save()
    background = fitz.open(temp / "frame.pdf")
    src = fitz.open(temp / "page.pdf")
    a = src[0].rect.width / (w + 900)
    for row, (top, bottom, yoffset) in enumerate(positionsPDF):
        gapTop = 670
        gapBottom = 650
        if row == 0:
            gapTop = min(gapTop, top + 395)
        if row == 2:
            gapBottom = min(gapBottom, h - bottom + 840)
        clip = fitz.Rect(
            a * 70,
            a * (400 + top - gapTop),
            a * (500 + w + 120),
            a * (400 + bottom + gapBottom),
        )
        target = fitz.Rect(
            x0 - scale * 430,
            yoffset - gapTop * scale,
            x1 + scale * 120,
            yoffset + scale * (bottom - top + gapBottom),
        )
        background[0].show_pdf_page(target, src, 0, clip=clip)
    background.save(out, garbage=4, deflate=True)

    src.close()
    background.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "scores/Rehearsal-score.pdf"
    )
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        make_pdf(engrave(xmlscore(bars, "print")), args.output, args.fonts, Path(work))
