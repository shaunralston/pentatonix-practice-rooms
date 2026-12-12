"""Draw the 1080p lesson with Skia and feed timestamped frames to FFmpeg."""

import argparse
import math
import subprocess
import time
import wave
from functools import lru_cache

import numpy as np
import skia as sk

from analysis_data import live, explanations, guide, instructions, etudes
from paths import ROOT, BUILD, font_paths
from timeline import cuts, FPS, DURATION

W, H = 1920, 1080
faces = {k: sk.Typeface.MakeFromFile(str(v)) for k, v in font_paths().items()}
if any(face is None for face in faces.values()):
    raise ValueError("An input font could not be loaded. Check inputs/fonts.")
BG = "042921"
INK = "0C2D22"
CREAM = "FFF9E9"
MUT = "BED7C7"
DIM = "8FB8A3"
GOLD = "FFDA8C"
AQUA = "91ECCB"
PEACH = "FFA7A2"
SKY = "ABD9F3"
VP = "D8E7ED"
CRAN = "791C36"
RED = "CF3754"


def clamp(x):
    return max(0, min(1, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def fade(t, start, end, d=0.24):
    return ease((t - start) / d) * ease((end - t) / d)


@lru_cache(None)
def font(k, size):
    f = sk.Font(faces[k], size)
    f.setEdging(sk.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    f.setHinting(sk.FontHinting.kNone)
    return f


def color(h, a=1):
    return (int(clamp(a) * 255) << 24) | int(h, 16)


def paint(h, a=1, stroke=0):
    p = sk.Paint(AntiAlias=True, Color=color(h, a))
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
    return p


def rect(x, y, w, h, col, a=1, rad=0, stroke=0):
    if w < 0.01 or h < 0.01:
        return
    r = sk.Rect.MakeXYWH(x, y, w, h)
    p = paint(col, a, stroke)
    if rad:
        c.drawRoundRect(r, rad, rad, p)
    else:
        c.drawRect(r, p)


def line(x, y, X, Y, col, alpha=1, sw=1):
    c.drawLine(x, y, X, Y, paint(col, alpha, sw))


def dot(x, y, r, col, a=1, stroke=0):
    c.drawCircle(x, y, r, paint(col, a, stroke))


def width(s, f, sz, sp=0):
    if not sp:
        return font(f, sz).measureText(s)
    return sum(font(f, sz).measureText(ch) for ch in s) + sp * max(0, len(s) - 1)


def txt(s, x, y, sz=26, col=CREAM, f="s", a=1, align="l", sp=0, limit=None):
    if a <= 0:
        return
    if limit:
        while sz > 1 and width(s, f, sz, sp) > limit:
            sz -= 1
    ft = font(f, sz)
    if align != "l":
        x -= width(s, f, sz, sp) * (1 if align == "r" else 0.5)
    p = paint(col, a)
    if sp != 0:
        for ch in s:
            c.drawString(ch, x, y, ft, p)
            x += ft.measureText(ch) + sp
    else:
        c.drawString(s, x, y, ft, p)


def cap(s, x, y, sz=20, col=GOLD, a=1, align="l", sp=3.1):
    txt(s, x, y, sz, col, "bd", a, align, sp)


def diamond(x, y, r, col, alpha=1):
    path = sk.Path()
    for j, (xx, yy) in enumerate([(x, y - r), (x + r, y), (x, y + r), (x - r, y)]):
        if not j:
            path.moveTo(xx, yy)
        else:
            path.lineTo(xx, yy)
    path.close()
    c.drawPath(path, paint(col, alpha))


def star(x, y, r, col=GOLD, a=1):
    for i in range(8):
        co = math.cos(i * math.pi / 4)
        si = math.sin(i * math.pi / 4)

        def at(d, h=0):
            return x + r * (co * d - si * h), y + r * (si * d + co * h)

        line(*at(0.11), *at(0.97 if i % 2 == 0 else 0.78), col, a, max(0.8, r * 0.052))
        for k in [-1, 1]:
            line(*at(0.41), *at(0.59, 0.19 * k), col, a, max(1, r * 0.043))
    diamond(x, y, r * 0.19, col, a)


def image_at(img, x, y, w, h, a=1):
    p = sk.Paint(Alphaf=clamp(a))
    c.drawImageRect(img, sk.Rect.MakeXYWH(x, y, w, h), sk.SamplingOptions(sk.FilterMode.kLinear), p)


def pitch(m):
    if isinstance(m, str):
        return m
    return ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"][m % 12] + str(
        m // 12 - 1
    )


def grad(x, y, w, h, stops):
    p = sk.Paint()
    p.setShader(
        sk.GradientShader.MakeLinear(
            [(x, y), (x, y + h)], [color(k, a) for _, k, a in stops], [i for i, _, _ in stops]
        )
    )
    c.drawRect(sk.Rect.MakeXYWH(x, y, w, h), p)


def recorded_energy():
    with wave.open(str(BUILD / "master.wav"), "rb") as f:
        assert f.getframerate() == 48000 and f.getnchannels() == 2
        dat = (
            np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 480, 2).astype("f")
            / 32768
        )
    return np.sqrt(np.convolve(np.mean(dat * dat, axis=(1, 2)), [0.1, 0.2, 0.4, 0.2, 0.1], "same"))


env = recorded_energy()


def mixlevel(t):
    i = max(0, min(len(env) - 1, int(t * 100)))
    return min(1.0, (float(env[i]) * 4.3) ** 0.66)


def loadstill(name):
    return sk.Image.MakeFromEncoded(sk.Data.MakeFromFileName(str(BUILD / name)))


wide = loadstill("wide.png")
last = loadstill("last.png")
clips = [
    np.memmap(BUILD / f"v{i}.bgra", dtype="uint8", mode="r", shape=((b - a) * FPS, 578, 1096, 4))
    for i, (a, b, r) in enumerate(cuts)
]


def berry(x, y, r):
    dot(x, y, r, "922138")
    dot(x - r * 0.09, y - r * 0.12, r * 0.8, "C43644")
    dot(x - r * 0.26, y - r * 0.4, r * 0.24, "FFA9A0", 0.93)


def leaf(x, y, angle, size):
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    c.scale(size, size)
    path = sk.Path()
    path.moveTo(0, 0)
    path.cubicTo(16, -2, 9, -13, 22, -9)
    path.quadTo(26, -17, 37, -11)
    path.quadTo(44, -12, 54, -17)
    path.quadTo(50, -8, 50, -1)
    path.quadTo(42, -1, 39, 8)
    path.quadTo(33, 3, 25, 10)
    path.quadTo(19, 6, 15, 10)
    path.quadTo(9, 4, 0, 0)
    path.close()
    c.drawPath(path, paint("24835D"))
    c.drawPath(path, paint("9DD29A", 0.9, 1))
    line(4, 0, 51, -15, "BEDC9F", 0.7, 0.9)
    c.restore()


def sprig(x, y, angle, size):
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    c.scale(size, size)
    for j in range(2):
        c.save()
        if j:
            c.scale(-1, 1)
        for deg, length in [(-16, 84), (10, 82), (-43, 53)]:
            c.save()
            c.rotate(deg)
            line(0, 0, length, 0, GOLD, 0.72, 1.2)
            for k in range(7, int(length) - 8, 6):
                for side in (-1, 1):
                    col = "6ABF89" if (k + side) % 4 == 0 else "3A9367"
                    v = 13 * math.sin(k / length * math.pi) ** 0.85
                    line(k, 0, k + v, side * v, col, 0.94, 1.7)
            c.restore()
        leaf(4, 0, 17, 1.04)
        leaf(1, -2, -17, 0.75)
        c.restore()
    for u, v in [(-9, 6), (0, -8), (9, 7)]:
        berry(u, v, 9.3)
    c.restore()


def makebg():
    global c
    y, x = np.mgrid[:H, :W]
    u = np.exp(-((x - 1220) ** 2 + (y - 200) ** 2) / 1200000)
    v = np.exp(-((x - 40) ** 2 + (y - 420) ** 2) / 730000)
    n = np.random.default_rng(789).normal(0, 1.3, (H, W))
    arr = np.dstack(
        [
            22 + u * 24 + v * 12 + n,
            33 + u * 30 + v * 13 + n,
            3 + u * 3 + v * 2 + n,
            np.full_like(y, 255),
        ]
    ).astype("uint8")
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    c.drawImage(sk.Image.fromarray(arr, colorType=sk.ColorType.kBGRA_8888_ColorType), 0, 0)
    grad(0, 0, 1920, 97, [(0, "812039", 1), (1, "5B1526", 1)])
    rect(0, 96, W, 3, GOLD, 0.87)
    rect(0, 101, W, 1, GOLD, 0.29)
    sprig(126, 54, 0, 0.75)
    cap("PENTATONIX", 226, 59, 26, CREAM, 1, "l", 4.6)
    diamond(510, 51, 5, GOLD)
    txt("Hallelujah", 549, 68, 51, CREAM, "d")
    line(69, 1042, 1851, 1042, MUT, 0.25, 1.5)
    return surface.makeImageSnapshot()


back = makebg()


def main_title(t, end):
    tr = t - 110 if end else t
    image_at(last if end else wide, 0, -187, 1920, 1012)
    grad(
        0,
        0,
        W,
        H,
        [
            (0, "032D20", 0.09),
            (0.33, "032D20", 0.01),
            (0.46, "062D22", 0.16),
            (0.57, "062D22", 0.87),
            (0.7, "052E23", 0.99),
            (1, "041E19", 1),
        ],
    )
    grad(0, 0, W, 216, [(0, "140E0C", 0.35), (1, "243C2F", 0)])
    rect(0, 0, W, 10, CRAN)
    rect(0, 10, W, 3, GOLD, 0.8)
    for j in (-1, 1):
        x = 960 + j * 455
        line(960 + j * 238, 636, x - j * 105, 636, GOLD, 0.76, 1.55)
        sprig(x, 636, 0, 1.04)
    for i in range(29):
        x = 60 + (i * 337) % 1804
        y = 45 + ((i * i * 19 + 8 * tr + i * 54) % 940)
        if 258 < y < 557 or (560 < y and 234 < x < 1700):
            continue
        star(x, y, 3 + i % 7, CREAM, 0.4 + 0.3 * math.sin(i + t * 1.7))
    cap("PENTATONIX", 960, 649, 34, GOLD, 1, "c", 10)
    if not end:
        txt("Hallelujah", 960, 858 + 25 * (1 - ease(tr / 0.82)), 210, CREAM, "d", 1, "c")
        txt(
            "Lead vocals, harmony and the shape of a phrase",
            960,
            966,
            43,
            CREAM,
            "s",
            ease((tr - 0.34) / 0.64),
            "c",
        )
    else:
        txt("Pass the lead.", 960, 803, 139, CREAM, "d", 1, "c")
        txt(
            "Trade lines. Match the vowel. Leave room for the next voice.",
            960,
            899,
            40,
            CREAM,
            "s",
            1,
            "c",
        )
        txt(
            "Leonard Cohen   •   Pentatonix, 2016      /      Pitch estimates from the mix      /      Synthesized exercises",
            960,
            991,
            25,
            MUT,
            "s",
            1,
            "c",
        )
    rect(
        0,
        0,
        W,
        H,
        BG,
        1 - ease(tr / 0.35) + ease((tr - (3.51 if end else 4.73)) / (0.46 if end else 0.26)),
    )


def header(t, tag):
    c.drawImage(back, 0, 0)
    cap(tag, 1845, 60, 23, GOLD, 1, "r", 3.4)
    w = (t - 5) / 105
    line(69, 1042, 69 + 1782 * w, 1042, GOLD, 0.95, 3)
    for sec in [5, 13, 29, 46, 58, 68, 77, 86, 98, 110]:
        x = 69 + 1782 * (sec - 5) / 105
        diamond(x, 1042, 7 if t >= sec else 4.5, GOLD if t >= sec else MUT)


def panel(k, details, movement):
    x = 1232
    title, body, key, foot = details
    cap(k, x, 196, 21, GOLD, 1, "l", 2.8)
    txt(title, x, 297 + 7 * (1 - movement), 80, CREAM, "d", 1, "l", 0, 622)
    for i, sub in enumerate(body.split("|")):
        txt(sub, x, 380 + 47 * i, 33, "EBF3EC", "s", 1, "l", 0, 608)
    line(x, 548, 1800, 548, GOLD, 0.52, 1.3)
    star(1827, 548, 16, GOLD, 0.87)
    cap(key, x, 606, 18, AQUA, 1, "l", 2.55)
    txt(foot, x, 676, 43, CREAM, "n", 1, "l", 0, 605)


def flag(x, y, s, color=GOLD):
    w = width(s, "sb", 25) + 61
    rect(x, y - 42, w, 62, "071D19", 0.90, 4)
    rect(x, y - 42, 6, 62, color, 1, 2)
    txt(s, x + 26, y, 25, color, "sb")


def meter(x, y, w, h, t0, t1, t, kind="ribbon", cl=AQUA):
    bar = 6 if kind == "ribbon" else 5
    for i in range(0, int(w), bar):
        s = t0 + (t1 - t0) * i / w
        high = mixlevel(s)
        hh = max(2, h * high)
        level = cl if s <= t else MUT
        if kind == "ribbon":
            rect(x + i, y - hh * 0.5, bar - 2, hh, level, 0.97 if s <= t else 0.46, 1.7)
        else:
            rect(x + i, y - hh, bar - 1.2, hh, level, 0.93 if s <= t else 0.54, 1.2)


def progression(t, notes, a, b, labels, clrs, scale=292, offset=0, wave=None):
    # The practice and source recordings use the same time scale within each scrolling lane.
    x0 = 316
    y0 = 749
    bot = 1006
    x1 = 1850
    pin = 709
    span = (bot - y0) / len(labels)

    def xx(t0):
        return pin + (t0 - t) * scale

    line(68, y0, x1, y0, MUT, 0.38, 1.4)
    line(68, bot, x1, bot, MUT, 0.38, 1.4)
    for j, lab in enumerate(labels):
        y = y0 + j * span
        col = clrs[j]
        if j:
            line(68, y, x1, y, MUT, 0.18, 1.2)
        hit = any(lane == j and start <= t < end for start, end, _, lane in notes)
        if lab == "Mix level":
            hit = True
        dot(89, y + span / 2, 7, col, 1 if hit else 0.47)
        if hit:
            dot(89, y + span / 2, 13, col, 0.48, 1.5)
        txt(lab, 116, y + span / 2 + 9, 26, col, "sb", 1, "l", 0, 182)
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(x0, y0, x1, bot))
    if wave is not None:
        left = max(a, t - (pin - x0) / scale)
        right = min(b, t + (x1 - pin) / scale)
        meter(
            xx(left),
            y0 + (labels.index("Mix level") + 0.5) * span,
            xx(right) - xx(left),
            span * 0.84,
            left + wave,
            right + wave,
            t + wave,
            "ribbon",
            clrs[-1],
        )
    if offset:
        for s in np.arange(a, b + 0.02, offset):
            px = xx(s)
            if x0 <= px <= x1:
                line(px, y0, px, bot, MUT, 0.24, 1.3)
    rect(pin - 9, y0, 18, bot - y0, CREAM, 0.074)
    for u, v, n, j in notes:
        if u >= b or v <= a or xx(v) < x0 or xx(u) > x1:
            continue
        q = xx(u) + 1.8
        w = max(3, xx(v) - q - 1.7)
        if w < 8:
            continue
        col = clrs[j]
        past = t >= v
        on = u <= t < v
        cy = y0 + (j + 0.5) * span
        center = [x[2] for x in notes if x[3] == j and x[0] >= a and x[1] <= b + 0.01]
        if center:
            cy -= (n - (max(center) + min(center)) / 2) * min(
                5.6, (span - 43) / max(2, max(center) - min(center))
            )
        hh = 40 if span > 78 else 34
        rect(q, cy - hh / 2, w, hh, col, 0.98 if on else (0.115 if past else 0.225), 4)
        rect(q, cy - hh / 2, w, hh, col, 0.30 if past else 0.75, 4, 1.4)
        if on:
            rect(q - 4, cy - hh / 2 - 4, w + 8, hh + 8, col, 0.49, 7, 1.6)
        tx = q + min(w / 2, 77)
        if w > 142:
            tx = max(tx, min(pin + 59, q + w - 48))
        if w >= 33:
            txt(
                pitch(n),
                tx,
                cy + 8,
                23,
                INK if on else col,
                "nb",
                0.77 if past else 1,
                "c",
                0,
                w - 5,
            )
    line(pin, y0, pin, bot, CREAM, 0.65, 2.1)
    c.restore()
    for y in (y0, bot):
        diamond(pin, y, 7, CREAM)


