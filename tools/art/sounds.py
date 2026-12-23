"""Make every sound in the game out of noise, sine waves and arithmetic.

    python tools/art/sounds.py [name ...]

Three tricks do most of the work: noise pushed through a filter (wind, fire, blades, breath),
a handful of ringing tones that die away at different speeds (metal, bone, bells), and a buzz
shaped by the resonances of a throat (the dead, the king). Names ending in a number are takes of
the same sound; the game picks one at random.
"""
import os
import sys
import wave

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sounds")
SR = 32000


# --- tools --------------------------------------------------------------------------------------------
def secs(d):
    return np.arange(int(d * SR)) / SR


def band(x, lo=0.0, hi=1e9, steep=3, loop=False):
    """Keep what lies between two pitches."""
    pad = 0 if loop else min(len(x), SR // 4)
    y = np.concatenate([x, np.zeros(pad)])
    f = np.fft.rfftfreq(len(y), 1 / SR)
    gain = 1 / np.sqrt(1 + (f / max(hi, 1)) ** (2 * steep))
    if lo > 0:
        gain = gain / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * steep))
    return np.fft.irfft(np.fft.rfft(y) * gain, len(y))[:len(x)]


def swell(n, peak=0.3, sharp=2.0):
    """Rises to 1 at `peak` of the way through and falls to 0."""
    t = np.linspace(0, 1, n)
    return np.where(t < peak, (t / peak) ** sharp, ((1 - t) / (1 - peak)) ** sharp)


def fall(d, half, attack=0.002):
    t = secs(d)
    return np.minimum(t / attack, 1) * 0.5 ** (t / half)


def ring(d, tones, rng=None):
    """Tones as (pitch, seconds to halve, loudness)."""
    t = secs(d)
    out = np.zeros(len(t))
    for pitch, half, loud in tones:
        phase = rng.uniform(0, 6.28) if rng is not None else 0
        out += loud * np.sin(2 * np.pi * pitch * t + phase) * 0.5 ** (t / half)
    return out * np.minimum(t / 0.0008, 1)


def glide(d, f0, f1, curve=1.0):
    t = np.linspace(0, 1, int(d * SR))
    return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t ** curve)) / SR)


def sweep_noise(rng, d, centres, wide=0.5, peak=0.4, sharp=1.6):
    """A rush of air whose pitch moves through `centres` (Hz)."""
    n = int(d * SR)
    raw = rng.normal(0, 1, n)
    out = np.zeros(n)
    t = np.linspace(0, 1, n)
    for i, c in enumerate(centres):
        at = (i + 0.5) / len(centres)
        out += band(raw, c * (1 - wide * 0.5), c * (1 + wide)) * np.exp(-((t - at) * len(centres) * 0.9) ** 2)
    return out * swell(n, peak, sharp)


def add(base, x, at=0.0, gain=1.0):
    i = int(at * SR)
    need = i + len(x)
    if need > len(base):
        base = np.concatenate([base, np.zeros(need - len(base))])
    base[i:need] += x * gain
    return base


def clicks(rng, d, count, lo, hi, half=0.012, crowd=1.0, loud=0.5):
    """Bones or pebbles knocking: many tiny ringing taps, thicker at the start if crowd > 1."""
    out = np.zeros(int(d * SR))
    for _ in range(count):
        at = d * rng.random() ** crowd * 0.92
        f = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        h = half * rng.uniform(0.6, 1.7)
        tap = ring(h * 8, [(f, h, 1), (f * rng.uniform(1.4, 1.9), h * 0.6, 0.6), (f * rng.uniform(2.3, 2.9), h * 0.4, 0.35)], rng)
        out = add(out, tap, at, rng.uniform(1 - loud, 1.0))
    return out[:int(d * SR)]


def throat(source, vowels, wide=0.16, breath=0.0, rng=None):
    """Pass a buzz through the resonances of a mouth that moves from vowel to vowel."""
    shapes = {"ah": (700, 1150, 2600), "oh": (450, 820, 2500), "oo": (320, 700, 2300), "uh": (560, 1050, 2400), "ee": (300, 2100, 2900), "rr": (420, 1250, 1700)}
    n = len(source)
    if breath and rng is not None:
        source = source + rng.normal(0, breath, n)
    t = np.linspace(0, 1, n)
    out = np.zeros(n)
    k = len(vowels)
    for i, v in enumerate(vowels):
        w = np.clip(1 - np.abs(t * max(1, k - 1) - i), 0, 1) if k > 1 else np.ones(n)
        shaped = sum(band(source, f * (1 - wide), f * (1 + wide), 2) * g for f, g in zip(shapes[v], (1.0, 0.7, 0.3)))
        out += shaped * w
    return out


def buzz(d, pitch, wobble=0.0, rate=5.0, rough=0.0, rng=None):
    t = secs(d)
    f = np.interp(t, np.linspace(0, d, len(np.atleast_1d(pitch))), np.atleast_1d(pitch)) * (1 + wobble * np.sin(2 * np.pi * rate * t))
    if rough:
        f = f * (1 + rough * band(rng.normal(0, 1, len(t)), 0, 40) * 6)
    phase = np.cumsum(f) / SR
    return 2 * (phase % 1) - 1


