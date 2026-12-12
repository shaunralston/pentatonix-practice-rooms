"""Render a choral practice track from a timed score. No recorded samples used.

Used by mix.py to create the guide harmonies and title music.
Requires Python 3, numpy and scipy.
Input: {"duration": seconds, "events": [{"part": 0, "midi": 58, "start": seconds,
"end": seconds, "strength": 0.9, "syllable": "oo"}, ...]}.
Parts 0..3 = SATB. Part 4 uses MIDI 36/38/42 = kick/snare/hat.
Syllables select vowel colours and articulations, not intelligible speech.
"""

import numpy as np
from scipy import signal

SR = 48000
TAU = 2 * np.pi
PANS = (-0.19, 0.37, -0.38, 0.015, 0.0)
GAIN = (0.91, 0.81, 0.86, 1.10, 0.96)
# Formant centres, widths and relative amplitudes for an average male voice.
# Individual singers scale them for their register and shape them as notes evolve.
VOWELS = {
    "ah": (
        (695, 160, 1.0),
        (1140, 185, 0.62),
        (2460, 215, 0.16),
        (2940, 235, 0.17),
        (3570, 290, 0.09),
    ),
    "oh": (
        (500, 122, 1.0),
        (870, 150, 0.58),
        (2410, 220, 0.12),
        (2820, 225, 0.105),
        (3460, 285, 0.05),
    ),
    "oo": (
        (347, 110, 1.0),
        (690, 135, 0.35),
        (2240, 170, 0.075),
        (2650, 180, 0.07),
        (3420, 245, 0.038),
    ),
    "ih": (
        (473, 157, 1.0),
        (1810, 229, 0.30),
        (2450, 195, 0.245),
        (3000, 207, 0.18),
        (3800, 290, 0.07),
    ),
    "uh": (
        (595, 145, 1.0),
        (1020, 180, 0.52),
        (2350, 190, 0.13),
        (2810, 205, 0.14),
        (3620, 270, 0.07),
    ),
    "ng": (
        (285, 134, 1.0),
        (960, 114, 0.13),
        (1820, 175, 0.12),
        (2480, 163, 0.09),
        (3360, 340, 0.05),
    ),
    "mm": (
        (262, 121, 1.0),
        (755, 148, 0.15),
        (1250, 166, 0.10),
        (2160, 201, 0.07),
        (3180, 285, 0.045),
    ),
}


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rms(y):
    return np.sqrt((y * y).mean() + 1.0e-16)


def air(rng, t, lo, hi):
    f = signal.butter(2, (lo, hi), btype="bandpass", fs=SR, output="sos")
    a = signal.sosfilt(f, rng.standard_normal(len(t)))
    return a / rms(a)


def wavetable(f0, vowel, scale, rng, phase):
    k = np.arange(1, min(85, int(7350 / f0) + 1))
    f = k * f0
    amp = (0.48 + 0.63 * np.clip((190 - f0) / 83, 0, 1)) / k**1.54
    for i, (centre, width, level) in enumerate(VOWELS[vowel]):
        centre *= scale * rng.uniform(0.97, 1.03)
        if i == 0:
            centre = max(centre, f0 * 0.96)
        # A softly rounded resonance with damped distant harmonics
        a = (f - centre) / (width * scale)
        amp += level * rng.uniform(0.84, 1.12) / (1 + a * a) ** 1.25
    if vowel in ("ng", "ih"):
        amp[1] += 0.13
        amp[2] += 0.08
    amp *= k ** (-0.26) * np.exp(-0.5 * (f / 5350) ** 2)
    amp *= rng.uniform(0.87, 1.12, len(f))
    spec = np.zeros(1025, complex)
    spec[k] = amp * np.exp(1j * phase[: len(k)])
    wave = np.fft.irfft(spec)
    wave = wave / rms(wave)
    return np.r_[wave, wave[0]]


