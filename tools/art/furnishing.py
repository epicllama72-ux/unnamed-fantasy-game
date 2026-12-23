"""What Haldor's household left behind: tables laid for a feast, forty-odd pairs of shoes, a
kitchen, webs, gifts nobody opened. Small enough to repeat a lot, so everything is a few faces.

Each prop is drawn standing on z = 0 with its front toward -y, into whatever frame the Kit is in.
"""
import math

from kit import TAU
from mathutils import Matrix, Vector, noise
from sculpt import fused, lay_flesh, pebble, tube
from stonework import boulder, hash01

EMBLEMS = ("crown", "rose", "sword", "sun", "wren")


def cards(k, quad, mat, tone=0.5):
    """A flat cut-out picture on four corners, its top edge last two."""
    k.face([Vector(p) for p in quad], mat, [(0, 0), (1, 0), (1, 1), (0, 1)], tone)


def rope(k, points, r=0.02, mat="rope", tone=0.5):
    for a, b in zip(points[:-1], points[1:]):
        k.beam(a, b, r * 2, r * 2, mat, up=(0.3, 1, 0.1), tone=tone)


def chain(k, top, bottom, size=0.09, mat="iron"):
    top, bottom = Vector(top), Vector(bottom)
    n = max(2, round((top - bottom).length / (size * 1.7)))
    for i in range(n):
        p = top.lerp(bottom, (i + 0.5) / n)
        with k.at(p.x, p.y, p.z, 90 * (i % 2)):
            w, h, t = size * 0.55, size * 1.05, size * 0.28
            for x0, z0, x1, z1 in ((-w, -h * 0.6, -w, h * 0.6), (-w, h * 0.6, 0, h), (0, h, w, h * 0.6), (w, h * 0.6, w, -h * 0.6), (w, -h * 0.6, 0, -h), (0, -h, -w, -h * 0.6)):
                k.beam((x0, 0, z0), (x1, 0, z1), t, t, mat, up=(0, 1, 0), tone=0.5)


# --- light ----------------------------------------------------------------------------------------
def flame(k, x, y, z, tall=0.09, mat="candle_light"):
    k.lathe(x, y, [(0.0, z), (tall * 0.24, z + tall * 0.28), (tall * 0.13, z + tall * 0.62), (0.0, z + tall)], 5, mat, tone=0.7)


def candle(k, x, y, z, tall=0.16, r=0.022, lit=None):
    k.lathe(x, y, [(r * 1.9, z), (r * 1.3, z + 0.012), (r, z + 0.02), (r * 0.94, z + tall), (0.0, z + tall - 0.004)], 7, "wax", tone=0.5 + 0.3 * hash01(x, y))
    if lit:
        flame(k, x, y, z + tall + 0.004, 0.085, lit)


def candle_cluster(k, count, spread, seed=0, lit=None, lit_share=0.4):
    """Stubs burnt down and stuck together over many nights."""
    for i in range(count):
        a, r = TAU * hash01(seed, i), spread * math.sqrt(hash01(seed, i, 1))
        candle(k, math.cos(a) * r, math.sin(a) * r, 0, 0.03 + 0.17 * hash01(seed, i, 2), 0.018 + 0.012 * hash01(seed, i, 3), lit if hash01(seed, i, 4) < lit_share else None)


def candelabrum(k, tall=0.55, arms=2, lit=None):
    k.lathe(0, 0, [(0.10, 0), (0.09, 0.02), (0.025, 0.05), (0.018, tall * 0.5), (0.032, tall * 0.55), (0.016, tall * 0.6), (0.02, tall * 0.9), (0.045, tall * 0.95), (0.0, tall * 0.95)], 8, "bronze")
    candle(k, 0, 0, tall * 0.95, 0.11, 0.018, lit)
    for s in range(arms):
        a = math.pi * s
        c, d = math.cos(a), math.sin(a)
        pts = [(0, 0, tall * 0.55), (c * 0.10, d * 0.10, tall * 0.50), (c * 0.19, d * 0.19, tall * 0.60), (c * 0.20, d * 0.20, tall * 0.80)]
        rope(k, pts, 0.011, "bronze")
        k.lathe(c * 0.20, d * 0.20, [(0.012, tall * 0.78), (0.04, tall * 0.83), (0.0, tall * 0.83)], 7, "bronze")
        candle(k, c * 0.20, d * 0.20, tall * 0.83, 0.09, 0.017, lit)


def standing_candles(k, tall=1.5, lit=None, seed=0):
    """An iron stand with a ring of candles."""
    for i in range(3):
        a = TAU * i / 3
        k.beam((math.cos(a) * 0.28, math.sin(a) * 0.28, 0), (0, 0, 0.32), 0.035, 0.035, "iron")
    k.lathe(0, 0, [(0.022, 0.25), (0.022, tall)], 6, "iron")
    k.lathe(0, 0, [(0.05, tall - 0.06), (0.26, tall), (0.27, tall + 0.03), (0.0, tall + 0.01)], 10, "iron")
    for i in range(6):
        a = TAU * i / 6
        candle(k, math.cos(a) * 0.2, math.sin(a) * 0.2, tall + 0.02, 0.06 + 0.12 * hash01(seed, i), 0.02, lit if hash01(seed, i, 5) < 0.6 else None)


def chandelier(k, r=1.6, drop=5.0, lit=None):
    """A cartwheel of candles hung on chains. The origin is the middle of the wheel."""
    n = 16
    for i in range(n):
        a0, a1 = TAU * i / n, TAU * (i + 1) / n
        k.beam((math.cos(a0) * r, math.sin(a0) * r, 0), (math.cos(a1) * r, math.sin(a1) * r, 0), 0.12, 0.10, "iron", tone=0.4)
        if i % 2 == 0:
            candle(k, math.cos(a0) * r, math.sin(a0) * r, 0.05, 0.10 + 0.08 * hash01(i, r), 0.028, lit if hash01(i, 3) < 0.55 else None)
    for i in range(4):
        a = TAU * i / 4
        k.beam((0, 0, 0), (math.cos(a) * r, math.sin(a) * r, 0), 0.09, 0.08, "iron", tone=0.5)
        chain(k, (0, 0, drop * 0.45), (math.cos(a) * r * 0.96, math.sin(a) * r * 0.96, 0.05), 0.10)
    chain(k, (0, 0, drop), (0, 0, drop * 0.45), 0.14)


