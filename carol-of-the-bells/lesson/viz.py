"""Skia score, time-synced note overlays and captions for the workshop."""

import itertools
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk
from plan import BAR, Q, events, rehearse

from cues import live, motif

W, H = 1920, 1080
FONT_NAMES = {
    "s": "OpenSans-Regular.ttf",
    "sb": "OpenSans-SemiBold.ttf",
    "bd": "OpenSans-Bold.ttf",
    "n": "DejaVuSans.ttf",
    "nb": "DejaVuSans-Bold.ttf",
    "m": "DejaVuSansMono.ttf",
    "d": "CormorantGaramond-SemiBold.ttf",
    "mu": "Bravura.otf",
}
faces = {}


def load_fonts(folder):
    paths = {f.name.lower(): f for f in folder.iterdir() if f.is_file()}
    for role, name in FONT_NAMES.items():
        path = paths.get(name.lower())
        if role == "mu" and path is None:
            path = paths.get("bravura.ttf")
        if path is None:
            raise FileNotFoundError(f"Missing font in {folder}: {name}")
        face = sk.Typeface.MakeFromFile(str(path))
        if face is None:
            raise ValueError(f"Could not read font: {path}")
        faces[role] = face
    font.cache_clear()


BG = "071F26"
INK = "09242A"
CREAM = "FFF9E9"
MUT = "B3CACA"
DIM = "7F9F9F"
GOLD = "F5CC80"
AQUA = "7DE5D4"
PEACH = "FFA68B"
SKY = "ABBEFF"
VP = "D8E7ED"
COL = [GOLD, PEACH, AQUA, SKY, VP]
LABEL = ["Upper", "Lower", "Pulse", "Bass", "Percussion"]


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
        while width(s, f, sz, sp) > limit:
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

        def at(d, h=0, co=co, si=si):
            return x + r * (co * d - si * h), y + r * (si * d + co * h)

        line(*at(0.11), *at(0.97 if i % 2 == 0 else 0.78), col, a, max(0.8, r * 0.052))
        for k in [-1, 1]:
            line(*at(0.41), *at(0.59, 0.19 * k), col, a, max(1, r * 0.043))
    diamond(x, y, r * 0.19, col, a)


def image_at(img, x, y, w, h, a=1):
    p = sk.Paint(Alphaf=clamp(a))
    c.drawImageRect(
        img, sk.Rect.MakeXYWH(x, y, w, h), sk.SamplingOptions(sk.FilterMode.kLinear), p
    )