def voice(part, e, prev, nxt, singer, rng):
    length = max(0.04, e["end"] - e["start"])
    f0 = 440 * 2 ** ((e["midi"] - 69) / 12)
    sy = (e.get("syllable") or "ah").lower()
    vowel = {
        "oooh": "oo",
        "ooh": "oo",
        "hmm": "mm",
        "ha": "ah",
        "ma": "ah",
        "la": "ah",
        "na": "ah",
        "lu": "oo",
        "yah": "ah",
        "oo": "oo",
        "ding": "ih",
        "da": "ah",
        "dum": "uh",
        "doo": "oo",
        "dong": "oh",
        "di": "ih",
    }.get(sy, sy)
    if vowel not in VOWELS:
        vowel = "ah"
    consonant = sy.startswith("d")
    linked = prev and abs(prev["end"] - e["start"]) < 0.06
    leads = nxt and abs(nxt["start"] - e["end"]) < 0.06
    release = min(length * 0.18, 0.063 if leads else 0.137)
    t = np.arange(round((length + release) * SR)) / SR
    # Each part is a compact three-person unison. Slightly different intonation,
    # vibrato, entrances, diction and radiation keep sustained chords alive.
    centre = (-6, 0, 6)[singer] + rng.normal(0, 2.6)
    bend = np.clip((prev["midi"] - e["midi"]) * 30, -83, 83) if linked else -54
    pitch = centre + bend * np.exp(-t / rng.uniform(0.014, 0.024))
    pitch += rng.uniform(3, 8) * np.sin(TAU * rng.uniform(1.4, 2.7) * t + rng.uniform(0, TAU))
    times = np.arange(0, t[-1] + 0.068, 0.067)
    pitch += np.interp(t, times, rng.normal(0, 2, len(times)))
    vibr = np.sin(TAU * rng.uniform(4.7, 5.8) * t + rng.uniform(0, TAU) + 0.31 * np.sin(6.32 * t))
    pitch += vibr * (2 + rng.uniform(10, 17) * smooth((t - 0.11) / 0.44))
    phase = (np.cumsum(f0 * 2 ** (pitch / 1200) / SR) + rng.uniform()) % 1 * 2048
    ix = phase.astype(np.int32)
    frac = phase - ix
    tract = (1.20, 1.11, 1.0, 0.94)[part] * (0.968, 1.0, 1.031)[singer]
    phases = rng.normal(0, 0.42, 86) - 1.2

    def tone(vowel, shape):
        table = wavetable(f0, vowel, tract * shape, rng, phases)
        return table[ix] + (table[ix + 1] - table[ix]) * frac

    y = tone(vowel, rng.uniform(0.974, 1.026))
    # Morph from an open vowel into the soft nasal resonance of a final n or m.
    close = smooth((t - min(0.16, length * 0.45)) / min(0.16, length * 0.47))
    if sy in ("ding", "dum", "dong"):
        tail = tone("ng" if sy == "ding" else "mm", 0.965)
        y += (tail * 0.68 - y) * close
    else:
        y += (
            (tone(vowel, 0.950) - y)
            * (0.40 + 0.23 * np.sin(11 * t) + 0.12 * vibr)
            * smooth(t / 0.12)
        )
    attack = min(
        length * 0.22, rng.uniform(0.016, 0.031) if consonant else rng.uniform(0.035, 0.073)
    )
    env = smooth(t / attack) * (1 - smooth((t - (length - release * 0.73)) / (release * 1.73)))
    env *= 1 + 0.025 * vibr + 0.038 * np.sin(TAU * 2.1 * t)
    if consonant:
        env *= 0.84 + 0.25 * np.exp(-t / 0.104)
    elif not e.get("shape"):
        env *= 0.93 + 0.13 * np.sin(np.pi * t / length)
    y += air(rng, t, 1150, 7400) * (0.013 + 0.044 * np.exp(-t / 0.035))
    y *= env
    if consonant:
        y += 0.14 * air(rng, t, 1350, 4550) * smooth(t / 0.002) * np.exp(-t / 0.009)
    if not linked and not consonant:
        y += 0.026 * air(rng, t, 450, 3600) * smooth(t / 0.008) * np.exp(-t / 0.061)
    pos = PANS[part] + (singer - 1) * 0.255
    blend = (0.32, 0.90, 0.33) if part == 3 else (0.42, 0.84, 0.43)
    weight = blend[singer] * rng.uniform(0.944, 1.053)
    return y * weight, pos, (0.006, 0, 0.011)[singer] + rng.uniform(-0.0035, 0.0035)


def beat(e, rng):
    t = np.arange(round(0.36 * SR)) / SR
    key = e["midi"]
    if key in (35, 36):
        # Puffed-lip kick, downward pitch curve with a short aspirated attack
        phase = TAU * (58 * t + 128 * 0.026 * (1 - np.exp(-t / 0.026)))
        y = 2.15 * np.tanh(1.38 * np.sin(phase)) * np.exp(-t / 0.080)
        y += air(rng, t, 180, 720) * 1.05 * np.exp(-t / 0.027)
        y += air(rng, t, 1500, 4100) * 0.38 * np.exp(-t / 0.008)
    elif key in (37, 38, 39, 40):
        y = air(rng, t, 1350, 6300) * 0.86 * np.exp(-t / 0.033)
        y += air(rng, t, 540, 1530) * 1.20 * np.exp(-t / 0.020)
        y += (
            1.03
            * np.sin(TAU * (196 * t + 181 * 0.012 * (1 - np.exp(-t / 0.012))))
            * np.exp(-t / 0.026)
        )
    else:
        y = air(rng, t, 5950, 10400) * 0.56 * np.exp(-t / 0.021)
        y += air(rng, t, 3100, 6600) * 0.41 * np.exp(-t / 0.009)
    return y * smooth(t / 0.0018) * smooth((0.36 - t) / 0.052), rng.uniform(-0.09, 0.09), 0.0