def fire_bowl(k, r=0.62, tall=1.05, mat="iron"):
    """A brazier: the thing you light to be safe for a while."""
    for i in range(3):
        a = TAU * i / 3 + 0.4
        k.beam((math.cos(a) * r * 0.85, math.sin(a) * r * 0.85, 0), (math.cos(a) * r * 0.28, math.sin(a) * r * 0.28, tall * 0.62), 0.07, 0.07, mat)
    k.lathe(0, 0, [(r * 0.25, tall * 0.56), (r * 0.72, tall * 0.70), (r, tall * 0.95), (r * 1.06, tall * 0.96), (r * 1.06, tall), (r * 0.92, tall), (r * 0.62, tall * 0.82), (0.0, tall * 0.78)], 12, mat)
    for i in range(6):
        a = TAU * i / 6
        k.lathe(math.cos(a) * r * 1.0, math.sin(a) * r * 1.0, [(0.045, tall - 0.01), (0.0, tall + 0.13)], 4, mat, tone=0.8)
    for i in range(7):
        a, q = TAU * hash01(i, 71), r * 0.55 * hash01(i, 72)
        with k.at(math.cos(a) * q, math.sin(a) * q, tall * 0.84, 360 * hash01(i, 73), Matrix.Rotation(0.5 * hash01(i, 74), 4, "X")):
            k.box(0, 0, -0.04, 0.10, 0.34, 0.09, "charcoal", cell=9)


# --- the table -----------------------------------------------------------------------------------------
def cup(k, x, y, z, state="empty", mat="pewter", size=1.0, turn=0.0, sides=8):
    """state: full, empty or spilt (lying on its side)."""
    s = size
    profile = [(0.0, 0.0), (0.040 * s, 0.002), (0.036 * s, 0.010), (0.010 * s, 0.020), (0.010 * s, 0.070 * s), (0.020 * s, 0.080 * s), (0.043 * s, 0.105 * s), (0.050 * s, 0.150 * s), (0.049 * s, 0.180 * s)]
    if state == "spilt":
        with k.at(x, y, z + 0.047 * s, turn, Matrix.Rotation(math.radians(97), 4, "X")):
            k.lathe(0, 0, [(r, h - 0.09 * s) for r, h in profile], sides, mat, tone=0.6)
            k.lathe(0, 0, [(0.047 * s, 0.09 * s), (0.030 * s, 0.03 * s), (0.0, 0.02 * s)], sides, "tomb_dark", tone=0.2)
        return
    k.lathe(x, y, [(r, z + h) for r, h in profile], sides, mat, tone=0.6)
    if state == "full":
        k.lathe(x, y, [(0.047 * s, z + 0.168 * s), (0.0, z + 0.169 * s)], sides, "wine", tone=0.7)
    else:
        k.lathe(x, y, [(0.047 * s, z + 0.178 * s), (0.030 * s, z + 0.110 * s), (0.0, z + 0.100 * s)], sides, "tomb_dark", tone=0.2)