def pitch(m):
    if m == 42:
        return "ts"
    return ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"][
        m % 12
    ] + str(m // 12 - 1)


def mkbg():
    y, x = np.mgrid[0:H, 0:W]
    u = np.exp(-((x - 180) ** 2 + (y - 200) ** 2) / 900000)
    v = np.exp(-((x - 1880) ** 2 + (y - 1090) ** 2) / 520000)
    n = np.random.default_rng(420).normal(0, 1.3, (H, W))
    arr = np.dstack(
        [
            32 + u * 23 + v * 20 + n,
            23 + u * 25 + v * 22 + n,
            5 + u * 8 + v * 3 + n,
            np.full_like(y, 255),
        ]
    ).astype("uint8")
    return sk.Image.fromarray(arr, colorType=sk.ColorType.kBGRA_8888_ColorType)


def grad(x, y, w, h, stops):
    p = sk.Paint()
    p.setShader(
        sk.GradientShader.MakeLinear(
            [(x, y), (x, y + h)],
            [color(k, a) for _, k, a in stops],
            [i for i, _, _ in stops],
        )
    )
    c.drawRect(sk.Rect.MakeXYWH(x, y, w, h), p)


def title(t, end=False):
    enter = ease(t / 0.5)
    if not end:
        image_at(hero, 0, 0, W, H, 1)
        rect(0, 0, W, H, BG, 0.15)
        grad(
            0,
            0,
            W,
            H,
            [
                (0, BG, 0.18),
                (0.24, BG, 0.01),
                (0.39, BG, 0.09),
                (0.65, BG, 0.88),
                (0.88, BG, 0.99),
                (1, BG, 1),
            ],
        )
        cy = 660
        line(554, cy, 722, cy, GOLD, 0.68, 1.6)
        line(1198, cy, 1366, cy, GOLD, 0.68, 1.6)
        star(536, cy, 10)
        star(1384, cy, 10)
        cap("PENTATONIX", 960, cy + 12, 35, GOLD, 1, "c", 9)
        txt("Carol of the Bells", 960, 838 + 22 * (1 - enter), 173, CREAM, "d", 1, "c")
        txt(
            "The opening, voice by voice",
            960,
            932,
            43,
            CREAM,
            "s",
            ease((t - 0.18) / 0.6),
            "c",
            0.1,
        )
        rect(0, 0, W, H, BG, (1 - enter) * 0.82 + ease((t - 3.71) / 0.30) * 0.78)
    else:
        for j in range(3):
            for i in range(22):
                x = i * 99 - 58
                v = math.sin(0.005 * x + 0.92 * t + j * 0.23) * 29
                line(
                    x,
                    115 + j * 11 + v,
                    x + 100,
                    115
                    + j * 11
                    + math.sin(0.005 * (x + 100) + 0.92 * t + j * 0.23) * 29,
                    GOLD,
                    0.17,
                    1.3,
                )
                line(
                    x,
                    947 + j * 11 - v,
                    x + 100,
                    947
                    + j * 11
                    - math.sin(0.005 * (x + 100) + 0.92 * t + j * 0.23) * 29,
                    GOLD,
                    0.17,
                    1.3,
                )
        star(960, 243, 38)
        cap("REHEARSAL CHALLENGE", 960, 347, 25, GOLD, 1, "c", 5)
        txt("Switch parts.", 960, 492, 137, CREAM, "d", 1, "c")
        txt(
            "Sing the lower line while a partner takes the top.",
            960,
            585,
            44,
            CREAM,
            "s",
            1,
            "c",
        )
        txt(
            "Trade lines and keep the consonants together.",
            960,
            650,
            44,
            CREAM,
            "s",
            1,
            "c",
        )
        line(728, 737, 1192, 737, GOLD, 0.6, 1.5)
        txt("Pentatonix   /   Carol of the Bells", 960, 818, 32, GOLD, "sb", 1, "c")
        txt(
            "Live excerpts from Home & Family, Hallmark Channel",
            960,
            868,
            29,
            MUT,
            "s",
            1,
            "c",
        )
        rect(0, 0, W, H, BG, 1 - enter + ease((t - 4.84) / 0.45))


def header(t, lt=None, mode=None):
    star(93, 54, 26)
    cap("PENTATONIX", 144, 64, 25, CREAM, 1, "l", 4.2)
    line(392, 38, 392, 71, MUT, 0.5, 1)
    txt("Carol of the Bells", 424, 68, 42, CREAM, "d")
    if lt is not None:
        cap("LIVE", 1228, 63, 22, AQUA, 1, "l", 3)
        dot(1202, 55, 6, AQUA)
        txt("Home & Family", 1343, 64, 26, CREAM, "sb")
        txt(f"00:{lt:04.1f}", 1846, 64, 28, MUT, "m", 1, "r")
    else:
        cap("SYNTHESIZED GUIDE", 1205, 63, 20, AQUA, 1, "l", 2.5)
        txt("3/4    •    96 BPM", 1846, 64, 25, CREAM, "sb", 1, "r")
    line(72, 100, 1848, 100, MUT, 0.28, 1.4)
    line(73, 1040, 1847, 1040, MUT, 0.27, 2)
    x = 73 + 1774 * (t / 76)
    line(73, 1040, x, 1040, GOLD, 0.9, 3)
    diamond(x, 1040, 6, GOLD)


def ribbon(x, y, label, col, alpha=1):
    if alpha < 0.01:
        return
    ww = width(label, "sb", 24) + 54
    rect(x, y - 39, ww, 56, INK, 0.92 * alpha, 4)
    rect(x, y - 39, 5, 56, col, alpha, 2)
    txt(label, x + 24, y - 2, 24, col, "sb", alpha)


def roll(t, notes, lanes, labels, scale, start, stop, bars=None):
    x0 = 294
    x1 = 1848
    y0 = 740
    y1 = 1008
    px = 724
    h = (y1 - y0) / len(lanes)
    x = lambda z: px + (z - t) * scale
    line(72, y0, 1848, y0, MUT, 0.27)
    line(72, y1, 1848, y1, MUT, 0.27)
    for j, part in enumerate(lanes):
        yy = y0 + h * j
        if j:
            line(72, yy, 1848, yy, MUT, 0.137)
        cc = COL[part]
        active = any(e["part"] == part and e["start"] <= t < e["end"] for e in notes)
        dot(88, yy + h / 2, 6.3, cc, 1 if active else 0.35)
        if active:
            dot(88, yy + h / 2, 11, cc, 0.5, 1.5)
        txt(labels[j], 115, yy + h / 2 + 8, 24, cc, "sb", 1 if active else 0.87)
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(x0, y0, x1, y1))
    if bars:
        for b in bars:
            if x0 - 5 < x(b) < x1 + 5:
                line(x(b), y0, x(b), y1, MUT, 0.35, 1.2)
        for a, b in itertools.pairwise(bars):
            if x(b) < x0 or x(a) > x1:
                continue
            for u in [1, 2]:
                xx = x(a + (b - a) * u / 3)
                line(xx, y0, xx, y1, MUT, 0.105)
    for ev in notes:
        p = ev["part"]
        b = ev["start"]
        e = ev["end"]
        m = ev["midi"]
        if p not in lanes or e <= start or b >= stop or x(b) > x1 or x(e) < x0:
            continue
        cc = COL[p]
        loc = lanes.index(p)
        cy = y0 + (loc + 0.5) * h
        if p != 4:
            center = [64, 57, 55, 46, 42][p] if notes is not motif else [62, 67, 70][p]
            cy -= min(
                (h - 35) / 2, max(-(h - 35) / 2, (m - center) * min(4, (h - 32) / 12))
            )
        high = 31 if len(lanes) == 5 else 35
        a = x(b) + 1.6
        w = max(12, x(e) - a - 1.5)
        past = e <= t
        active = b <= t < e
        if p == 4:
            a = x(b)
            w = 35
            diamond(a, cy, 13, cc, 1 if active else 0.4 if past else 0.75)
            if active:
                dot(a, cy, 19 + min(0.12, t - b) * 36, cc, 0.5, 1.8)
            continue
        rect(
            a,
            cy - high / 2,
            w,
            high,
            cc,
            0.95 if active else 0.145 if past else 0.235,
            5,
        )
        if not active:
            rect(a, cy - high / 2, w, high, cc, 0.37 if past else 0.72, 5, 1.45)
        if active:
            rect(a - 3, cy - high / 2 - 3, w + 6, high + 6, cc, 0.52, 7, 1.6)
        s = pitch(m)
        size = 21 if high == 31 else 23
        if w > 32:
            tx = (
                max(a + min(95, w / 2), min(px + 5, a + w - 50))
                if active and w > 190
                else a + min(90, w / 2)
            )
            txt(
                s,
                tx,
                cy + 7.5,
                size,
                INK if active else cc,
                "nb",
                0.7 if past else 1,
                "c",
                0,
                w - 7,
            )
    rect(px - 9, y0, 18, y1 - y0, CREAM, 0.065)
    line(px, y0, px, y1, CREAM, 0.66, 1.85)
    c.restore()
    for yy in [y0, y1]:
        diamond(px, yy, 6, CREAM)