def performance(i, t):
    a, b, o = cuts[i]
    s = t - a + o
    header(
        t,
        ["HARMONY", "LEAD TRANSITIONS", "LEAD TRANSITIONS", "EMOTIONAL PHRASING", "LISTEN AGAIN"][
            i
        ],
    )
    v = clips[i][min(len(clips[i]) - 1, max(0, round((t - a) * FPS)))]
    c.drawImage(
        sk.Image.fromarray(v, colorType=sk.ColorType.kBGRA_8888_ColorType, copy=False), 68, 133
    )
    rect(68, 133, 1096, 578, GOLD, 0.65, 0, 1.35)
    chapter = [
        "FIRST REFRAIN",
        "SCOTT TO AVI",
        "AVI TO KIRSTIN",
        "KIRSTIN TO MITCH",
        "FINAL REFRAIN",
    ][i]
    sec, ti, bo, k, f = max((e for e in explanations[i] if e[0] <= t - a), key=lambda e: e[0])
    panel(chapter, (ti, bo, k, f), ease((t - a - sec) / 0.21))
    if i == 0:
        flag(93, 661, "Listen for the upper B-flat", PEACH)
        progression(s, live[i], o, o + b - a, ["Lead", "Harmony", "Bass"], [GOLD, PEACH, AQUA], 280)
    elif i == 1:
        cue = (
            "Scott Hoying    /    Lead"
            if s < 54.82
            else "Follow the bass"
            if s < 57.96
            else "Listen for the hum"
            if s < 61.73
            else "Avi Kaplan    /    Lead"
        )
        flag(93, 661, cue, GOLD if s < 54.82 or s > 57.96 else AQUA)
        progression(s, live[i], o, o + b - a, ["Lead", "Harmony", "Bass"], [GOLD, PEACH, AQUA], 290)
    elif i == 2:
        flag(
            93,
            661,
            "Count the high replies" if s < 117.88 else "Kirstin Maldonado    /    Lead",
            PEACH if s < 117.88 else GOLD,
        )
        progression(s, live[i], o, o + b - a, ["Lead", "Harmony", "Bass"], [GOLD, PEACH, AQUA], 290)
    elif i == 3:
        flag(
            93,
            661,
            "Kirstin Maldonado    /    Lead"
            if s < 163.1
            else "Full ensemble"
            if s < 166.2
            else "Mitch Grassi    /    Lead",
        )
        progression(
            s, live[i], o, o + b - a, ["Pitch cues", "Mix level"], [GOLD, PEACH], 300, wave=a - o
        )
    else:
        flag(
            93,
            661,
            "Follow the upper line"
            if s < 246.67
            else "Release together"
            if s < 249.19
            else "Closed-mouth hum",
        )
        progression(
            s,
            live[i],
            o,
            o + b - a,
            ["Pitch cues", "Mix level", "Support"],
            [GOLD, PEACH, AQUA],
            288,
            wave=a - o,
        )
    rect(0, 104, W, 976, BG, 0.81 * (1 - fade(t, a, b, 0.14)))