def spill(k, x, y, z, r, seed=0):
    """An old stain of wine, long since dry."""
    pts = [(x + math.cos(TAU * i / 11) * r * (0.7 + 0.6 * hash01(seed, i)), y + math.sin(TAU * i / 11) * r * (0.7 + 0.6 * hash01(seed, i, 2)), z) for i in range(11)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k.face([(x, y, z), a, b], "stain", tone=0.4)


def plate(k, x, y, z, seed=0):
    k.lathe(x, y, [(0.055, z), (0.105, z + 0.014), (0.108, z + 0.018), (0.062, z + 0.008), (0.0, z + 0.008)], 9, "pewter", tone=0.5)
    pick = hash01(seed, 9)
    if pick < 0.35:
        boulder(k, x, y, z + 0.035, 0.055, 0.045, 0.032, "crust", seed, 0.2, 2)
    elif pick < 0.7:
        k.beam((x - 0.06, y - 0.02, z + 0.025), (x + 0.05, y + 0.03, z + 0.03), 0.018, 0.018, "bone")
        pebble(k, (x + 0.055, y + 0.032, z + 0.03), ((0.014, 0, 0), (0, 0.014, 0), (0, 0, 0.012)), "bone", 0.7, 5, 3)


def jug(k, x, y, z, seed=0):
    k.lathe(x, y, [(0.05, z), (0.085, z + 0.07), (0.080, z + 0.15), (0.040, z + 0.21), (0.050, z + 0.26), (0.0, z + 0.22)], 9, "pewter", tone=0.4 + 0.3 * hash01(seed))
    k.beam((x + 0.045, y, z + 0.24), (x + 0.125, y, z + 0.18), 0.018, 0.018, "pewter")
    k.beam((x + 0.125, y, z + 0.18), (x + 0.082, y, z + 0.09), 0.018, 0.018, "pewter")


def table(k, wide, long, tall=1.0, mat="old_oak", cloth=None, trestles=None):
    """Long along y, centred."""
    boards = max(2, round(wide / 0.4))
    for i in range(boards):
        k.box(-wide / 2 + (i + 0.5) * wide / boards, 0, tall - 0.09, wide / boards - 0.012, long + 0.10 * (hash01(i, long) - 0.5), 0.09, mat, cell=1.6)
    n = trestles or max(2, round(long / 3.4))
    for i in range(n):
        y = -long / 2 + long * (i + 0.5) / n
        k.box(0, y, tall - 0.20, wide * 0.84, 0.13, 0.11, mat, cell=9)
        for s in (-1, 1):
            k.box(s * wide * 0.30, y, 0, 0.16, 0.16, tall - 0.18, mat, cell=9)
        k.box(0, y, 0, wide * 0.78, 0.18, 0.09, mat, cell=9)
    if cloth:
        w = wide * 0.44
        k.panel((-w, -long / 2 - 0.02, tall + 0.004), (w, -long / 2 - 0.02, tall + 0.004), (w, long / 2 + 0.02, tall + 0.004), (-w, long / 2 + 0.02, tall + 0.004), cloth, 1.2, 0.6)
        for s in (-1, 1):  # hanging ends
            y = s * (long / 2 + 0.03)
            q = [(-w, y, tall), (w, y, tall), (w * 0.97, y + s * 0.05, tall - 0.42), (-w * 0.96, y + s * 0.05, tall - 0.36)]
            k.face(q if s > 0 else q[::-1], cloth, tone=0.4)
            k.face(q[::-1] if s > 0 else q, cloth, tone=0.2)


def chair(k, emblem=None, big=1.0, mat="old_oak", arms=False):
    w, d, seat, back = 0.25 * big, 0.23 * big, 0.47 * big, 1.18 * big
    for x in (-w, w):
        k.box(x, -d, 0, 0.055 * big, 0.055 * big, seat if not arms else seat + 0.24 * big, mat, cell=9)
        k.box(x, d, 0, 0.055 * big, 0.055 * big, back, mat, cell=9)
        k.lathe(x, d, [(0.036 * big, back), (0.044 * big, back + 0.04 * big), (0.0, back + 0.085 * big)], 6, mat, tone=0.8)
        if arms:
            k.box(x, 0, seat + 0.22 * big, 0.07 * big, d * 2, 0.045 * big, mat, cell=9, tone=0.8)
    k.box(0, 0, seat - 0.05 * big, w * 2 + 0.05 * big, d * 2 + 0.05 * big, 0.05 * big, mat, cell=9, tone=0.7)
    k.box(0, -d, 0.16 * big, w * 2, 0.03 * big, 0.04 * big, mat, cell=9)
    k.box(0, d, seat + 0.14 * big, w * 2, 0.035 * big, (back - seat - 0.20 * big), mat, cell=9, tone=0.55)
    if emblem:
        for y, turn in ((d - 0.020 * big, 0), (d + 0.020 * big, 180)):
            with k.at(0, y, seat + 0.43 * big, turn):
                badge(k, emblem, 0.17 * big)


def stool(k, mat="old_oak"):
    k.lathe(0, 0, [(0.19, 0.40), (0.20, 0.42), (0.20, 0.46), (0.0, 0.46)], 10, mat, tone=0.7)
    k.lathe(0, 0, [(0.0, 0.40), (0.19, 0.40)], 10, mat, tone=0.2)
    for i in range(3):
        a = TAU * i / 3
        k.beam((math.cos(a) * 0.21, math.sin(a) * 0.21, 0), (math.cos(a) * 0.11, math.sin(a) * 0.11, 0.41), 0.045, 0.045, mat)


def badge(k, kind, r, mat="gold"):
    """The five signs, in low relief on a wall facing -y. Used on the chairs and the door's pedestals."""
    y = -0.012 * max(1.0, r * 5)

    def flat(pts, tone=0.8):
        k.face([(x * r, y, z * r) for x, z in pts], mat, tone=tone)
        for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
            k.face([(x0 * r, y, z0 * r), (x0 * r, 0, z0 * r), (x1 * r, 0, z1 * r), (x1 * r, y, z1 * r)], mat, tone=0.35)

    if kind == "crown":
        flat([(-0.8, -0.55), (0.8, -0.55), (0.8, -0.2), (-0.8, -0.2)])
        for x, h in ((-0.62, 0.75), (0.0, 1.0), (0.62, 0.75)):
            flat([(x - 0.24, -0.14), (x + 0.24, -0.14), (x, h)])
    elif kind == "rose":
        for i in range(5):
            a = TAU * i / 5 + TAU / 4
            c, s = math.cos(a), math.sin(a)
            flat([(0.12 * c + 0.14 * s, 0.12 * s - 0.14 * c), (0.62 * c + 0.40 * s, 0.62 * s - 0.40 * c), (0.92 * c, 0.92 * s), (0.62 * c - 0.40 * s, 0.62 * s + 0.40 * c), (0.12 * c - 0.14 * s, 0.12 * s + 0.14 * c)], 0.6 + 0.08 * i)
    elif kind == "sword":
        flat([(0, -1.0), (0.13, -0.78), (0.13, 0.42), (-0.13, 0.42), (-0.13, -0.78)])
        flat([(-0.55, 0.42), (0.55, 0.42), (0.55, 0.60), (-0.55, 0.60)], 0.6)
        flat([(-0.09, 0.60), (0.09, 0.60), (0.09, 1.0), (-0.09, 1.0)], 0.7)
    elif kind == "sun":
        flat([(math.cos(TAU * i / 8) * 0.42, math.sin(TAU * i / 8) * 0.42) for i in range(8)])
        for i in range(8):
            a = TAU * i / 8
            c, s = math.cos(a), math.sin(a)
            flat([(0.50 * c + 0.15 * s, 0.50 * s - 0.15 * c), (1.0 * c, 1.0 * s), (0.50 * c - 0.15 * s, 0.50 * s + 0.15 * c)], 0.65)
    elif kind == "wren":  # a small bird with its tail cocked
        flat([(-0.55, -0.10), (-0.30, -0.45), (0.10, -0.52), (0.45, -0.25), (0.40, 0.10), (0.0, 0.22), (-0.35, 0.18)])
        flat([(0.42, -0.10), (0.80, 0.80), (0.58, 0.88), (0.28, 0.12)], 0.6)
        flat([(-0.60, 0.05), (-0.36, -0.06), (-0.22, 0.20), (-0.36, 0.46), (-0.62, 0.42), (-0.72, 0.24)], 0.9)
        flat([(-0.70, 0.20), (-0.68, 0.34), (-1.05, 0.24)], 0.5)
        flat([(-0.05, -0.52), (0.02, -0.52), (-0.02, -0.90), (-0.08, -0.90)], 0.4)


# --- at the door -------------------------------------------------------------------------------------------
def shoes(k, kind=0, size=1.0, seed=0):
    """A pair set down side by side, toes toward +y. Boots, slippers, clogs; some very small."""
    mat = ("shoe_leather", "robe_ochre", "linen", "shoe_leather")[kind % 4]
    high = (0.24, 0.055, 0.07, 0.06)[kind % 4]
    for s in (-1, 1):
        with k.at(s * 0.062 * size, 0.012 * (hash01(seed, s) - 0.5), 0, s * -4 + 6 * (hash01(seed, s, 1) - 0.5)):
            z = size
            sole = [(-0.036, -0.12), (0.036, -0.12), (0.040, 0.0), (0.046, 0.08), (0.022, 0.145), (-0.022, 0.145), (-0.046, 0.08), (-0.040, 0.0)]
            top = [(-0.030, -0.115), (0.030, -0.115), (0.032, 0.0), (0.036, 0.075), (0.016, 0.125), (-0.016, 0.125), (-0.036, 0.075), (-0.032, 0.0)]
            lift = [0.075, 0.075, 0.075, 0.055, 0.035, 0.035, 0.055, 0.075]
            tone = 0.35 + 0.4 * hash01(seed, 7)
            for i in range(8):
                j = (i + 1) % 8
                k.face([(sole[i][0] * z, sole[i][1] * z, 0), (sole[j][0] * z, sole[j][1] * z, 0), (top[j][0] * z, top[j][1] * z, lift[j] * z), (top[i][0] * z, top[i][1] * z, lift[i] * z)], mat, tone=tone)
            k.face([(top[i][0] * z, top[i][1] * z, lift[i] * z) for i in (2, 3, 4, 5, 6, 7)], mat, tone=tone + 0.15)
            k.face([(top[i][0] * z, top[i][1] * z, lift[i] * z - 0.02) for i in (0, 1, 2, 7)], "tomb_dark", tone=0.1)
            if high > 0.1:
                k.lathe(0, -0.062 * z, [(0.042 * z, 0.07 * z), (0.050 * z, high * z), (0.040 * z, high * z), (0.0, 0.12 * z)], 7, mat, tone=tone)


def cloak(k, mat, long=1.25, seed=0):
    """Hung on a peg."""
    k.beam((0, 0.02, 0), (0, -0.14, 0.03), 0.04, 0.04, "timber")
    rows = []
    for j in range(5):
        f = j / 4
        w = 0.07 + 0.26 * f ** 0.7
        rows.append([((i / 4 - 0.5) * 2 * w, -0.10 - 0.05 * math.sin(i * 2.2 + seed) * (0.3 + f) - 0.03 * f, 0.02 - long * f + 0.04 * hash01(seed, i) * (j == 4)) for i in range(5)])
    for j in range(4):
        for i in range(4):
            q = [rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1], rows[j][i]]
            k.face(q, mat, tone=0.35 + 0.3 * ((i + j) % 2) + 0.2 * hash01(seed, i))