def room(x, rng, size=1.2, wet=0.35, dark=2600):
    """The echo of a stone room."""
    tail = rng.normal(0, 1, int(size * SR)) * 0.5 ** (secs(size) / (size * 0.16))
    tail = band(tail, 120, dark)
    n = len(x) + len(tail)
    size2 = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, size2) * np.fft.rfft(tail, size2), size2)[:n]
    y = y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
    return add(y * wet, x)


def pluck(pitch, d, bright=0.5, rng=None):
    """A string or a music box tooth."""
    return ring(d, [(pitch, d * 0.16, 1.0), (pitch * 2.0, d * 0.10, 0.45 * bright), (pitch * 3.01, d * 0.06, 0.30 * bright), (pitch * 5.4, d * 0.025, 0.22 * bright)])


def note(name):
    step = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}[name[0]]
    step += name.count("#") - name.count("b")
    return 440.0 * 2 ** ((step + 12 * (int(name[-1]) - 4)) / 12)


def wrap(x, d):
    """Fold whatever rings past the end back over the start, so the loop has no seam."""
    n = int(d * SR)
    out = np.zeros(n)
    for i in range(0, len(x), n):
        part = x[i:i + n]
        out[:len(part)] += part
    return out


SOUNDS = {}


def sound(takes=1, peak=0.8, soft_end=0.01, loop=False):
    def keep(make):
        SOUNDS[make.__name__] = (make, takes, peak, soft_end, loop)
        return make
    return keep


# --- the player ---------------------------------------------------------------------------------------------
@sound(5, 0.55)
def step_stone(rng):
    x = band(rng.normal(0, 1, int(0.16 * SR)), 60, 260) * fall(0.16, 0.016) * 3.0
    scuff = band(rng.normal(0, 1, int(0.12 * SR)), 1300, 4600) * swell(int(0.12 * SR), 0.25, 1.6) * 0.5
    return add(x, scuff, 0.02 + 0.015 * rng.random())