def clef(p, y, x0=244, x1=1123, sp=17):
    for k in range(-2, 3):
        line(x0, y + k * sp, x1, y + k * sp, INK, 0.70, 1.6)
    txt(chr(0xE062 if p else 0xE050), x0 + 10, y - sp if p else y + sp, sp * 4, INK, "mu")
    for j in [0, 1]:
        txt(
            chr(0xE260),
            x0 + sp * (3.5 + j),
            y + sp * ((1 if p else 0) - 1.5 * j),
            sp * 4,
            INK,
            "mu",
        )
    for x in [x0, x1]:
        line(x, y - 2 * sp, x, y + 2 * sp, INK, 0.8, 1.55)


def headnote(x, y, mid, p, n, active, sp=17, dur=2, dim=False):
    y = (
        mid
        + ((22 if p else 34) - ((n // 12 - 1) * 7 + [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6][n % 12]))
        * sp
        / 2
    )
    col = CRAN if active else INK
    opacity = 0.27 if dim else 1
    if active:
        dot(x, y, sp * 1.32, "F4BB42", 0.66)
    for k in range(3, 1 + int(abs(y - mid) / sp + 0.01)):
        line(
            x - 1.05 * sp,
            mid + math.copysign(k * sp, y - mid),
            x + sp * 1.05,
            mid + math.copysign(k * sp, y - mid),
            INK,
            0.95,
            1.65,
        )
    txt(chr(0xE0A3 if dur == 2 else 0xE0A4), x - 0.59 * sp, y, sp * 4, col, "mu", opacity)
    st = 1 if y > mid else -1
    line(x + st * sp * 0.54, y, x + st * sp * 0.54, y - st * 3.2 * sp, col, opacity, sp * 0.135)
    if dur == 2 or dur == 1:
        dot(x + 1.14 * sp, y - (sp / 2 if (y - mid) % sp == 0 else 0), sp * 0.15, col, opacity)
    return y


def musicpaper(name, counter):
    rect(68, 133, 1096, 578, "FFF9EA", 1, 10)
    rect(80, 145, 1072, 554, "9B7438", 0.53, 5, 1.5)
    cap(name, 114, 202, 20, CRAN, 1, "l", 2.28)
    cap(counter, 1118, 202, 18, INK, 1, "r", 2)
    line(115, 232, 1116, 232, CRAN, 0.30, 1.4)


def harmonic(rep, elapsed):
    musicpaper("HEAR THE COMMON TONE", "6/8     •     TWO BARS")
    # Each 6/8 bar lasts two seconds. Four passes introduce, then withhold, the common tone.
    current = int(elapsed >= 2)
    centers = [332, 480, 617]
    for j, (label, y) in enumerate(zip(["Upper", "Lead", "Bass"], centers)):
        ispresent = (
            [True, False, False],
            [True, False, True],
            [True, True, True],
            [False, True, True],
        )[rep][j]
        txt(label, 118, y + 9, 25, INK, "sb", 1 if ispresent else 0.48)
        clef(j != 0, y)
        line(729, y - 34, 729, y + 34, INK, 0.79, 1.6)
        for k in range(2):
            cx = 430 + k * 366
            n = [[58, 58], [55, 50], [39, 43]][j][k]
            if not ispresent and j != 0:
                rect(cx + 52, y - 17, 24, 10, INK, 0.53)
                continue
            active = ispresent and current == k and (elapsed % 2 < 1.83)
            headnote(cx, y, y, j != 0, n, active, dim=not ispresent)
            txt(
                pitch(n),
                cx + 98,
                y + 12,
                33,
                CRAN if active else INK,
                "nb",
                1 if ispresent else 0.48,
            )
            if j == 0 and rep == 3:
                txt("You", cx + 215, y + 10, 23, CRAN, "bd")
    x = 413 + 366 * current + 304 * ((elapsed % 2) / 2)
    rect(x - 8, 255, 16, 410, CRAN, 0.065)
    line(x, 256, x, 667, CRAN, 0.68, 2)
    diamond(x, 256, 7, CRAN)


def timing(rep, elapsed):
    musicpaper("FIT THE REPLY BETWEEN BASS NOTES", "6/8     •     TWO BARS")
    # Two bars of six even subdivisions.
    for v in range(2):
        a = 254 + v * 432
        for k in range(6):
            x = a + 36 + 72 * k
            idx = 6 * v + k
            if idx == int(elapsed * 3):
                rect(x - 28, 248, 56, 406, "F2B44B", 0.30, 6)
            accent = k in [0, 3]
            txt(
                str(k + 1),
                x,
                304,
                28,
                CRAN if accent else INK,
                "bd" if accent else "s",
                1 if accent else 0.62,
                "c",
            )
            line(x, 337, x, 649, INK, 0.17, 1.2)
        if v:
            line(a, 263, a, 658, INK, 0.38, 1.65)
    for j, name in enumerate(["Lead", "Reply", "Bass"]):
        y = 387 + 105 * j
        txt(name, 115, y + 10, 26, INK, "sb", 1 if rep >= 2 - j else 0.45)
        line(241, y, 1119, y, INK, 0.27)
    for u, v, num, j in guide[1]:
        if j != 3 or u >= 50:
            continue
        n = pitch(num)
        opening = (u - 46) * 3
        ticks = (v - u) * 3
        px = 254 + opening * 72
        w = ticks * 72
        rect(px, 568, w, 55, "126044", 1 if opening <= elapsed * 3 < opening + ticks else 0.79, 5)
        txt(n, px + w / 2, 605, 23, CREAM, "nb", 1, "c", 0, w - 4)
    for j in range(2):
        x = 254 + 216 + 432 * j
        if rep >= 1:
            rect(x, 464, 115, 55, CRAN, 1 if 3 <= ((elapsed * 3) % 6) < 4.59 else 0.77, 6)
            txt("ah", x + 57.5, 501, 26, CREAM, "sb", 1, "c")
    if rep >= 2:
        for a, b, n, j in guide[1]:
            if j != 0:
                continue
            x = 254 + (a - 54) * 216
            w = (b - a) * 216
            rect(x, 360, w, 54, "E3AA3D", 1 if a - 54 <= elapsed < b - 54 else 0.66, 6)
            txt(pitch(n), x + w / 2, 396, 23, INK, "nb", 1, "c", 0, w - 4)
    playx = 254 + elapsed * 216
    line(playx, 331, playx, 652, CRAN, 0.9, 2.5)
    diamond(playx, 330, 7, CRAN)


def pickup(rep, elapsed):
    musicpaper("THE PICKUP", "PHRASE TIMING")
    # Make the short pickup large enough to sing from. A vertical rule explicitly marks the arrival.
    txt("Start", 195, 316, 40, CRAN, "d", 1, "c")
    txt("Land", 592, 316, 40, CRAN, "d", 1, "c")
    txt("Release", 1009, 316, 40, CRAN, "d", 1, "c")
    line(385, 272, 385, 628, CRAN, 0.45, 1.65)

    def at(v):
        return 123 + min(0.5, v) * 524 + max(0, v - 0.5) * 181

    for ti, tend, n in [
        (0, 0.31, 62),
        (0.34, 0.48, 63),
        (0.5, 1.42, 65),
        (1.50, 1.87, 65),
        (2, 2.43, 65),
        (2.5, 3.92, 67),
    ]:
        x = at(ti)
        w = at(tend) - x
        y = 487 - (n - 62) * 19
        active = ti <= elapsed < tend
        rect(x, y - 32, w, 64, CRAN if active else "16684F", 1 if active else 0.85, 6)
        txt(pitch(n), x + w / 2, y + 10, 28, CREAM, "nb", 1, "c", 0, w - 7)
    if rep:
        for u, v, n in [(0.08, 0.45, 45), (0.5, 2.07, 46), (2.16, 2.42, 45), (2.5, 4.06, 43)]:
            x = at(u)
            w = at(v) - x
            rect(x, 555, w, 49, "E2AD49", 1 if u <= elapsed < v else 0.59, 3)
            txt(pitch(n), x + w / 2, 587, 23, INK, "nb", 1, "c", 0, w - 4)
    else:
        line(123, 580, 385, 580, INK, 0.6, 1.5)
        line(123, 568, 123, 593, INK, 0.58, 2)
        txt("0.50 s", 250, 563, 24, INK, "m", 1, "c")
    xx = at(elapsed)
    line(xx, 338, xx, 626, CRAN, 0.83, 2.75)
    diamond(xx, 338, 7, CRAN)
    txt("The first half-second is expanded.", 616, 663, 23, INK, "s", 0.82, "c")


def dynamic(rep, elapsed):
    musicpaper("THE SHAPE OF THE LINE", "RECORDED LEVELS")
    # Audio envelopes, each drawn on exactly the same amplitude scale.
    for j in range(2):
        y = 405 + j * 193
        st = 86 + 4 * j
        txt(["Even", "Shaped"][j], 116, y - 37, 25, INK, "sb")
        for k in range(174):
            xx = 249 + k * 5
            tt = 4 * k / 174
            h = 125 * mixlevel(st + tt)
            rect(
                xx,
                y - h,
                4,
                h,
                CRAN if j else "13664F",
                1 if tt <= elapsed and j == min(rep, 1) else 0.47,
                1,
            )
        line(244, y + 2, 1124, y + 2, INK, 0.48, 1.2)
        for k, m in enumerate(["D4", "F4", "F4", "G4"]):
            xx = 249 + [0, 0.4, 2, 2.4][k] * 217.5
            txt(m, xx, y + 34, 22, INK, "nb")
        if j == min(rep, 1):
            xx = 249 + elapsed * 217.5
            line(xx, y - 137, xx, y + 10, CRAN, 1, 2.8)
            diamond(xx, y - 137, 7, CRAN)
        if j:
            rect(1021, y - 124, 98, 124, "E9AF47", 0.24, 4)
            txt("rest", 1070, y + 33, 22, CRAN, "sb", 1, "c")


def exercise(i, t):
    a, b, d, parts = etudes[i]
    idx = int((t - a) / d)
    dt = (t - a) % d
    header(t, "SYNTHESIZED PRACTICE   /   " + ["HARMONY", "RHYTHM", "TIMING", "DYNAMICS"][i])
    panel(
        ["HOLD THE HARMONY", "THE HANDOFF", "SING THE PICKUP", "SHAPE THE RELEASE"][i],
        instructions[i][idx],
        ease(dt / 0.2),
    )
    [harmonic, timing, pickup, dynamic][i](idx, dt)
    names = [
        ["Upper", "Lead", "Bass"],
        ["Lead", "Reply 1", "Reply 2", "Bass"],
        ["Lead", "Harmony", "Bass"],
        ["Lead", "Harmony", "Bass"],
    ][i]
    cs = [[PEACH, GOLD, AQUA], [GOLD, PEACH, SKY, AQUA], [GOLD, PEACH, AQUA], [GOLD, PEACH, AQUA]][
        i
    ]
    progression(t, guide[i], a, b, names, cs, 272 if i == 0 else 310, d)
    rect(0, 104, W, 976, BG, 0.86 * (1 - fade(t, a, b, 0.149)))


def frame(t):
    global c
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    if t < 5 or t >= 110:
        main_title(t, t >= 110)
    else:
        for i, (a, b, x) in enumerate(cuts):
            if a <= t < b:
                performance(i, t)
                break
        else:
            for i, (a, b, _, _) in enumerate(etudes):
                if a <= t < b:
                    exercise(i, t)
                    break
    return surface.makeImageSnapshot()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["still", "render"])
    parser.add_argument("times", type=float, nargs="*", help="Seconds to preview in still mode")
    args = parser.parse_args()
    if args.mode == "still":
        for v in args.times or [2.5, 7.4, 22, 55.25, 92.5, 111.3]:
            if v < 0 or v >= DURATION:
                parser.error("Time is outside the lesson")
            frame(float(v)).save(str(BUILD / f"f{v}.jpg"), sk.kJPEG, 94)
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra",
            "-s",
            "1920x1080",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            str(BUILD / "master.wav"),
            "-i",
            str(ROOT / "chapters.txt"),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map_chapters",
            "2",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "224k",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=Hallelujah | Pentatonix • Vocal masterclass",
            "-metadata",
            "comment=Selected passages of the 2016 music video. Written by Leonard Cohen. Synthesized examples for rehearsal.",
            "-t",
            str(DURATION),
            str(BUILD / "Hallelujah.mp4"),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pp:
            for m in range(DURATION * FPS):
                fr = frame(m / FPS)
                pp.stdin.write(memoryview(fr))
                if m % 144 == 0:
                    print(m / FPS, time.asctime(), flush=True)
            pp.stdin.close()
            status = pp.wait()
            if status:
                raise subprocess.CalledProcessError(status, cmd)


if __name__ == "__main__":
    main()