def smile(k, r=0.7, open_mouth=False, seed=0, mat="carved_stone"):
    """A carved face with its eyes shut, smiling. Every one of them smiles the same way."""
    def skin(p, n):
        import numpy as np
        x, y, z = p.T
        near = y < 0
        mouth = np.exp(-(((z + 0.40 - 0.42 * x * x) / 0.075) ** 2)) * (np.abs(x) < 0.47) * near
        lids = np.exp(-(((z - 0.13 + 0.55 * (np.abs(x) - 0.33) ** 2) / 0.040) ** 2)) * (np.abs(np.abs(x) - 0.33) < 0.19) * near
        out = p + n * (-0.085 * mouth - 0.060 * lids)[:, None]
        return out

    parts = [((0, 0.10, 0.18), 0.74, (0, 0.10, -0.32), 0.60), [(-0.13, -0.55, -0.16), (0.13, -0.55, -0.16), (0, -0.92, -0.17), (-0.07, -0.55, 0.30), (0.07, -0.55, 0.30), (0, -0.70, 0.28)],
             ((-0.38, -0.44, -0.10), 0.20, (-0.26, -0.50, -0.20), 0.17), ((0.38, -0.44, -0.10), 0.20, (0.26, -0.50, -0.20), 0.17), ((-0.40, -0.48, 0.34), 0.10, (0.40, -0.48, 0.34), 0.10)]
    global _smile_faces
    if not _smile_faces:
        mesh = fused(parts, voxel=0.055, smooth=2, faces=640, press=skin)
        for poly in mesh.polygons:
            vs = [mesh.vertices[i] for i in poly.vertices]
            if min(v.co.y for v in vs) < 0.16:
                _smile_faces.append(([v.co.copy() for v in vs], [v.normal.copy() for v in vs]))
    with k.at(matrix=Matrix.Scale(r, 4)):
        for pts, normals in _smile_faces:
            k.face(pts, mat, [(p.x * r, p.z * r) for p in pts], 0.6, normals=normals)
        if open_mouth:
            pebble(k, (0, -0.555, -0.43), ((0.17, 0, 0), (0, 0.055, 0), (0, 0, 0.115)), "tomb_dark", 0.1, 9, 4)


_smile_faces = []


# --- kitchen and larder -----------------------------------------------------------------------------------------
def barrel(k, tall=0.95, r=0.34, lying=False):
    def draw():
        k.lathe(0, 0, [(r * 0.82, 0), (r * 0.98, tall * 0.28), (r, tall * 0.5), (r * 0.98, tall * 0.72), (r * 0.82, tall), (r * 0.76, tall), (r * 0.76, tall - 0.04), (0, tall - 0.04)], 11, "crate")
        for z, q in ((0.10, 0.90), (0.30, 1.0), (0.70, 1.0), (0.90, 0.90)):
            k.lathe(0, 0, [(r * q, tall * z - 0.03), (r * q + 0.014, tall * z - 0.025), (r * q + 0.014, tall * z + 0.025), (r * q, tall * z + 0.03)], 11, "iron")
    if lying:
        with k.at(0, tall / 2, r, 0, Matrix.Rotation(math.radians(90), 4, "X")):
            draw()
    else:
        draw()


def crate(k, w=0.7, d=0.6, h=0.55, lid=True):
    k.box(0, 0, 0, w, d, h, "crate", cell=9)
    for s in (-1, 1):
        k.box(s * (w / 2 - 0.045), -d / 2 - 0.012, 0, 0.08, 0.03, h, "timber", cell=9)
        k.box(s * (w / 2 - 0.045), d / 2 + 0.012, 0, 0.08, 0.03, h, "timber", cell=9)
    k.box(0, 0, h, w + 0.05, d + 0.05, 0.04, "timber", cell=9)


def sack(k, seed=0, mat="linen"):
    s = 0.85 + 0.3 * hash01(seed)
    boulder(k, 0, 0, 0.26 * s, 0.30 * s, 0.24 * s, 0.32 * s, mat, seed + 0.3, 0.25, 3)
    k.lathe(0, 0, [(0.05, 0.50 * s), (0.10, 0.62 * s), (0.0, 0.58 * s)], 6, mat, tone=0.8)