@sound(5, 0.5)
def step_grass(rng):
    x = band(rng.normal(0, 1, int(0.2 * SR)), 500, 3600) * swell(int(0.2 * SR), 0.3, 1.4)
    crackle = np.repeat(rng.random(len(x) // 160 + 1), 160)[:len(x)] ** 3
    return x * (0.35 + crackle) + band(rng.normal(0, 1, len(x)), 50, 180) * fall(0.2, 0.02) * 1.4


@sound(1, 0.4)
def jump(rng):
    return sweep_noise(rng, 0.16, (380, 700, 520), 0.6)


@sound(2, 0.7)
def land(rng):
    x = band(rng.normal(0, 1, int(0.3 * SR)), 40, 190) * fall(0.3, 0.035) * 4
    return add(x, band(rng.normal(0, 1, int(0.18 * SR)), 900, 3800) * swell(int(0.18 * SR), 0.2, 1.8) * 0.5, 0.02)


@sound(3, 0.75)
def hurt(rng):
    d = rng.uniform(0.20, 0.28)
    x = throat(buzz(d, [rng.uniform(150, 175), 128, 100], rough=0.02, rng=rng), ["uh", "oh"], breath=0.25, rng=rng) * swell(int(d * SR), 0.18, 1.1)
    return x


@sound(1, 0.8)
def death(rng):
    x = throat(buzz(1.3, [150, 120, 84, 60], rough=0.03, rng=rng), ["ah", "uh", "oo"], breath=0.4, rng=rng) * swell(int(1.3 * SR), 0.12, 1.2)
    return room(add(x, band(rng.normal(0, 1, int(0.5 * SR)), 35, 150) * fall(0.5, 0.05) * 5, 1.15), rng, 1.4, 0.3)


@sound(1, 0.6)
def drink(rng):
    x = np.zeros(1)
    for i in range(3):
        x = add(x, glide(0.13, 250 + 40 * i, 130, 0.7) * swell(int(0.13 * SR), 0.3, 1.2), i * 0.24, 0.8)
        x = add(x, clicks(rng, 0.09, 5, 500, 1100, 0.008), i * 0.24 + 0.05, 0.35)
    return add(x, sweep_noise(rng, 0.4, (900, 600), 0.6), 0.80, 0.06)


@sound(1, 0.5)
def draw(rng):
    x = sweep_noise(rng, 0.32, (2200, 3400, 5200), 0.35, 0.7)
    return add(x, ring(0.5, [(3150, 0.07, 0.4), (4720, 0.05, 0.3)], rng), 0.24, 0.5)


@sound(3, 0.6)
def whoosh(rng):
    c = rng.uniform(0.9, 1.15)
    return sweep_noise(rng, 0.26, (420 * c, 900 * c, 1700 * c, 900 * c), 0.55, 0.55, 1.7)


@sound(3, 0.75)
def whoosh_heavy(rng):
    c = rng.uniform(0.9, 1.1)
    return sweep_noise(rng, 0.42, (170 * c, 330 * c, 620 * c, 340 * c), 0.7, 0.6, 1.6) + 0.3 * sweep_noise(rng, 0.42, (700, 1400, 800), 0.5, 0.6, 2.2)


@sound(1, 0.7)
def heart(rng):
    thump = lambda f: glide(0.22, f, f * 0.6) * fall(0.22, 0.045, 0.006)
    return add(thump(62), thump(54), 0.20, 0.8)


# --- blows ------------------------------------------------------------------------------------------------------
def thud(rng, deep, d=0.22, grit=0.6):
    x = glide(d, deep, deep * 0.45) * fall(d, d * 0.22) * 1.2
    return x + band(rng.normal(0, 1, len(x)), 180, 1100) * fall(d, 0.022) * grit


@sound(4, 0.85)
def hit_blade(rng):
    s = rng.uniform(0.9, 1.12)
    x = thud(rng, 150 * s)
    x = add(x, ring(0.24, [(2140 * s, 0.022, 0.5), (3370 * s, 0.016, 0.4), (4890 * s, 0.012, 0.3)], rng))
    return add(x, clicks(rng, 0.09, 6, 900, 2600, 0.009), 0.01, 0.35)


@sound(4, 0.95)
def hit_blunt(rng):
    x = thud(rng, 96, 0.34, 1.0)
    return add(x, clicks(rng, 0.16, 15, 500, 1900, 0.013, 1.8), 0.006, 0.55)


@sound(3, 0.85)
def hit_frost(rng):
    x = thud(rng, 130)
    ice = [(rng.uniform(2800, 9000), rng.uniform(0.03, 0.09), rng.uniform(0.1, 0.3)) for _ in range(9)]
    return add(add(x, ring(0.5, ice, rng), 0.012, 0.7), clicks(rng, 0.25, 12, 3000, 8000, 0.006, 1.5), 0.02, 0.25)


@sound(3, 0.7)
def hit_silver(rng):
    s = rng.uniform(0.97, 1.04)
    return add(thud(rng, 190, 0.14, 0.4), ring(0.7, [(2640 * s, 0.10, 0.5), (5310 * s, 0.07, 0.35), (7960 * s, 0.04, 0.2)], rng), 0.0, 0.7)


@sound(3, 0.8)
def block(rng):
    s = rng.uniform(0.92, 1.1)
    return add(thud(rng, 170, 0.2, 0.9), ring(0.35, [(430 * s, 0.035, 0.7), (985 * s, 0.028, 0.5), (1630 * s, 0.020, 0.4), (2710 * s, 0.03, 0.25)], rng), 0.0, 0.8)


@sound(1, 0.85)
def parry(rng):
    x = ring(1.3, [(1460, 0.18, 0.6), (2325, 0.15, 0.5), (3640, 0.11, 0.4), (5120, 0.08, 0.3), (6830, 0.05, 0.2)], rng)
    return add(x, thud(rng, 210, 0.12, 0.8), 0.0, 0.6)


@sound(1, 0.9)
def guard_break(rng):
    return add(add(thud(rng, 120, 0.3, 1.0), clicks(rng, 0.14, 12, 350, 1300, 0.016, 1.6), 0.0, 0.7), ring(0.4, [(520, 0.05, 0.4), (1210, 0.04, 0.3)], rng))


@sound(2, 0.8)
def shatter(rng):
    return clicks(rng, 0.8, 60, 2600, 9500, 0.016, 2.4, 0.8) + 0.5 * add(np.zeros(int(0.8 * SR)), thud(rng, 160, 0.2))


@sound(1, 0.7)
def freeze(rng):
    x = clicks(rng, 0.8, 46, 2400, 8200, 0.012, 0.6, 0.8)
    return x + 0.25 * sweep_noise(rng, 0.8, (3000, 5200, 7600), 0.3, 0.8)


@sound(1, 1.0)
def slam(rng):
    x = glide(1.1, 78, 27) * fall(1.1, 0.16, 0.003) * 1.6 + band(rng.normal(0, 1, int(1.1 * SR)), 40, 500) * fall(1.1, 0.07) * 1.4
    return room(add(x, clicks(rng, 1.0, 40, 180, 900, 0.02, 1.8), 0.08, 0.35), rng, 1.6, 0.4)


# --- the household ---------------------------------------------------------------------------------------------------
def rasp(rng, d, vowels, level=1.0):
    """Breath through a throat that is no longer there."""
    n = int(d * SR)
    return throat(rng.normal(0, 1, n) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * rng.uniform(24, 33) * secs(d)[:n]))), vowels, 0.12) * swell(n, 0.3, 1.2) * level


@sound(3, 0.6)
def bones_wake(rng):
    return add(clicks(rng, 1.1, 22, 700, 2100, 0.012, 0.7), rasp(rng, 0.8, ["oo", "ah"]), 0.35, 0.9)


@sound(3, 0.6)
def bones_alert(rng):
    return add(rasp(rng, 0.65, ["ah", "rr"]) * 1.2, clicks(rng, 0.4, 8, 800, 2300, 0.010), 0.1, 0.5)


@sound(4, 0.55)
def bones_hurt(rng):
    return clicks(rng, 0.22, 9, 700, 2400, 0.012, 1.6)


@sound(2, 0.65)
def bones_die(rng):
    return add(rasp(rng, 0.9, ["ah", "oh", "oo"]), clicks(rng, 0.5, 16, 600, 2000, 0.013, 1.4), 0.0, 0.6)


@sound(3, 0.85)
def bones_scatter(rng):
    x = clicks(rng, 1.5, 58, 520, 2200, 0.013, 2.0, 0.85)
    return add(x, thud(rng, 110, 0.18, 0.5), 0.0, 0.4)