def side(k, head, body, foot, t=0, sub=""):
    X = 1178
    cap(k, X, 177, 20, GOLD, 1, "l", 3.15)
    for i, l in enumerate(head):
        txt(l, X, 276 + i * 78, 80, CREAM, "d", 1, "l", 0, 666)
    y = 276 + 78 * (len(head) - 1) + 65
    for i, l in enumerate(body):
        txt(l, X, y + 45 * i, 32, "DAE8E8", "s", 1, "l", 0, 662)
    line(X, 570, 1846, 570, GOLD, 0.37, 1.5)
    if sub:
        cap(sub, X, 617, 18, AQUA, 1, "l", 2.75)
    txt(foot, X, 678 if sub else 654, 40, CREAM, "n", 1, "l", 0, 670)


def live_scene(t, last=False):
    lt = t - 60 + 34.42 if last else t - 4 + 0.10
    lt = max(34.42 if last else 0.10, min(45.10 if last else 9.89, lt))
    header(t, lt)
    clip = raw2 if last else raw1
    idx = min(len(clip) - 1, max(0, round((t - (60 if last else 4)) * FPS)))
    img = sk.Image.fromarray(
        clip[idx], colorType=sk.ColorType.kBGRA_8888_ColorType, copy=False
    )
    c.drawImage(img, 72, 129)
    rect(72, 129, 1024, 576, CREAM, 0.26, 1, 1.4)
    if last:
        if lt < 38.75:
            side(
                "SELECTED LINES  /  02",
                ["The bell figure"],
                [
                    "Follow the moving voice under",
                    "the held harmony. Give the two",
                    "middle notes one beat together.",
                ],
                "E♭4    D4    E♭4    C4",
                sub="REPEATING LINE",
            )
        else:
            side(
                "SELECTED LINES  /  02",
                ["Keep the pulse"],
                [
                    "The harmony shifts around the",
                    "same four notes. Sing the pattern",
                    "through each chord change.",
                ],
                "1       2   &       3",
                sub="COUNT THE ATTACKS",
            )
        if 37.19 < lt < 42.15:
            ribbon(
                96,
                655,
                "Mitch Grassi    /    Bell figure",
                GOLD,
                fade(lt, 37.19, 42.15),
            )
        if 42.15 < lt < 45.12:
            ribbon(
                96,
                655,
                "Listen for the sustained harmony",
                AQUA,
                fade(lt, 42.15, 45.12),
            )
        roll(
            lt,
            motif,
            [2, 1, 0],
            ["High harmony", "Inner voice", "Bell figure"],
            365,
            34.42,
            45.12,
            [
                34.5,
                35.535,
                36.65,
                37.72,
                38.76,
                39.82,
                40.9,
                41.98,
                43.02,
                44.06,
                45.12,
            ],
        )
    else:
        if lt < 4.013:
            side(
                "SELECTED LINES  /  01",
                ["Two against", "three"],
                ["Tap the three low pulses. Hear", "two crisp accents across them."],
                "G3      G3      G3",
                sub="LISTEN BELOW THE MELODY",
            )
            if lt > 0.34:
                al = fade(lt, 0.34, 4.0)
                ribbon(123, 582, "G pulse", AQUA, al)
                ribbon(641, 582, "Upper line", GOLD, al)
                ribbon(859, 582, "Beatbox", VP, al)
        elif lt < 7.73:
            side(
                "SELECTED LINES  /  01",
                ["Parallel tenths"],
                ["The voices move together,", "a third plus an octave apart."],
                "D3   +   F4",
                sub="LOWEST PAIR IN THE RUN",
            )
            if lt < 5.42:
                ribbon(100, 658, "Turn together", PEACH, fade(lt, 4.02, 5.42, 0.14))
            else:
                ribbon(100, 658, "Short replies", GOLD, fade(lt, 5.44, 7.71, 0.14))
        else:
            side(
                "SELECTED LINES  /  01",
                ["Close thirds"],
                ["Hear the half step from B to C."],
                "B3   →   C4",
                sub="LOWER LINE",
            )
            ribbon(100, 658, "Two voices in thirds", PEACH, fade(lt, 7.72, 9.88, 0.16))
        roll(
            lt,
            live,
            [0, 1, 2, 3, 4],
            ["Upper", "Lower", "G pulse", "Bass", "Percussion"],
            395,
            0,
            9.90,
            [0.992, 2.035, 3.075, 4.104, 5.147, 6.181, 7.218, 8.261, 9.31],
        )