def cauldron(k, r=0.75):
    for i in range(3):  # tripod
        a = TAU * i / 3 + 0.3
        k.beam((math.cos(a) * r * 1.7, math.sin(a) * r * 1.7, 0), (0, 0, 2.55), 0.09, 0.09, "timber")
    chain(k, (0, 0, 2.5), (0, 0, 1.55), 0.11)
    for s in (-1, 1):
        k.beam((0, 0, 1.55), (s * r * 0.95, 0, 1.02), 0.045, 0.045, "iron")
    k.lathe(0, 0, [(0.0, 0.34), (r * 0.62, 0.42), (r, 0.72), (r * 0.98, 0.96), (r * 0.90, 1.03), (r * 1.04, 1.10), (r * 1.04, 1.15), (r * 0.88, 1.12), (r * 0.86, 0.95)], 14, "iron")
    k.lathe(0, 0, [(r * 0.90, 0.93), (0.0, 0.94)], 14, "venom", tone=0.4)
    k.beam((r * 0.3, 0.1, 0.80), (r * 1.15, 0.25, 1.62), 0.045, 0.045, "timber")
    for i in range(10):
        a = TAU * i / 10
        boulder(k, math.cos(a) * r * 1.15, math.sin(a) * r * 1.15, 0.08, 0.2, 0.18, 0.16, "cave_rock", i + 0.7, 0.2, 2)
    for i in range(5):
        a = TAU * hash01(i, 4)
        k.beam((math.cos(a) * 0.55, math.sin(a) * 0.55, 0.07), (-math.cos(a) * 0.3, -math.sin(a) * 0.3, 0.18), 0.12, 0.12, "charcoal")


def hanging_herbs(k, seed=0, hemlock=True, long=0.55):
    """A bunch hung head down to dry. The white flowers are hemlock."""
    k.beam((0, 0, 0), (0, 0, -0.10), 0.05, 0.05, "rope")
    for i in range(7):
        a = TAU * i / 7 + hash01(seed, i)
        r = 0.05 + 0.10 * hash01(seed, i, 2)
        tip = (math.cos(a) * r, math.sin(a) * r, -long * (0.75 + 0.35 * hash01(seed, i, 3)))
        k.beam((math.cos(a) * 0.012, math.sin(a) * 0.012, -0.08), tip, 0.012, 0.012, "dried_leaf", tone=0.4)
        for j in range(3):
            b = TAU * j / 3 + i
            p = Vector(tip) + Vector((math.cos(b) * 0.05, math.sin(b) * 0.05, -0.01))
            if hemlock:
                k.lathe(p.x, p.y, [(0.0, p.z - 0.014), (0.034, p.z), (0.0, p.z + 0.012)], 5, "bone", tone=0.8)
            else:
                k.face([tip, tuple(p), (p.x, p.y, p.z + 0.07)], "dried_leaf", tone=0.6)
                k.face([tip, (p.x, p.y, p.z + 0.07), tuple(p)], "dried_leaf", tone=0.4)


def meat_hook(k, drop=1.1, meat=True, seed=0):
    chain(k, (0, 0, 0), (0, 0, -drop + 0.18), 0.07)
    rope(k, [(0, 0, -drop + 0.18), (0, 0, -drop), (0.06, 0, -drop - 0.06), (0.10, 0, -drop + 0.02)], 0.012, "iron")
    if meat:  # a ham dried black
        k.lathe(0.03, 0, [(0.0, -drop - 0.72), (0.10, -drop - 0.62), (0.14, -drop - 0.42), (0.08, -drop - 0.18), (0.035, -drop - 0.06), (0.0, -drop - 0.02)], 8, "dried_meat", tone=0.3 + 0.4 * hash01(seed))


def oven(k, w=1.9):
    """A bread oven's mouth, stone cold."""
    from stonework import Opening, lining, moulding, wall
    o = Opening(0, w, 1.15, 1.75, 0.75)
    lining(k, o.outline(), 1.5, "cave_rock", 1.0, 0.3)
    wall(k, o.left, o.right, o.sill, o.apex, "tomb_dark", (), 5, 0.2, 1.5)
    k.face([(o.left, 0, 0.75), (o.right, 0, 0.75), (o.right, 1.5, 0.75), (o.left, 1.5, 0.75)], "charcoal")
    moulding(k, o.outline(), [(0, 0), (0, 0.10), (0.26, 0.10), (0.26, 0)], "tomb_trim", 0.7)
    k.box(0, -0.16, 0.60, w + 0.8, 0.42, 0.15, "tomb_trim", cell=9)
    for i in range(6):
        boulder(k, (hash01(i, 8) - 0.5) * w * 0.8, 0.4 + 0.8 * hash01(i, 9), 0.80, 0.14, 0.12, 0.08, "charcoal", i, 0.2, 2)
    return o


def shelf(k, long=2.2, seed=0, rows=3):
    """A rack of jars and bowls."""
    for x in (-long / 2, long / 2):
        k.box(x, 0, 0, 0.07, 0.36, 0.55 * rows + 0.2, "timber", cell=9)
    for j in range(rows):
        z = 0.35 + 0.55 * j
        k.box(0, 0, z, long, 0.36, 0.045, "timber", cell=9)
        x = -long / 2 + 0.18
        while x < long / 2 - 0.12:
            r = 0.055 + 0.055 * hash01(seed, x, j)
            if hash01(seed, x, j, 2) > 0.25:
                h = r * (1.5 + 1.4 * hash01(seed, x, 4))
                k.lathe(x, -0.02, [(r * 0.7, z + 0.045), (r, z + 0.045 + h * 0.4), (r * 0.8, z + 0.045 + h * 0.8), (r * 0.5, z + 0.045 + h), (r * 0.62, z + 0.06 + h), (0, z + 0.05 + h)], 8,
                        ("crust", "pewter", "crock")[int(hash01(seed, x, 5) * 2.99)])
            x += r * 2 + 0.09


# --- spiders' work -------------------------------------------------------------------------------------------------
def web(k, corners, sag=0.12, mat="web"):
    """A sheet of web between four corners, pulled in toward its middle."""
    p = [Vector(c) for c in corners]
    middle = sum(p, Vector()) / 4
    middle += Vector((0, 0, -sag))
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(4):
        j = (i + 1) % 4
        k.face([middle, p[i], p[j]], mat, [(0.5, 0.5), uv[i], uv[j]], tone=0.6)


def cocoon(k, tall=1.7, r=0.32, seed=0, open_face=False):
    """Somebody, wrapped."""
    parts = [((0, 0, tall * 0.22), r * 0.72, (0, 0, tall * 0.62), r), ((0, 0, tall * 0.62), r, (0, 0, tall * 0.90), r * 0.55), ((0, 0, tall * 0.22), r * 0.6, (0, 0, 0.06), r * 0.3)]

    def wind(p, n):
        import numpy as np
        return p + n * (0.022 * np.sin(p[:, 2] * 46 + 5 * np.sin(np.arctan2(p[:, 1], p[:, 0]) * 2 + seed)))[:, None]

    lay_flesh(k, fused(parts, voxel=0.05, smooth=1, faces=420, press=wind), "silk", 0.5)
    k.lathe(0, 0, [(0.05, tall * 1.02), (0.02, tall * 1.3)], 5, "silk", tone=0.7)