@sound(1, 0.8)
def chair(rng):
    x = clicks(rng, 0.5, 9, 180, 520, 0.030, 1.5) + 0.0
    return add(x, sweep_noise(rng, 0.3, (420, 700, 500), 0.3), 0.0, 0.4)


@sound(1, 0.7)
def bow(rng):
    x = ring(0.4, [(172, 0.035, 0.9), (346, 0.028, 0.6), (521, 0.02, 0.4)], rng)
    return add(x, sweep_noise(rng, 0.22, (1500, 2800, 1600), 0.5, 0.25), 0.01, 0.5)


@sound(3, 0.6)
def arrow_hit(rng):
    return add(ring(0.2, [(610, 0.016, 0.8), (1430, 0.010, 0.5)], rng), band(rng.normal(0, 1, int(0.07 * SR)), 800, 4000) * fall(0.07, 0.01), 0.0, 0.7)


# --- the larder -----------------------------------------------------------------------------------------------------------
def chitter(rng, d, rate, low=1700, high=5200, deep=1.0):
    n = int(d * SR)
    t = secs(d)[:n]
    gate = (np.sin(2 * np.pi * np.cumsum(rate * (1 + 0.35 * np.sin(2 * np.pi * 3.1 * t))) / SR) > 0.35).astype(float)
    return band(rng.normal(0, 1, n) * band(gate, 0, 900), low * deep, high * deep) * swell(n, 0.3, 1.0)


def hiss(rng, d, low=2600, high=8500):
    n = int(d * SR)
    return band(rng.normal(0, 1, n), low, high) * swell(n, 0.25, 1.1) * (0.75 + 0.25 * np.sin(2 * np.pi * 27 * secs(d)[:n]))


@sound(2, 0.6)
def spider_wake(rng):
    return chitter(rng, 0.7, 34) + 0.5 * hiss(rng, 0.7)


@sound(2, 0.6)
def spider_alert(rng):
    return hiss(rng, 0.55) + 0.7 * chitter(rng, 0.55, 48)


@sound(3, 0.6)
def spider_hurt(rng):
    return chitter(rng, 0.26, 66, 2100, 6400) + 0.6 * hiss(rng, 0.26, 3400)


@sound(2, 0.7)
def spider_die(rng):
    return add(chitter(rng, 0.9, 40) * np.linspace(1, 0.3, int(0.9 * SR)), hiss(rng, 0.8), 0.05, 0.7)


@sound(1, 0.6)
def spider_land(rng):
    return add(clicks(rng, 0.2, 12, 900, 2600, 0.008, 1.5), thud(rng, 130, 0.14, 0.3), 0.0, 0.7)


@sound(2, 0.7)
def spider_bite(rng):
    return add(sweep_noise(rng, 0.2, (900, 2000, 1200), 0.6, 0.6), clicks(rng, 0.08, 4, 900, 1800, 0.012), 0.14, 0.9)


def huge(rng, d, rate, vowels):
    x = chitter(rng, d, rate, 700, 2600) + 0.7 * hiss(rng, d, 1400, 5200)
    return x + 1.4 * throat(buzz(d, [58, 72, 48], rough=0.05, rng=rng), vowels, breath=0.6, rng=rng) * swell(int(d * SR), 0.3, 1.0)


@sound(1, 0.8)
def mother_alert(rng):
    return huge(rng, 1.2, 22, ["rr", "ah", "rr"])


@sound(2, 0.7)
def mother_hurt(rng):
    return huge(rng, 0.4, 38, ["ah", "rr"])


@sound(1, 0.85)
def mother_die(rng):
    return add(huge(rng, 1.8, 20, ["ah", "rr", "oo"]), thud(rng, 70, 0.4, 0.6), 1.2, 1.2)


@sound(1, 0.6)
def spit(rng):
    return sweep_noise(rng, 0.22, (600, 1500, 900), 0.7, 0.3) + 0.4 * add(np.zeros(int(0.22 * SR)), glide(0.10, 420, 180) * swell(int(0.10 * SR)))


@sound(2, 0.65)
def splat(rng):
    return add(band(rng.normal(0, 1, int(0.22 * SR)), 250, 2200) * fall(0.22, 0.03), glide(0.12, 300, 110) * swell(int(0.12 * SR), 0.2), 0.0, 0.6)


# --- the priest and the king --------------------------------------------------------------------------------------------------
def choir(rng, d, pitches, vowels, breath=0.12):
    x = np.zeros(int(d * SR))
    for p in pitches:
        for _ in range(3):
            x += throat(buzz(d, np.atleast_1d(p) * rng.uniform(0.994, 1.006), 0.008, rng.uniform(4.2, 5.6))[:len(x)], vowels, 0.14, breath, rng)
    return x


@sound(1, 0.7)
def priest_wake(rng):
    return room(choir(rng, 2.0, [146, 155], ["oo", "ah", "oo"], 0.5) * swell(int(2.0 * SR), 0.6, 1.3), rng, 1.8, 0.6)


@sound(2, 0.65)
def priest_alert(rng):
    return room(choir(rng, 1.0, [[196, 185, 165], [208, 196, 175]], ["ah", "oh"], 0.5) * swell(int(1.0 * SR), 0.25, 1.2), rng, 1.4, 0.5)