def mu(code, x, y, sz, col, a=1):
    txt(chr(code), x, y, sz, col, "mu", a)


def staff(mid, sp, p, num, t):
    # Bass clef for the pulse and bass, treble for the two melody lines.
    perc = p == 4
    bt = p in (2, 3)
    h = sp * 2
    clr = COL[p]
    name = ["UPPER", "LOWER", "PULSE", "BASS", "PERC."][p]
    st = 209
    ex = 1063
    left = 355
    colw = (ex - left) * 0.5
    cap(name, 93, mid + 6, 19, clr, 1, "l", 1.35)
    for k in range(-2, 3) if not perc else [0]:
        line(st, mid + k * sp, ex, mid + k * sp, MUT, 0.57, 1.2)
    for pos in [st, left + colw, ex]:
        line(
            pos,
            mid - (0.83 * sp if perc else h),
            pos,
            mid + (0.83 * sp if perc else h),
            MUT,
            0.7,
            1.2,
        )
    if not perc:
        mu(
            0xE062 if bt else 0xE050,
            st + 8,
            mid - sp if bt else mid + sp,
            sp * 4,
            CREAM,
        )
        for ix, k in enumerate([1, -0.5, 1.5] if bt else [0, -1.5, 0.5]):
            mu(0xE260, st + sp * (3.61 + ix * 0.86), mid + sp * k, sp * 4, CREAM)
    else:
        mu(0xE069, st + 10, mid, sp * 4, CREAM)
    xx = st + sp * 6.65
    mu(0xE083, xx, mid - sp, sp * 4, CREAM)
    mu(0xE084, xx, mid + sp, sp * 4, CREAM)

    def posY(m):
        if perc:
            return mid
        step = (m // 12 - 1) * 7 + [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6][m % 12]
        return mid + ((3 * 7 + 1 if bt else 4 * 7 + 6) - step) * sp / 2

    for j in range(2):
        track = rehearse[num + j][p]
        moving = 0
        heads = []
        start = left + colw * j
        for ind, (n, d) in enumerate(track):
            ev = num + j + moving / 3
            active = ev - 0.00001 <= (t - 14.5) / BAR < ev + d / 3
            cx = start + 32 + (colw - 12) * moving / 3
            moving += d
            if n == None:
                rect(
                    start + colw * 0.5 - 10,
                    mid - sp if not perc else mid,
                    sp * 1.4,
                    sp * 0.55,
                    MUT,
                    0.72,
                )
                continue
            cy = posY(n)
            for li in range(3, math.floor((abs(cy - mid) + 0.1) / sp) + 1):
                q = mid + li * sp * (1 if cy > mid else -1)
                line(cx - sp * 1.15, q, cx + sp * 1.15, q, MUT, 0.94, 1.5)
            if active:
                dot(cx, cy, sp * 1.48, clr, 0.14)
                dot(cx, cy, sp * 1.21, clr, 0.47, 1.7)
            fill = clr if active else CREAM
            if n == 59:
                mu(0xE261, cx - sp * 1.85, cy, sp * 4, fill)
            symbol = 0xE0A9 if perc else (0xE0A3 if d >= 2 else 0xE0A4)
            if perc:
                for a in [1, -1]:
                    line(
                        cx - sp * 0.52,
                        cy + a * sp * 0.52,
                        cx + sp * 0.52,
                        cy - a * sp * 0.52,
                        fill,
                        1,
                        2.8,
                    )
            else:
                mu(symbol, cx - sp * 0.59, cy, sp * 4, fill)
            if d in [1.5, 3]:
                dot(
                    cx + sp * 1.1,
                    cy
                    - (
                        sp * 0.5
                        if abs((cy - mid) / sp - round((cy - mid) / sp)) < 0.1
                        else 0
                    ),
                    sp * 0.155,
                    fill,
                )
            heads.append([cx, cy, d, fill])
        k = 0
        while k < len(heads):
            x, y, d, fc = heads[k]
            if d == 0.5 and k + 1 < len(heads):
                nx, ny, _, nf = heads[k + 1]
                up = (y + ny) / 2 >= mid
                sign = 1 if up else -1
                xx = x + sign * sp * 0.539
                xxx = nx + sign * sp * 0.539
                yy = y - sign * 3.28 * sp
                yyy = yy + (ny - y) * 0.50
                line(xx, y, xx, yy, fc, 1, sp * 0.13)
                line(xxx, ny, xxx, yyy, nf, 1, sp * 0.13)
                line(xx - sp * 0.067, yy, xxx + sp * 0.067, yyy, CREAM, 1, sp * 0.52)
                k += 2
            else:
                up = y > mid or perc
                sign = 1 if up else -1
                xx = x + sign * sp * (0.505 if perc else 0.545)
                line(
                    xx,
                    y - (sign * sp * 0.38 if perc else 0),
                    xx,
                    y - sign * 3.25 * sp,
                    fc,
                    1,
                    sp * 0.132,
                )
                k += 1


LAB = [
    [
        "A",
        "Two against three",
        [0, 2, 4],
        [
            (
                "G pulse alone",
                "Sing three short Gs per bar.",
                "Leave space after each note.",
            ),
            (
                "Add percussion",
                "Count six. Sing G on 1, 3 and 5.",
                "Add a soft “ts” on 1 and 4.",
            ),
            (
                "Add the upper line",
                "Sing on “da”. Dip from E-flat to",
                "C and back in one breath.",
            ),
            (
                "Put it together",
                "Keep the Gs even. The second",
                "“ts” falls between beats 2 and 3.",
            ),
        ],
    ],
    [
        "B",
        "Parallel tenths",
        [0, 1],
        [
            ("Lower line alone", "Step down from G to D.", "Climb back to F and hold."),
            (
                "Upper line alone",
                "Turn lightly on F. Open the",
                "vowel as you climb to A-flat.",
            ),
            (
                "Stack the lines",
                "Match each attack. Listen for",
                "D and F at the turn.",
            ),
            (
                "Repeat both parts",
                "Switch lines. Land on F and",
                "A-flat without sliding.",
            ),
        ],
    ],
    [
        "C",
        "Close thirds",
        [0, 1, 3, 4],
        [
            (
                "Lower line alone",
                "Sing B-natural. Rise a semitone",
                "to middle C without a scoop.",
            ),
            (
                "Upper line alone",
                "Place E-flat on the offbeat,",
                "then land squarely on D.",
            ),
            ("Pair the voices", "Match vowels as B and D", "rise to C and E-flat."),
            (
                "Bring in the bass",
                "Hear the bass move from G",
                "back to C. Release together.",
            ),
        ],
    ],
]


def crossdisplay(t):
    # Six positions per bar, with an independent 3:2 layer.
    beat = ((t - 14.5) / Q) % 3
    sel = int(beat * 2)
    for j, (cl, slots, name) in enumerate(
        [(AQUA, [0, 2, 4], "G3"), (VP, [0, 3], "ts")]
    ):
        y = 606 + j * 61
        txt(name, 1181, y + 9, 28, cl, "sb")
        for k in range(6):
            x = 1324 + k * 95
            if k in slots:
                dot(x, y, 11, cl, 0.92)
                if k == sel and (j == 0 or t >= 18.25):
                    dot(x, y, 20, cl, 0.86, 2.1)
            else:
                dot(x, y, 4.1, cl, 0.5)
            if j == 0:
                txt(str(k + 1), x, y - 30, 21, CREAM if sel == k else MUT, "m", 1, "c")


def lab(t):
    tt = min(59.499, max(14.50, t))
    seq = (tt - 14.5) / BAR
    no = int(seq // 2) * 2
    group = no // 8
    pair = (no % 8) // 2
    what, title, parts, scripts = LAB[group]
    header(t)
    cap("EXERCISE  " + what, 1178, 177, 21, GOLD)
    txt(title, 1178, 266, 76, CREAM, "d", 1, "l", 0, 667)
    cue = scripts[pair]
    for j, s in enumerate(cue[1:]):
        txt(s, 1178, 348 + j * 46, 32, "E1EDED", "s", 1, "l", 0, 666)
    line(1178, 504, 1846, 504, MUT, 0.29, 1.5)
    if group == 0:
        crossdisplay(tt)
    else:
        if group == 1:
            intervals = ["G3", "F3", "E♭3", "D3", "E♭3", "F3"]
            top = ["B♭4", "A♭4", "G4", "F4", "G4", "A♭4"]
            when = [0, 1, 1.5, 2, 2.5, 3]
            desc = ["m10", "m10", "M10", "m10", "M10", "m10"]
        else:
            intervals = ["D4", "C4", "B3", "C4", "D4", "C4"]
            top = ["F4", "E♭4", "D4", "E♭4", "F4", "E♭4"]
            when = [0, 0.5, 1, 2, 3, 4]
            desc = ["m3", "m3", "m3", "m3", "m3", "m3"]
        k = max(k for k, z in enumerate(when) if z <= (seq - no) * 3 + 1e-5)
        for j in range(6):
            x = 1220 + 113 * j
            if k == j:
                rect(x - 42, 536, 84, 159, CREAM, 0.09, 7)
            for l, (ls, cl) in enumerate([(top, GOLD), (intervals, PEACH)]):
                txt(ls[j], x, 582 + l * 55, 29, cl, "n", 1 if k == j else 0.64, "c")
            txt(desc[j], x, 676, 21, CREAM if k == j else MUT, "m", 1, "c")
    # Engraved rehearsal score with cross-bar tracking.
    cap(cue[0].upper(), 89, 172, 21, AQUA, 1, "l", 2.35)
    bartext = [
        ["WARM-UP", "WARM-UP", "BARS 1–2", "BARS 3–4"],
        ["WARM-UP", "BARS 5–6", "BARS 7–8", "REPEAT 7–8"],
        ["WARM-UP", "WARM-UP", "BARS 9–10", "BARS 11–12"],
    ][group][pair]
    cap(bartext, 1064, 172, 18, MUT, 1, "r", 2.3)
    line(89, 203, 1064, 203, MUT, 0.3, 1.4)
    if group == 0:
        mids = [304, 472, 635]
        sp = 16
    elif group == 1:
        mids = [329, 529]
        sp = 17.0
    else:
        mids = [275, 398, 537, 667]
        sp = 13.7
    xx = 355 + 354 * int(seq - no) + 32 + 342 * ((seq - no) % 1)
    xx = min(1063, xx)
    rect(xx - 13, 221, 26, 474, GOLD, 0.07, 6)
    line(xx, 220, xx, 694, GOLD, 0.63, 2)
    diamond(xx, 220, 6, GOLD)
    for p, m in zip(parts, mids):
        staff(m, sp, p, no, tt)
    line(1110, 131, 1110, 704, MUT, 0.25)
    roll(
        t,
        events,
        parts,
        [LABEL[p] for p in parts],
        333,
        14.5 + group * 15,
        29.5 + group * 15,
        [14.5 + k * BAR for k in range(group * 8, (group + 1) * 8 + 1)],
    )


def frame(t):
    global c
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    c.drawImage(base, 0, 0)
    if t < 4:
        title(t)
    elif t < 14.10:
        live_scene(t)
        rect(0, 0, W, H, BG, 1 - ease((t - 4) / 0.22) + ease((t - 13.75) / 0.35))
    elif t < 59.76:
        lab(t)
        rect(0, 0, W, H, BG, 1 - ease((t - 14.1) / 0.35) + ease((t - 59.5) / 0.26))
    elif t < 70.7:
        live_scene(t, True)
        rect(0, 0, W, H, BG, 1 - ease((t - 59.76) / 0.27) + ease((t - 70.45) / 0.25))
    else:
        title(t - 70.7, True)
    return surface.makeImageSnapshot()


def render(work, clips, fps, result):
    """Render the two extracted clips and the rehearsal score on a shared timebase."""
    global base, hero, raw1, raw2, FPS
    FPS = fps
    base = mkbg()
    raw1, raw2 = [
        np.memmap(
            work / f"clip-{i}.bgra",
            dtype="uint8",
            mode="r",
            shape=(frames, 576, 1024, 4),
        )
        for i, (_, frames) in enumerate(clips)
    ]
    # The title image is generated locally from the user's aligned broadcast.
    hero = sk.Image.fromarray(
        raw1[round(1.5 * fps)], colorType=sk.ColorType.kBGRA_8888_ColorType
    )
    chapters = Path(__file__).with_name("chapters.txt")
    command = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(work / "master.wav"),
        "-f",
        "ffmetadata",
        "-i",
        str(chapters),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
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
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-vf",
        "scale=out_color_matrix=bt709",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=Carol of the Bells | Pentatonix • A vocal workshop",
        "-metadata",
        "comment=Study of two excerpts from Home & Family, Hallmark Channel. Synthesized rehearsal parts with simplified rhythm.",
        "-t",
        "76",
        str(result),
    ]
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
            for i in range(76 * fps):
                image = frame(i / fps)
                proc.stdin.write(memoryview(image))
                if i % (5 * fps) == 0:
                    print(f"Rendered {i // fps}/76 seconds", flush=True)
            proc.stdin.close()
            if proc.wait():
                raise subprocess.CalledProcessError(proc.returncode, command)
    finally:
        del hero, raw1, raw2