def egg_sac(k, r=0.35, seed=0):
    boulder(k, 0, 0, r * 0.7, r, r * 0.95, r * 0.85, "silk", seed, 0.12, 4)
    for i in range(5):
        a = TAU * (i + hash01(seed, i)) / 5
        k.beam((math.cos(a) * r * 0.7, math.sin(a) * r * 0.7, r * 0.8), (math.cos(a) * r * 1.9, math.sin(a) * r * 1.9, 0.0), 0.018, 0.018, "silk", tone=0.8)


# --- the crypt and the workshop ----------------------------------------------------------------------------------------
def rubble(k, count, spread, size=0.3, mat="tomb_stone", seed=0):
    for i in range(count):
        a, r = TAU * hash01(seed, i), spread * math.sqrt(hash01(seed, i, 1))
        s = size * (0.35 + 0.9 * hash01(seed, i, 2) ** 2)
        with k.at(math.cos(a) * r, math.sin(a) * r, 0, 360 * hash01(seed, i, 3)):
            if hash01(seed, i, 4) > 0.45:
                boulder(k, 0, 0, s * 0.35, s, s * 0.8, s * 0.6, mat, seed + i, 0.25, 2)
            else:
                k.box(0, 0, -0.03, s * 1.5, s * 0.9, s * 0.8, mat, cell=9)


def bone_heap(k, count, spread, seed=0):
    for i in range(count):
        a, r = TAU * hash01(seed, i), spread * math.sqrt(hash01(seed, i, 1))
        x, y, z = math.cos(a) * r, math.sin(a) * r, 0.03 + 0.10 * (1 - r / spread)
        if i % 5 == 0:
            pebble(k, (x, y, z + 0.05), ((0.075, 0, 0), (0, 0.095, 0), (0, 0, 0.08)), "bone", 0.7, 8, 5)
            b = TAU * hash01(seed, i, 5)
            for s in (-1, 1):
                pebble(k, (x + math.cos(b + s * 0.4) * 0.070, y + math.sin(b + s * 0.4) * 0.085, z + 0.055), ((0.019, 0, 0), (0, 0.019, 0), (0, 0, 0.018)), "tomb_dark", 0.1, 6, 3)
        else:
            b, long = TAU * hash01(seed, i, 6), 0.14 + 0.16 * hash01(seed, i, 7)
            d = Vector((math.cos(b), math.sin(b), 0.15 * (hash01(seed, i, 8) - 0.5))) * long
            k.beam(Vector((x, y, z)) - d, Vector((x, y, z)) + d, 0.028, 0.028, "bone", tone=0.4 + 0.4 * hash01(seed, i, 9))


def urn(k, tall=0.7, seed=0):
    k.lathe(0, 0, [(0.10, 0), (0.12, 0.04), (0.07, 0.10), (0.20, tall * 0.45), (0.22, tall * 0.62), (0.10, tall * 0.84), (0.14, tall * 0.92), (0.12, tall * 0.94), (0.0, tall)], 10, "tomb_trim", tone=0.4 + 0.3 * hash01(seed))


def plaque(k, wide=0.8, seed=0):
    """A name and a date. All the dates are the same."""
    k.box(0, -0.03, 0, wide, 0.06, 0.26, "tomb_trim", skip="n", cell=9, tone=0.7)
    x = -wide * 0.40
    for i in range(8):
        w = wide * (0.05 + 0.05 * hash01(seed, i))
        if hash01(seed, i, 2) > 0.2:
            k.box(x + w / 2, -0.064, 0.155, w, 0.012, 0.055, "tomb_dark", skip="n", cell=9)
        x += w + wide * 0.025
    for i, w in enumerate((0.10, 0.04, 0.10, 0.04, 0.16)):  # the date
        k.box(-wide * 0.24 + sum((0.10, 0.04, 0.10, 0.04, 0.16)[:i]) * wide + i * wide * 0.025, -0.064, 0.055, w * wide, 0.012, 0.05, "tomb_dark", skip="n", cell=9)


def scaffold(k, wide=2.6, tall=2.4):
    for x in (-wide / 2, wide / 2):
        for y in (-0.55, 0.55):
            k.beam((x, y, 0), (x, y, tall + 0.6), 0.09, 0.09, "timber")
        k.beam((x, -0.7, tall), (x, 0.7, tall), 0.08, 0.10, "timber")
    k.beam((-wide / 2, -0.55, 0.2), (wide / 2, -0.55, tall - 0.1), 0.06, 0.08, "timber")
    for i in range(3):
        k.box(0, -0.42 + 0.42 * i, tall + 0.05, wide + 0.4, 0.36, 0.05, "planks", cell=9, tone=0.3 + 0.2 * i)


def tools(k):
    """Chisels and a square, set out in order by somebody careful."""
    for i in range(5):
        k.beam((-0.25 + i * 0.09, -0.12, 0.012), (-0.25 + i * 0.09, 0.10 + 0.02 * i, 0.012), 0.018, 0.018, "iron" if i % 2 else "timber")
    k.beam((0.26, -0.12, 0.012), (0.26, 0.14, 0.012), 0.022, 0.014, "timber")
    k.beam((0.26, 0.14, 0.012), (0.42, 0.14, 0.012), 0.022, 0.014, "timber")


# --- the king's rooms ----------------------------------------------------------------------------------------------------
def gift(k, w, d, h, seed=0):
    """Wrapped, ribboned, never opened."""
    mat = ("robe_red", "robe_ochre", "robe_blue", "linen")[int(hash01(seed, 1) * 3.99)]
    k.box(0, 0, 0, w, d, h, mat, skip="b", cell=9, tone=0.4 + 0.3 * hash01(seed))
    band = 0.05 + 0.04 * hash01(seed, 2)
    ribbon = "gold" if hash01(seed, 3) > 0.4 else "linen"
    k.box(0, 0, 0, band, d + 0.014, h + 0.007, ribbon, skip="b", cell=9, tone=0.6)
    k.box(0, 0, 0, w + 0.014, band, h + 0.007, ribbon, skip="b", cell=9, tone=0.6)
    for s in (-1, 1):  # the bow
        q = [(0, 0, h + 0.01), (s * 0.11, -0.05, h + 0.09), (s * 0.13, 0.05, h + 0.06)]
        k.face(q if s > 0 else q[::-1], ribbon, tone=0.8)
        k.face(q[::-1] if s > 0 else q, ribbon, tone=0.4)