@sound(2, 0.6)
def priest_hurt(rng):
    return choir(rng, 0.4, [[262, 220], [277, 233]], ["ah", "ee"], 0.6) * swell(int(0.4 * SR), 0.15, 1.3)


@sound(1, 0.75)
def priest_die(rng):
    return room(choir(rng, 2.6, [[220, 196, 147, 110], [330, 294, 220, 165]], ["ah", "oh", "oo"], 0.35) * swell(int(2.6 * SR), 0.15, 1.1), rng, 2.2, 0.6)


@sound(1, 0.7)
def ghost_fire(rng):
    x = sweep_noise(rng, 0.8, (500, 1100, 1900, 1200), 0.7, 0.3, 1.3)
    return x + 0.25 * ring(0.8, [(880, 0.2, 0.5), (1318, 0.16, 0.4), (1772, 0.12, 0.3)], rng) * swell(int(0.8 * SR), 0.2, 1.0)


@sound(2, 0.5)
def ghost_puff(rng):
    return sweep_noise(rng, 0.32, (1300, 800, 420), 0.8, 0.12, 1.5)


def royal(rng, d, pitches, vowels, breath=0.35):
    x = throat(buzz(d, pitches, 0.012, 5.2, 0.03, rng), vowels, 0.15, breath, rng)
    under = throat(buzz(d, np.array(pitches) * 0.5, 0.0, 5.0, 0.05, rng), ["oh"], 0.3)
    return (x + 0.8 * under[:len(x)]) * swell(len(x), 0.18, 1.0)


@sound(1, 0.85)
def king_wake(rng):
    return room(royal(rng, 2.2, [52, 66, 78, 70], ["oo", "oh", "ah"], 0.5), rng, 2.0, 0.55)


@sound(1, 0.8)
def king_alert(rng):
    return room(royal(rng, 1.0, [82, 92, 74], ["oh", "ah"]), rng, 1.8, 0.45)


@sound(2, 0.95)
def king_roar(rng):
    return room(royal(rng, 1.1, [78, 116, 124, 90], ["oh", "ah", "ah"], 0.7), rng, 1.8, 0.45)


@sound(1, 0.8)
def king_laugh(rng):
    x = np.zeros(1)
    for i in range(5):
        x = add(x, royal(rng, 0.24, [104 - 5 * i, 84 - 5 * i], ["ah", "oh"], 0.4), i * 0.25, 1.0 - 0.13 * i)
    return room(x, rng, 1.8, 0.45)


@sound(3, 0.75)
def king_hurt(rng):
    return royal(rng, 0.34, [98, 80], ["uh", "oh"], 0.5)


@sound(1, 0.95)
def king_die(rng):
    return room(royal(rng, 4.2, [96, 88, 70, 56, 44], ["ah", "oh", "oh", "oo"], 0.45), rng, 2.6, 0.6)


@sound(1, 0.6)
def wine(rng):
    x = np.zeros(int(2.0 * SR))
    for i in range(90):
        at = 1.7 * (i / 90) ** 1.2
        f = rng.uniform(500, 1500)
        x = add(x, glide(0.03, f, f * 1.6) * swell(int(0.03 * SR)), at, rng.uniform(0.2, 0.7) * (1 - at / 2.2))
    return x + 0.12 * sweep_noise(rng, len(x) / SR, (1800, 1500, 1200), 0.6, 0.2)


# --- the place itself -----------------------------------------------------------------------------------------------------------------
def grind(rng, d, low=45, high=420, chatter=17):
    n = int(d * SR)
    t = secs(d)[:n]
    rough = 0.55 + 0.45 * np.clip(band(rng.normal(0, 1, n), 0, chatter) * 5, -1, 1)
    return (band(rng.normal(0, 1, n), low, high) * rough + 0.35 * band(rng.normal(0, 1, n), 500, 2000) * rough ** 3) * np.minimum(1, np.minimum(t / 0.2, (d - t) / 0.15))


@sound(1, 0.95)
def stone_door(rng):
    x = grind(rng, 5.4) * 1.0 + 0.5 * glide(5.4, 34, 31) * np.minimum(1, secs(5.4) / 0.4)
    return room(add(x, thud(rng, 60, 0.6, 1.2), 5.35, 1.6), rng, 1.8, 0.35)


@sound(1, 0.7)
def slab(rng):
    return add(grind(rng, 0.16, 120, 900, 60) * 0.7, thud(rng, 120, 0.18, 0.7), 0.13, 1.0)


@sound(1, 0.65)
def darts(rng):
    x = np.zeros(1)
    for i in range(6):
        x = add(x, sweep_noise(rng, 0.12, (2400, 3800, 2200), 0.5, 0.15), 0.028 * i, rng.uniform(0.6, 1.0))
    return x


@sound(2, 0.6)
def blade(rng):
    return sweep_noise(rng, 0.55, (260, 560, 980, 560, 280), 0.6, 0.5, 1.6) + 0.10 * ring(0.55, [(1210, 0.12, 0.5), (1930, 0.10, 0.3)], rng) * swell(int(0.55 * SR), 0.5)


@sound(1, 0.8)
def lift(rng):
    d = 6.6
    x = grind(rng, d, 40, 260, 9) * 0.8
    for i in range(int(d / 0.19)):
        x = add(x, ring(0.12, [(rng.uniform(700, 1100), 0.012, 0.7), (rng.uniform(1700, 2600), 0.010, 0.4)], rng), i * 0.19 + 0.02 * rng.random(), 0.35)
    return x