def room(dry, part):
    rng = np.random.default_rng(419 + part)
    t = np.arange(round(2.24 * SR)) / SR
    wet = np.zeros_like(dry)
    for ch in range(2):
        ir = air(rng, t, 150, 4760) * np.exp(-t * 3.82) * smooth((t - 0.027) / 0.081)
        ir *= 0.225 / np.linalg.norm(ir)
        for delay, level in [
            (0.018, 0.083),
            (0.028, 0.064),
            (0.043, 0.057),
            (0.055, -0.061),
            (0.074, 0.052),
        ]:
            ir[round(SR * delay * rng.uniform(0.90, 1.10))] += level
        wet[:, ch] = signal.oaconvolve(0.72 * dry[:, ch] + 0.28 * dry[:, 1 - ch], ir)[: len(dry)]
    return dry + wet * (0.47 if part == 4 else 1.0)


def expression(y, e):
    """Retain articulation, gently compensate for beating, then phrase the line.

    Timbre and amplitude are linked. As a note recedes into the background, the
    upper partials soften a little more rapidly than the pitch-carrying core.
    """
    length = e["end"] - e["start"]
    shape = e.get("shape", "")
    if length < 0.22:
        return y
    block = 480
    p = (y * y).mean(axis=1)
    frame = np.pad(p, (0, -len(p) % block)).reshape(-1, block).mean(axis=1)
    t = (np.arange(len(frame)) + 0.5) * block / SR
    f = smooth((t - 0.033) / max(0.1, length - 0.095))
    width = int(np.clip(length / 0.06, 4, 10))
    window = np.hanning(2 * width + 1)
    moving = np.sqrt(
        np.convolve(np.pad(frame, width, mode="edge"), window / window.sum(), "valid") + 0.001
    )
    core = (t >= min(0.092, length * 0.28)) & (t <= length - min(length * 0.20, 0.138))
    mid = np.median(moving[core]) if core.any() else np.median(moving)
    compensate = np.clip((mid / moving) ** 0.8, 0.61, 1.63)
    compensate[~core] = np.interp(t[~core], t[core], compensate[core]) if core.any() else 1.0
    if shape == "even":
        g = np.ones_like(f)
    elif shape == "taper":
        g = 10 ** (-11.6 * f / 20)
    elif shape == "bloom":
        g = 10 ** (
            (-6.8 + 7.6 * smooth((t / length) / 0.53) - 7.4 * smooth((t / length - 0.57) / 0.43))
            / 20
        )
    else:
        g = 1.0 + 0.036 * np.sin(np.pi * f)
    x = np.arange(len(y)) / SR
    gain = np.interp(x, t, g * compensate)
    if shape in ("bloom", "taper"):
        upper = signal.sosfilt(
            signal.butter(2, 1900, btype="highpass", fs=SR, output="sos"), y, axis=0
        )
        y -= (0.26 * (1.0 - np.interp(x, t, g)))[:, None] * upper
    return y * gain[:, None]


def render_part(events, part, n):
    rng = np.random.default_rng(4701 + part)
    result = np.zeros((n, 2), np.float32)
    for i, e in enumerate(events):
        prev = events[i - 1] if i else None
        nxt = events[i + 1] if i + 1 < len(events) else None
        layers = []
        for singer in range(1 if part == 4 else 3):
            y, pos, delay = beat(e, rng) if part == 4 else voice(part, e, prev, nxt, singer, rng)
            at = max(0, round((e["start"] + delay) * SR))
            if at >= n:
                continue
            layers.append((at, y[: n - at], pos))
        if not layers:
            continue
        balance = 1.0
        if part != 4:
            # Compensate for momentary cancellation among unison voices.
            first = min(x[0] for x in layers)
            mono = np.zeros(max(x[0] + len(x[1]) for x in layers) - first)
            for at, y, pos in layers:
                mono[at - first : at - first + len(y)] += y
            expected = np.sqrt(sum((y * y).sum() for _, y, _ in layers) / len(mono))
            balance = np.clip((expected / rms(mono)) ** 0.82, 0.70, 1.6)
        first = min(x[0] for x in layers)
        chord = np.zeros((max(x[0] + len(x[1]) for x in layers) - first, 2))
        for at, y, pos in layers:
            y = y * (e.get("strength", 0.9) * GAIN[part] * balance)
            chord[at - first : at - first + len(y), 0] += y * np.sqrt((1 - pos) * 0.5)
            chord[at - first : at - first + len(y), 1] += y * np.sqrt((1 + pos) * 0.5)
        if part != 4:
            chord = expression(chord, e)
        result[first : first + len(chord)] += chord
    return room(result, part)