def toy_horse(k):
    k.box(0, 0, 0.16, 0.10, 0.30, 0.12, "timber", cell=9)
    for x in (-0.035, 0.035):
        for y in (-0.11, 0.11):
            k.box(x, y, 0.03, 0.025, 0.03, 0.14, "timber", cell=9)
    k.beam((0, 0.13, 0.26), (0, 0.21, 0.40), 0.06, 0.08, "timber")
    k.beam((0, 0.19, 0.40), (0, 0.30, 0.36), 0.055, 0.06, "timber")
    k.box(0, 0, 0, 0.14, 0.36, 0.03, "robe_red", cell=9)


def chess(k, wide=0.5):
    """A game left on somebody's move."""
    k.box(0, 0, 0, wide, wide, 0.03, "old_oak", cell=9)
    c = wide / 8.6
    for i in range(8):
        for j in range(8):
            x, y = (i - 3.5) * c, (j - 3.5) * c
            k.face([(x - c / 2, y - c / 2, 0.032), (x + c / 2, y - c / 2, 0.032), (x + c / 2, y + c / 2, 0.032), (x - c / 2, y + c / 2, 0.032)], "bone" if (i + j) % 2 else "charcoal", tone=0.6)
    for n, (i, j, dark, tall) in enumerate(((0, 0, 0, 1.2), (2, 0, 0, 1.0), (4, 0, 0, 1.7), (7, 0, 0, 1.2), (1, 1, 0, 0.7), (3, 3, 0, 0.7), (5, 1, 0, 0.7), (6, 2, 0, 1.0), (4, 4, 1, 0.7), (3, 7, 1, 1.5), (4, 7, 1, 1.7), (0, 7, 1, 1.2), (2, 6, 1, 0.7), (6, 6, 1, 0.7), (7, 5, 1, 1.0))):
        x, y, m = (i - 3.5) * c, (j - 3.5) * c, "charcoal" if dark else "bone"
        k.lathe(x, y, [(c * 0.30, 0.032), (c * 0.14, 0.032 + 0.02 * tall), (c * 0.11, 0.032 + 0.045 * tall), (c * 0.20, 0.032 + 0.055 * tall), (0.0, 0.032 + 0.075 * tall)], 6, m, tone=0.8)


def bed(k):
    k.box(0, 0, 0, 1.1, 2.1, 0.30, "old_oak", cell=9)
    k.box(0, 0, 0.30, 1.0, 2.0, 0.16, "linen", cell=1, tone=0.4)
    k.box(0, 0.75, 0.44, 0.7, 0.36, 0.12, "linen", cell=9, tone=0.8)
    k.box(0.05, -0.35, 0.42, 1.04, 1.25, 0.10, "robe_red", cell=0.7, tone=0.5)
    k.box(0, 1.08, 0, 1.2, 0.09, 1.25, "old_oak", cell=9, tone=0.7)


def bookcase(k, wide=1.6, tall=2.6, seed=0):
    k.box(0, 0.16, 0, wide, 0.05, tall, "old_oak", cell=9, tone=0.2)
    for x in (-wide / 2, wide / 2):
        k.box(x, 0, 0, 0.07, 0.38, tall, "old_oak", cell=9)
    rows = 6
    for j in range(rows + 1):
        z = 0.05 + (tall - 0.12) * j / rows
        k.box(0, 0, z, wide, 0.38, 0.045, "old_oak", cell=9, tone=0.7)
        if j == rows:
            break
        x = -wide / 2 + 0.08
        while x < wide / 2 - 0.12:
            w, h = 0.035 + 0.045 * hash01(seed, j, x), (tall / rows) * (0.52 + 0.28 * hash01(seed, x, 2))
            if hash01(seed, j, x, 3) > 0.13:
                k.box(x + w / 2, -0.02, z + 0.045, w * 0.92, 0.24, h, ("robe_red", "leather", "robe_ochre", "robe_blue", "linen")[int(hash01(seed, x, j, 4) * 4.99)], skip="b", cell=9)
            x += w


def banner(k, wide=1.5, long=4.2, seed=0, mat="robe_blue", badge_kind="crown"):
    """Hung from a rail at the origin, torn along its lower edge."""
    k.beam((-wide / 2 - 0.12, -0.05, 0.02), (wide / 2 + 0.12, -0.05, 0.02), 0.06, 0.06, "bronze")
    n, m = 4, 6
    grid = []
    for j in range(m + 1):
        f = j / m
        grid.append([((i / n - 0.5) * wide, -0.06 - 0.05 * math.sin(i * 1.9 + f * 3 + seed) * f, -long * f + (0.55 * hash01(seed, i) if j == m else 0)) for i in range(n + 1)])
    for j in range(m):
        for i in range(n):
            q = [grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1], grid[j][i]]
            k.face(q, mat, tone=0.4 + 0.25 * ((i + j) % 2))
            k.face(q[::-1], mat, tone=0.2)
    with k.at(0, -0.125, -long * 0.36):
        badge(k, badge_kind, wide * 0.30)


def portrait(k, wide=1.0, tall=1.35, seed=0, faceless=False):
    """The king, as he wished to be seen."""
    k.box(0, -0.035, -tall / 2, wide, 0.03, tall, "charcoal", skip="n", cell=9)
    for x, z, w, h in ((0, tall / 2, wide + 0.2, 0.11), (0, -tall / 2 - 0.11, wide + 0.2, 0.11), (-wide / 2 - 0.05, -tall / 2, 0.10, tall), (wide / 2 + 0.05, -tall / 2, 0.10, tall)):
        k.box(x, -0.05, z, w, 0.09, h, "gold", skip="n", cell=9)
    y = -0.056
    k.face([(-wide * 0.40, y, -tall * 0.48), (wide * 0.40, y, -tall * 0.48), (wide * 0.24, y, -tall * 0.10), (-wide * 0.24, y, -tall * 0.10)], "robe_red", tone=0.6)
    ring = [(math.cos(TAU * i / 10) * wide * 0.17, y - 0.004, tall * 0.10 + math.sin(TAU * i / 10) * wide * 0.23) for i in range(10)]
    k.face(ring, "skin" if not faceless else "tomb_dark", tone=0.6)
    k.face([(-wide * 0.15, y - 0.008, tall * 0.02), (0, y - 0.008, -tall * 0.24), (wide * 0.15, y - 0.008, tall * 0.02)], "white_hair", tone=0.6)
    for x in (-0.11, 0, 0.11):
        k.face([((x - 0.05) * wide, y - 0.008, tall * 0.24), ((x + 0.05) * wide, y - 0.008, tall * 0.24), (x * wide, y - 0.008, tall * 0.36)], "gold", tone=0.8)