@sound(1, 0.75)
def grille(rng):
    x = np.zeros(1)
    for i in range(11):
        x = add(x, ring(0.3, [(rng.uniform(380, 520), 0.03, 0.7), (rng.uniform(1100, 1500), 0.03, 0.5), (rng.uniform(2400, 3100), 0.02, 0.3)], rng), i * 0.17, 0.7)
    return add(x, thud(rng, 95, 0.3, 0.8), 1.9, 1.0)


@sound(1, 0.7)
def lever(rng):
    return add(ring(0.25, [(310, 0.02, 0.8), (740, 0.018, 0.6), (1900, 0.012, 0.3)], rng), thud(rng, 140, 0.16, 0.6), 0.12, 0.9)


@sound(1, 0.7)
def grate(rng):
    return grind(rng, 0.8, 200, 1400, 40)


@sound(1, 1.0)
def wall_breaks(rng):
    x = glide(0.9, 88, 32) * fall(0.9, 0.12) * 1.3 + band(rng.normal(0, 1, int(0.9 * SR)), 60, 900) * fall(0.9, 0.09) * 1.5
    return add(x, clicks(rng, 1.9, 80, 140, 900, 0.024, 1.9, 0.9), 0.03, 0.75)


@sound(1, 0.8)
def web_burns(rng):
    return fire_noise(rng, 1.7) * swell(int(1.7 * SR), 0.25, 0.8)


def fire_noise(rng, d, loop=False):
    n = int(d * SR)
    x = band(rng.normal(0, 1, n), 70, 520, loop=loop) * (0.8 + 0.2 * band(rng.normal(0, 1, n), 0, 7, loop=loop) * 8)
    pops = np.zeros(n)
    for _ in range(int(d * 13)):
        i = rng.integers(0, n)
        pop = ring(0.02, [(rng.uniform(900, 4200), 0.002, 1.0)], rng) * rng.random() ** 2
        idx = (i + np.arange(len(pop))) % n
        pops[idx] += pop
    return x + 1.6 * pops


@sound(1, 0.8)
def ignite(rng):
    return add(sweep_noise(rng, 0.7, (160, 320, 620, 380), 0.9, 0.25, 1.1), fire_noise(rng, 0.9) * swell(int(0.9 * SR), 0.3), 0.12, 0.6)


@sound(1, 0.7)
def snuff(rng):
    return add(sweep_noise(rng, 0.5, (900, 420, 170), 0.9, 0.12, 1.3), hiss(rng, 0.7, 2600, 7000), 0.08, 0.35)


@sound(1, 0.65)
def chest(rng):
    x = np.zeros(int(0.7 * SR))
    at, gap = 0.0, 0.034
    while at < 0.62:  # a creak is a string of tiny slips
        x = add(x, ring(0.05, [(rng.uniform(360, 420), 0.006, 0.7), (rng.uniform(900, 1050), 0.005, 0.5), (2100, 0.003, 0.3)], rng), at, 0.5)
        at += gap * rng.uniform(0.8, 1.2)
        gap *= 0.975
    return add(x, thud(rng, 120, 0.16, 0.6), 0.66, 0.7)


@sound(1, 0.5)
def page(rng):
    x = np.zeros(int(0.4 * SR))
    for at, d in ((0.0, 0.16), (0.13, 0.12), (0.23, 0.15)):
        x = add(x, band(rng.normal(0, 1, int(d * SR)), 1800, 7500) * swell(int(d * SR), 0.4, 1.5) * (0.4 + np.repeat(rng.random(int(d * SR) // 90 + 1), 90)[:int(d * SR)]), at)
    return x


@sound(2, 0.6)
def cup(rng):
    s = rng.uniform(0.95, 1.06)
    return add(ring(0.5, [(860 * s, 0.05, 0.6), (1990 * s, 0.05, 0.5), (3300 * s, 0.03, 0.3)], rng), thud(rng, 170, 0.12, 0.5), 0.0, 0.5)


@sound(1, 0.95, 1.0)
def bell(rng):
    f = 87.3
    partials = [(0.5, 2.6, 0.55), (1.0, 1.9, 0.8), (1.186, 1.7, 0.62), (1.503, 1.2, 0.35), (2.0, 1.1, 0.7), (2.52, 0.7, 0.28), (2.67, 0.6, 0.25), (3.01, 0.45, 0.3), (4.17, 0.28, 0.22), (5.43, 0.18, 0.15), (6.8, 0.1, 0.12)]
    x = ring(8.5, [(f * r, h, a) for r, h, a in partials] + [(f * r * 1.0035, h, a * 0.6) for r, h, a in partials[:5]], rng)
    x = add(x, band(rng.normal(0, 1, int(0.2 * SR)), 300, 3000) * fall(0.2, 0.012), 0.0, 0.7)
    return room(x, rng, 2.6, 0.35)


# --- small tunes -----------------------------------------------------------------------------------------------------------------------
WALTZ = [("A4", 0, 1), ("D5", 1, 1), ("F5", 2, 1), ("E5", 3, 2), ("D5", 5, 1), ("C#5", 6, 1), ("E5", 7, 1), ("A5", 8, 1), ("F5", 9, 3),
         ("G5", 12, 1), ("F5", 13, 1), ("E5", 14, 1), ("F5", 15, 2), ("D5", 17, 1), ("Bb4", 18, 1), ("A4", 19, 1), ("C#5", 20, 1), ("D5", 21, 3)]
WALTZ_BASS = [("D3", "F3", "A3"), ("A2", "E3", "G3"), ("A2", "C#3", "G3"), ("D3", "F3", "A3"), ("G2", "Bb2", "D3"), ("D3", "F3", "A3"), ("A2", "E3", "G3"), ("D3", "F3", "A3")]


@sound(1, 0.6, 0.4)
def found(rng):
    x = add(pluck(note("A5"), 1.1, 0.8), pluck(note("D6"), 1.3, 0.8), 0.11)
    return x


@sound(1, 0.7, 0.6)
def found_weapon(rng):
    x = np.zeros(1)
    for i, n in enumerate(("D4", "A4", "D5", "F5", "A5", "D6")):
        x = add(x, pluck(note(n), 2.4, 0.7), i * 0.085, 0.8)
    pad = choir(rng, 2.6, [note("D3"), note("A3"), note("F4")], ["oo", "ah"], 0.08) * swell(int(2.6 * SR), 0.35, 1.2)
    return add(x, pad / (np.abs(pad).max() + 1e-9), 0.0, 0.5)


@sound(1, 0.8, 1.0)
def discovery(rng):
    drum = lambda f: glide(1.2, f, f * 0.5) * fall(1.2, 0.18, 0.004)
    x = add(drum(74) * 1.5, drum(66) * 1.0, 0.42)
    pad = choir(rng, 4.6, [note("D3"), note("A3"), note("D4"), note("F4")], ["oo", "ah", "oo"], 0.08) * swell(int(4.6 * SR), 0.4, 1.3)
    return room(add(x, pad / np.abs(pad).max(), 0.25, 0.8), rng, 2.0, 0.35)


@sound(1, 0.75, 1.5)
def peace(rng):
    """The waltz again, in the major this time, and slower."""
    beat, x = 0.62, np.zeros(1)
    bright = {"F5": "F#5", "Bb4": "B4", "C#5": "C#5"}
    for n, at, long in WALTZ:
        x = add(x, pluck(note(bright.get(n, n)), 0.9 + long * beat, 0.6), at * beat, 0.9)
    pad = choir(rng, 24 * beat, [note("D3"), note("A3"), note("F#4")], ["oo", "ah", "ah", "oo"], 0.06) * swell(int(24 * beat * SR), 0.35, 1.0)
    return room(add(x, pad / np.abs(pad).max(), 0.0, 0.42), rng, 2.4, 0.4)


# --- loops ----------------------------------------------------------------------------------------------------------------------------------
def slow(rng, n, period, lo=0.0):
    """A gentle wander, 0..1, that joins up with itself."""
    t = np.arange(n) / n * 2 * np.pi
    x = sum(np.sin(t * k + rng.uniform(0, 6.28)) / k for k in range(1, max(2, int(n / SR / period)) + 1))
    x = (x - x.min()) / np.ptp(x)
    return lo + (1 - lo) * x


@sound(1, 0.5, loop=True)
def loop_valley(rng):
    n = 18 * SR
    raw = rng.normal(0, 1, n)
    x = band(raw, 90, 420, 2, True) * slow(rng, n, 5, 0.25) + 0.45 * band(raw, 500, 1500, 2, True) * slow(rng, n, 3, 0.05) ** 2
    return x + 0.16 * band(rng.normal(0, 1, n), 1800, 5200, 2, True) * slow(rng, n, 4, 0.2) ** 2


@sound(1, 0.5, loop=True)
def loop_tomb(rng):
    d = 24
    n = d * SR
    t = np.arange(n) / SR
    q = lambda f: round(f * d) / d  # whole turns, so the ends meet
    drone = sum(a * np.sin(2 * np.pi * q(f) * t) for f, a in ((36.7, 1.0), (36.95, 0.8), (55.1, 0.5), (55.4, 0.4), (73.4, 0.25), (110.3, 0.10)))
    x = drone * slow(rng, n, 8, 0.45) * 0.55 + band(rng.normal(0, 1, n), 60, 300, 2, True) * slow(rng, n, 6, 0.1) * 1.3
    drips = np.zeros(1)
    for _ in range(11):
        f = rng.uniform(900, 1900)
        drips = add(drips, glide(0.05, f, f * 1.35) * fall(0.05, 0.010), rng.uniform(0, d), rng.uniform(0.15, 0.6))
    return x + wrap(room(drips, rng, 2.2, 0.8, 4000), d) * 0.9


@sound(1, 0.5, loop=True)
def loop_royal(rng):
    """The king's floor: cold air, and somewhere a music box that will not stop."""
    beat = 0.50
    d = 48 * beat * 1.0
    n = int(d * SR)
    tune = np.zeros(1)
    for again in range(1):
        for m, at, long in WALTZ:
            tune = add(tune, pluck(note(m) * 2 * rng.uniform(0.997, 1.003), 1.4, 1.0), at * beat + rng.normal(0, 0.012) + 0.05, rng.uniform(0.6, 0.9))
        for bar, chord in enumerate(WALTZ_BASS):
            for k, m in enumerate(chord):
                tune = add(tune, pluck(note(m) * 2, 1.0, 0.6), (bar * 3 + k) * beat + 0.05, 0.28)
    tune = wrap(room(tune, rng, 2.6, 0.9, 3000), d)
    pad = band(rng.normal(0, 1, n), 200, 620, 2, True) * slow(rng, n, 7, 0.2)
    t = np.arange(n) / SR
    q = lambda f: round(f * d) / d
    low = sum(a * np.sin(2 * np.pi * q(f) * t) for f, a in ((36.7, 0.8), (73.6, 0.4), (110.1, 0.2), (174.8, 0.07)))
    return tune / np.abs(tune).max() * 0.55 + pad * 0.55 + low * 0.22 * slow(rng, n, 9, 0.4)


def taiko(rng, f=72, d=0.7):
    return glide(d, f, f * 0.55, 0.6) * fall(d, 0.09, 0.003) * 1.3 + band(rng.normal(0, 1, int(d * SR)), 120, 900) * fall(d, 0.016) * 0.7


def strings(rng, pitch, d, sharp=False):
    x = sum(buzz(d, pitch * c, 0.004, 5.3) for c in (0.995, 1.0, 1.006))
    x = band(x, 60, 900 if sharp else 620)
    env = fall(d, d * 0.35, 0.012) if sharp else swell(len(x), 0.2, 0.7)
    return x * env[:len(x)]


def battle(rng, beat, bars, chords, tune=None):
    d = beat * 4 * bars
    x = np.zeros(1)
    for bar in range(bars):
        root = chords[bar % len(chords)]
        for k, loud in enumerate((1.0, 0, 0.45, 0.6, 0.85, 0, 0.5, 0.35)):
            if loud:
                x = add(x, taiko(rng, 70 if k in (0, 4) else 104, 0.6), (bar * 4 + k * 0.5) * beat, loud * 0.85)
        if bar % 4 == 3:
            for k in range(6):
                x = add(x, taiko(rng, 120 - 6 * k, 0.35), (bar * 4 + 2.5 + k * 0.25) * beat, 0.35 + 0.07 * k)
        for k in range(8):
            f = note(root) * (2 if k % 4 == 3 else 1)
            x = add(x, strings(rng, f, beat * 0.55, True), (bar * 4 + k * 0.5) * beat, 0.30 if k % 2 else 0.42)
    voices = np.zeros(1)
    fifth = {"D2": ("D3", "A3", "F4"), "Bb1": ("D3", "Bb3", "F4"), "G1": ("D3", "Bb3", "G4"), "A1": ("C#3", "A3", "E4")}
    for bar in range(0, bars, 2):
        part = choir(rng, beat * 8.4, [note(m) for m in fifth[chords[bar % len(chords)]]], ["ah", "oh"], 0.08) * swell(int(beat * 8.4 * SR), 0.25, 0.8)
        voices = add(voices, part, bar * 4 * beat)
    x = add(x, voices / np.abs(voices).max(), 0.0, 0.42)
    if tune:
        for m, at, long in WALTZ:
            x = add(x, strings(rng, note(m) / 2, long * beat * 2.2), (at * 2) * beat * (bars * 4 / 48), 0.42)
    return wrap(room(x, rng, 1.4, 0.22), d)


@sound(1, 0.75, loop=True)
def loop_battle(rng):
    return battle(rng, 60 / 112, 8, ["D2", "D2", "Bb1", "Bb1", "G1", "G1", "A1", "A1"])


@sound(1, 0.8, loop=True)
def loop_king(rng):
    x = battle(rng, 60 / 96, 16, ["D2", "D2", "Bb1", "Bb1", "G1", "G1", "A1", "A1"], True)
    toll = np.zeros(1)
    for bar in (0, 8):
        toll = add(toll, ring(5.0, [(87.3 * r, h, a) for r, h, a in ((0.5, 1.4, 0.5), (1.0, 1.0, 0.8), (1.186, 0.9, 0.6), (2.0, 0.6, 0.6), (3.01, 0.3, 0.3))], rng), bar * 4 * 60 / 96, 0.5)
    return x / np.abs(x).max() + 0.35 * wrap(toll, len(x) / SR)


@sound(1, 0.6, loop=True)
def loop_fire(rng):
    return fire_noise(rng, 5.0, True)


# --- writing them down ----------------------------------------------------------------------------------------------------------------------------
def save(name, x, peak, soft_end, loop):
    x = np.asarray(x, float)
    x = x - x.mean()
    x = x / (np.abs(x).max() + 1e-9) * peak
    if not loop:
        heard = np.nonzero(np.abs(x) > 0.004)[0]  # stop once nobody could hear the rest
        x = x[:heard[-1] + 1]
        n = min(len(x), int(soft_end * SR))
        x[-n:] *= np.linspace(1, 0, n)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    os.makedirs(OUT, exist_ok=True)
    wanted = sys.argv[1:] or list(SOUNDS)
    total = 0
    for name in wanted:
        make, takes, peak, soft_end, loop = SOUNDS[name]
        for take in range(takes):
            rng = np.random.default_rng([sum(map(ord, name)), take])
            save(f"{name}_{take + 1}" if takes > 1 else name, make(rng), peak, soft_end, loop)
            total += 1
    print(f"painted {total} sounds")


if __name__ == "__main__":
    main()