def throne(k):
    """High backed, facing -y, with a crown of points."""
    k.box(0, 0, 0, 2.4, 2.0, 0.50, "tomb_trim", cell=1.5, tone=0.6)
    k.box(0, 0.05, 0.50, 1.35, 1.35, 0.35, "tomb_stone", cell=9, tone=0.6)
    k.box(0, -0.05, 0.85, 1.20, 1.10, 0.10, "robe_red", cell=9, tone=0.5)
    for s in (-1, 1):
        k.box(s * 0.82, 0.0, 0.50, 0.30, 1.45, 0.98, "tomb_trim", cell=9, tone=0.7)
        k.lathe(s * 0.82, -0.70, [(0.17, 1.44), (0.23, 1.52), (0.20, 1.66), (0.0, 1.74)], 9, "gold", tone=0.8)
        k.box(s * 0.92, 0.86, 0.5, 0.24, 0.30, 4.2, "tomb_trim", cell=2, tone=0.6)
        k.lathe(s * 0.92, 0.86, [(0.17, 4.7), (0.22, 4.85), (0.05, 5.7), (0.0, 5.8)], 6, "gold", tone=0.8)
    k.box(0, 0.88, 0.5, 1.7, 0.22, 3.9, "tomb_stone", cell=1.6, tone=0.5)
    for i, h in enumerate((0.7, 1.15, 1.5, 1.15, 0.7)):
        x = -0.62 + i * 0.31
        for y in (0.76, 1.0):
            q = [(x - 0.13, y, 4.4), (x + 0.13, y, 4.4), (x, y, 4.4 + h)]
            k.face(q if y < 0.9 else q[::-1], "gold", tone=0.75)
    for y, turn in ((0.76, 0), (1.0, 180)):
        with k.at(0, y, 3.4, turn):
            badge(k, "crown", 0.5)


def bell(k, r=3.2, tall=5.6):
    """Hangs from the origin, mouth down."""
    out = [(0.0, 0.0), (r * 0.26, -0.02 * tall), (r * 0.42, -0.10 * tall), (r * 0.50, -0.26 * tall), (r * 0.58, -0.52 * tall), (r * 0.74, -0.78 * tall), (r * 0.96, -0.95 * tall), (r, -tall)]
    k.lathe(0, 0, out[::-1], 28, "bell_bronze", tone=0.55)
    k.lathe(0, 0, [(r * 0.62 * f, -tall * 0.12 * (1 - f) - 0.0) for f in (0.0,)] + [(r * 0.44, -0.24 * tall), (r * 0.66, -0.78 * tall), (r * 0.90, -0.97 * tall), (r, -tall)], 28, "tomb_dark", tone=0.3)
    for z, w in ((-0.20, 0.52), (-0.70, 0.70), (-0.88, 0.88)):
        k.lathe(0, 0, [(r * w, tall * z - 0.10), (r * (w + 0.035), tall * z - 0.06), (r * (w + 0.035), tall * z + 0.06), (r * (w - 0.01), tall * z + 0.10)], 28, "bell_bronze", tone=0.9)
    for i in range(14):  # guests walking round it, forever
        a = TAU * i / 14
        with k.at(math.cos(a) * r * 0.62, math.sin(a) * r * 0.62, -0.62 * tall, math.degrees(a) + 90, Matrix.Rotation(math.radians(-10), 4, "X")):
            k.lathe(0, 0, [(0.20, 0), (0.12, 0.5), (0.17, 0.72), (0.05, 0.84)], 6, "bell_bronze", tone=0.85)
            pebble(k, (0, 0, 0.96), ((0.10, 0, 0), (0, 0.10, 0), (0, 0, 0.12)), "bell_bronze", 0.95, 6, 4)
    k.lathe(0, 0, [(0.0, -tall * 1.12), (0.42, -tall * 1.06), (0.45, -tall * 0.98), (0.12, -tall * 0.92), (0.10, -tall * 0.2)], 10, "iron", tone=0.5)
    for i in range(3):
        k.beam((-0.9 + 0.9 * i, -0.4, -0.1), (-0.9 + 0.9 * i, 0.4, 0.5), 0.2, 0.2, "iron")


def chest_box(k):
    k.box(0, 0, 0, 1.1, 0.62, 0.42, "crate", skip="t", cell=9)
    k.face([(-0.5, -0.26, 0.40), (0.5, -0.26, 0.40), (0.5, 0.26, 0.40), (-0.5, 0.26, 0.40)], "tomb_dark", tone=0.1)
    for x in (-0.55, 0.55):
        k.box(x, 0, 0, 0.07, 0.67, 0.44, "iron", cell=9)
    k.box(0, -0.32, 0.26, 0.18, 0.05, 0.17, "bronze", cell=9)
    k.box(0, 0, 0.40, 1.14, 0.66, 0.03, "iron", skip="tb", cell=9)


def chest_lid(k):
    """Hinged on the origin, reaching toward -y."""
    n = 5
    arc = [(-0.32 + 0.32 * math.cos(math.pi * i / n), 0.24 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (y0, z0), (y1, z1) in zip(arc[:-1], arc[1:]):
        k.face([(0.56, y0, z0), (-0.56, y0, z0), (-0.56, y1, z1), (0.56, y1, z1)], "crate", tone=0.6)
        for x in (-0.55, -0.02, 0.55):
            k.face([(x + 0.05, y0 * 1.04 + 0.013, z0 * 1.06), (x - 0.05, y0 * 1.04 + 0.013, z0 * 1.06), (x - 0.05, y1 * 1.04 + 0.013, z1 * 1.06), (x + 0.05, y1 * 1.04 + 0.013, z1 * 1.06)], "iron", tone=0.6)
    for s in (-1, 1):
        q = [(s * 0.56, y, z) for y, z in arc]
        k.face(q if s > 0 else q[::-1], "crate", tone=0.4)
    k.face([(-0.56, -0.64, 0), (-0.56, 0, 0), (0.56, 0, 0), (0.56, -0.64, 0)], "tomb_dark", tone=0.2)
