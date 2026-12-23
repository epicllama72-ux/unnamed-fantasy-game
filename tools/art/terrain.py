"""Sculpt the valley: heightmap, ground masks and a layout file the game reads.

World axes match Godot: +x is east, -z is north, one heightmap texel per metre. While
sculpting it is easier to think in `n`, metres north of the start: z = START_Z - n.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import write_exr_height, write_png  # noqa: E402
from noise import POOL, box_blur, fbm, perlin, ridged, smoothstep  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "terrain")

SIZE = 2048
HALF = (SIZE - 1) / 2.0
START_Z = 560.0

CRAG = np.array([-25.0, 520.0])  # (x, n)
CRAG_TOP = 150.0
CRAG_BASE = 10.0
PLATEAU_R = 63.0
CRAG_R = 188.0
WATER_LEVEL = -1.3

PATH_HALF = 2.1

# The great mountain west of the valley, and the king's gate in its side.
SUMMIT = (-452.0, 604.0)
SUMMIT_HEIGHT = 520.0
GATE = (-318.0, 410.0)  # the threshold, as (x, n)
GATE_TURN = 30.0  # how far it faces round from south toward east, in degrees
GATE_LEVEL = 76.0
# The king's stair, as metres in front of the threshold and the share of the climb done by
# then: three long flights with two landings between them.
STAIR = [(-182.0, 0.0), (-140.0, 1 / 3), (-130.0, 1 / 3), (-88.0, 2 / 3), (-78.0, 2 / 3), (-36.0, 1.0)]
STAIR_TOP, STAIR_FOOT = STAIR[-1][0], STAIR[0][0]
GATE_FOOT = 17.0
FORECOURT = 34.0  # half as wide as the terrace before the gate
# Openings cut right through the rock, beside and into the gate: left, near, right, far.
HOLES = [(-8.4, 0.4, 8.4, 9.6), (27.6, 0.4, 32.4, 7.0)]

# The road, as (x, n). It starts in the woods behind the player and ends at the crag's foot.
ROAD = [(-30, -150), (-16, -105), (-9, -60), (-4, -28), (0, 0), (4, 26), (11, 52), (17, 78),
        (15, 101), (6, 124), (0, 148), (-2, 172), (-1, 200), (6, 222), (20, 239), (33, 252),
        (30, 267), (12, 279), (-11, 288), (-30, 299), (-39, 312), (-35, 325), (-27, 335)]
LANES = [
    [(33, 252), (54, 254), (76, 262), (94, 276)],
    [(-2, 172), (-22, 178), (-46, 176), (-70, 184)],
    [(6, 222), (-18, 230), (-44, 237), (-64, 248)],
    [(20, 239), (44, 234), (68, 232)],
    [(-39, 312), (-52, 309)],
    # The pilgrims' way, through the woods to the foot of the king's stair.
    [(6, 222), (-18, 230), (-44, 237), (-66, 237), (-88, 240), (-112, 246), (-138, 253), (-164, 255), (-190, 251), (-214, 246)],
]
STREAM = [(-172, 232), (-140, 214), (-92, 202), (-48, 199), (0, 200), (46, 205),
          (88, 212), (120, 211), (140, 212)]

# name, x, n, yaw in degrees (0 faces south, toward the start), pad radius
SITES = [
    ("cottage_a", 24.0, 112.0, 20.0, 8.0),
    ("farmhouse", -34.0, 142.0, -35.0, 13.0),
    ("cottage_b", 18.0, 152.0, 75.0, 8.0),
    ("cottage_c", -20.0, 164.0, -100.0, 8.0),
    ("barn", -72.0, 168.0, 25.0, 11.0),
    ("house_a", 26.0, 184.0, 60.0, 9.0),
    ("cottage_b", -96.0, 176.0, -60.0, 8.0),
    ("house_b", 78.0, 240.0, 30.0, 9.0),
    ("cottage_a", -28.0, 221.0, -30.0, 8.0),
    ("house_a", -74.0, 256.0, -20.0, 10.0),
    ("cottage_c", 60.0, 268.0, 20.0, 8.0),
    ("house_b", 102.0, 284.0, 25.0, 10.0),
    ("barn", 104.0, 244.0, 70.0, 11.0),
    ("abbey", -62.0, 318.0, 0.0, 19.0),
    ("cottage_a", -90.0, 300.0, -15.0, 8.0),
]


def catmull(points, step=0.5):
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                          + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-2][None]])
    return resample(out, step)


def resample(pts, step):
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, pts[:, k]) for k in range(pts.shape[1])], 1)


def smooth_line(v, radius):
    k = np.hanning(2 * radius + 3)[1:-1]
    k /= k.sum()
    return np.convolve(np.pad(v, radius, mode="edge"), k, mode="valid")


def limit_grade(h, rise):
    """Closest profile that never climbs or drops more than `rise` per sample."""
    up, down = h.copy(), h.copy()
    for i in range(1, len(h)):
        up[i] = min(up[i], up[i - 1] + rise)
        down[i] = max(down[i], down[i - 1] - rise)
    for i in range(len(h) - 2, -1, -1):
        up[i] = min(up[i], up[i + 1] + rise)
        down[i] = max(down[i], down[i + 1] - rise)
    return (up + down) / 2


def bilinear(grid, x, n):
    fx = np.clip(np.asarray(x) + HALF, 0, SIZE - 1.001)
    fy = np.clip(START_Z - np.asarray(n) + HALF, 0, SIZE - 1.001)
    i, j = fx.astype(int), fy.astype(int)
    u, v = fx - i, fy - j
    return ((grid[j, i] * (1 - u) + grid[j, i + 1] * u) * (1 - v)
            + (grid[j + 1, i] * (1 - u) + grid[j + 1, i + 1] * u) * v)


def stamp_line(line, reach, dist, value=None, values=None):
    """Rasterise distance to a polyline into `dist`, optionally carrying a value along it."""
    for k in range(len(line) - 1):
        ax, an = line[k]
        bx, bn = line[k + 1]
        cx, cz = (ax + bx) / 2 + HALF, START_Z - (an + bn) / 2 + HALF
        i0, i1 = max(0, int(cx - reach)), min(SIZE, int(cx + reach) + 2)
        j0, j1 = max(0, int(cz - reach)), min(SIZE, int(cz + reach) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        px = np.arange(i0, i1) - HALF
        pn = START_Z - (np.arange(j0, j1) - HALF)
        PX, PN = np.meshgrid(px, pn)
        dx, dn = bx - ax, bn - an
        ll = dx * dx + dn * dn + 1e-9
        t = np.clip(((PX - ax) * dx + (PN - an) * dn) / ll, 0, 1)
        ex, en = PX - (ax + dx * t), PN - (an + dn * t)
        d = np.hypot(ex, en)
        win = (slice(j0, j1), slice(i0, i1))
        m = d < dist[win]
        dist[win][m] = d[m]
        if value is not None:
            value[win][m] = (values[k] * (1 - t) + values[k + 1] * t)[m]


def polyline_distance(line, X, N):
    d = np.full(X.shape, 1e9)
    for (ax, an), (bx, bn) in zip(line[:-1], line[1:]):
        dx, dn = bx - ax, bn - an
        t = np.clip(((X - ax) * dx + (N - an) * dn) / (dx * dx + dn * dn), 0, 1)
        d = np.minimum(d, np.hypot(X - ax - dx * t, N - an - dn * t))
    return d


def crag_profile(t):
    """1 on the plateau, 0 at the foot: near-vertical under the walls, flared below."""
    t = np.clip(t, 0, 1)
    return (1 - t) ** 1.55


# The way shadows fall, east and north. Matches the Sun in scenes/main.tscn.
SHADOW = (0.643, 0.766)


def crag_outline(ca, sa):
    """How far the crag reaches at a bearing (ca = south, sa = east), 1 being its plain radius.
    It leans: a long shoulder runs down to the east, the west side drops away steeply."""
    return (1 + 0.075 * fbm(ca * 1.3 + 4, sa * 1.3 + 4, 61, 3)
            + 0.20 * np.clip(sa, 0, 1) ** 2 - 0.05 * np.clip(-sa, 0, 1) ** 2)


# Rock spires on the flanks: bearing in degrees (0 south, 90 east), how far down the slope
# (0 rim .. 1 foot), height and radius in metres. Kept clear of the road's ledge.
SPIRES = [
    (64, 0.16, 20, 17), (82, 0.24, 27, 19), (99, 0.15, 19, 16), (72, 0.38, 25, 18), (92, 0.42, 22, 18),
    (56, 0.56, 19, 17), (110, 0.32, 24, 19), (24, 0.34, 15, 14), (38, 0.50, 19, 16), (12, 0.60, 15, 15),
    (-16, 0.40, 17, 16), (-34, 0.55, 21, 18), (-52, 0.36, 23, 18), (-72, 0.46, 27, 20), (-92, 0.40, 22, 18),
    (-108, 0.52, 25, 20), (-62, 0.68, 17, 17), (-128, 0.50, 20, 18),
]


def gate_space(X, N):
    """Metres to the right of the king's gate, and metres past it into the mountain."""
    c, s = math.cos(math.radians(GATE_TURN)), math.sin(math.radians(GATE_TURN))
    dx, dn = X - GATE[0], N - GATE[1]
    return dx * c + dn * s, dn * c - dx * s


# Its faces: which way each one looks (0 east, 90 north) and how far out it reaches the valley floor.
FACES = [(-60, 318), (8, 232), (76, 330), (150, 372), (-132, 335)]


def great_mountain(X, N):
    """A horn with broad flat faces that meet in sharp ridges, broken by gullies and bands of cliff."""
    dx = X - SUMMIT[0] + 34 * fbm(X / 170, N / 170, 201, 3) + 9 * fbm(X / 44, N / 44, 203, 2)
    dn = N - SUMMIT[1] + 34 * fbm(X / 170, N / 170, 207, 3) + 9 * fbm(X / 44, N / 44, 209, 2)
    r = np.hypot(dx, dn)
    flat = np.maximum.reduce([(dx * math.cos(math.radians(a)) + dn * math.sin(math.radians(a))) / reach for a, reach in FACES])
    t = np.clip(1 - (0.72 * flat + 0.28 * r / 310), 0, 1)
    body = SUMMIT_HEIGHT * t ** 1.72
    middle = np.clip(3.2 * t * (1 - t), 0, 1)
    # Gullies: ridged noise stretched down the slope, bent so no two run alike.
    ang = np.arctan2(dn, dx) + 0.30 * fbm(X / 120, N / 120, 213, 3) + 0.5 * (r / 400)
    gully = ridged(np.cos(ang) * 2.6 + r / 420, np.sin(ang) * 2.6 - r / 380, 211, 4, 0.52)
    body = body + (gully - 0.44) * 104 * middle
    body = body + (ridged(X / 130, N / 130, 217, 5, 0.42) - 0.45) * 62 * np.clip(t * 3, 0, 1) * (1 - 0.55 * t)
    # A few tilted bands of cliff low down, where the ice stopped.
    band = 34.0
    tilted = body + 0.16 * dx + 16 * fbm(X / 90, N / 90, 219, 2)
    frac = tilted / band - np.floor(tilted / band)
    return np.maximum(body + 0.5 * band * smoothstep(0.02, 0.2, t) * smoothstep(0.75, 0.4, t) * (smoothstep(0.30, 0.66, frac) - frac), 0)


def carve_gate(height, X, N):
    """Cut the terrace, the stair and the cliff that the gate stands against."""
    u, v = gate_space(X, N)
    side = np.abs(u)
    rough = fbm(X / 17, N / 17, 223, 2)
    crags = ridged(X / 36, N / 36, 227, 2)
    # A blunt prow of cliff behind the gate, sheer in the middle and broken toward its edges.
    outer = smoothstep(15, 44, side)
    start = 1.4 + outer * (3.0 + 7.0 * crags + 3.0 * rough)
    crown = 72 * smoothstep(82, 24, side + outer * (26 * (crags - 0.5) + 16 * rough)) + outer * (crags - 0.5) * 26
    cliff = GATE_LEVEL + crown * smoothstep(0, 8.0 + 9 * outer, v - start) + 0.9 * np.clip(v - 9.0, 0, 44) * smoothstep(80, 30, side)
    hold = smoothstep(98, 60, side + 16 * rough) * smoothstep(150, 70, v)
    height = np.where(v > 0, np.maximum(height, cliff) * hold + height * (1 - hold), height)
    # Terrace in front of it, open toward the valley, with the rock closing in on both sides.
    spread = FORECOURT + 0.55 * np.maximum(-v - 4, 0)
    wall = GATE_LEVEL + np.where(u < 0, 0.72, 1.2) * np.maximum(side - spread + 5.0 * crags - 1.0, 0)
    climb = np.interp(v, [a for a, _ in STAIR], [b for _, b in STAIR])
    height = np.where((v <= 0) & (v > STAIR_TOP), np.minimum(height, wall), height)
    foot = GATE_FOOT
    stair = foot + (GATE_LEVEL - foot) * climb
    # Lay the slopes beside the stair back, so daylight and the view from the valley reach it.
    bank = stair + 1.0 + np.where(u < 0, 0.30, 0.42) * np.maximum(side - 18, 0) + 5.0 * crags * smoothstep(18, 40, side)
    clear = smoothstep(150, 80, side) * smoothstep(STAIR_FOOT - 60, STAIR_FOOT - 12, v)
    # Further out it fades away well before the cliff, or it would leave a wall of its own.
    clear = clear * smoothstep(0, -8 - 70 * smoothstep(44, 84, side), v + 10 * rough)
    height = np.minimum(height, bank) * clear + height * (1 - clear)
    level = smoothstep(FORECOURT + 9, FORECOURT + 0.5, side) * smoothstep(STAIR_TOP - 13, STAIR_TOP - 0.5, v) * (v < 1.4)
    height = height * (1 - level) + GATE_LEVEL * level
    steps = smoothstep(34, 14.5, side + 5 * rough * smoothstep(15, 20, side)) * smoothstep(STAIR_FOOT - 1, STAIR_FOOT, v) * (v < STAIR_TOP)
    height = height * (1 - steps) + stair * steps
    plaza = smoothstep(34, 14, np.hypot(u, v - (STAIR_FOOT - 11)))
    height = height * (1 - plaza) + foot * plaza
    # Keep the ground a hand's breadth under the paving that the gate's model lays over it.
    paved = ((side < FORECOURT - 0.5) & (v > STAIR_TOP) & (v < 1.4)) | ((side < 13.6) & (v <= STAIR_TOP) & (v > STAIR_FOOT))
    return np.where(paved, height - 0.45, height), u, v, foot


def gate_point(right, inward):
    c, s = math.cos(math.radians(GATE_TURN)), math.sin(math.radians(GATE_TURN))
    return GATE[0] + right * c - inward * s, GATE[1] + right * s + inward * c


def main():
    os.makedirs(OUT, exist_ok=True)
    axis = (np.arange(SIZE) - HALF).astype(np.float32)
    X, Z = np.meshgrid(axis, axis)
    N = START_Z - Z

    # --- valley floor and the hills that rise away from it -------------------------------
    # Steepest right below the start and easing off, so the whole road is in view from there.
    knots_n = [-1500, -200, -60, -8, 20, 40, 60, 80, 100, 120, 140, 160, 190, 222, 252, 284, 316, 352, 400, 900, 2000]
    knots_h = [70, 50, 36, 30.4, 24.6, 20.0, 15.9, 12.3, 9.4, 7.0, 5.2, 4.0, 2.4, 3.6, 9.5, 17.5, 24.0, 15.0, 9.0, 9.0, 9.0]
    column = np.interp(START_Z - axis, knots_n, knots_h)
    column = smooth_line(column, 9)
    floor = np.repeat(column[:, None], SIZE, axis=1)

    spine = [(-14, -160), (0, 0), (4, 120), (4, 230), (-14, 340)]
    d_valley = polyline_distance(spine, X, N)
    half_width = np.interp(N, [-200, -40, 60, 140, 240, 310, 380], [14, 16, 46, 104, 140, 120, 90])
    r_crag = np.hypot(X - CRAG[0], N - CRAG[1])
    away = np.minimum(np.maximum(d_valley - half_width, 0), np.maximum(r_crag - 214.0, 0))
    away = box_blur(away, 12)

    wob = fbm(X / 210, N / 210, 11, 4)
    hills = smoothstep(0, 250, away) * (74 + 46 * wob) + smoothstep(0, 60, away) * 5
    floor = floor + fbm(X / 95, N / 95, 23, 4) * 5.0 * smoothstep(6, 60, d_valley)
    floor = floor + fbm(X / 34, N / 34, 29, 3) * 0.9

    # --- mountain wall -------------------------------------------------------------------
    northness = smoothstep(520, 780, N)
    rise = smoothstep(150 - 105 * northness, 640 - 330 * northness, away)
    warp_x = X + 60 * fbm(X / 300, N / 300, 41, 3)
    warp_n = N + 60 * fbm(X / 300, N / 300, 47, 3)
    ridge = ridged(warp_x / 460, warp_n / 460, 53, 7, 0.44)
    detail = ridged(warp_x / 150, warp_n / 150, 71, 5, 0.46)
    mountains = rise * (60 + 190 * ridge + 34 * detail)
    # Lower ground to the east leaves room for sky beside the castle.
    mountains = mountains * (1 - 0.38 * smoothstep(120, 420, X) * smoothstep(380, 620, N))

    # Hand-placed summits so the skyline frames the castle the way the painting does.
    bend_x, bend_n = 40 * fbm(X / 130, N / 130, 5, 3), 40 * fbm(X / 130, N / 130, 10, 3)

    def summit(cx, cn, height, radius, sharp, seed):
        r = np.hypot((X - cx) + bend_x, (N - cn) + bend_n)
        ang = np.arctan2(N - cn, X - cx)
        ribs = np.abs(np.sin(ang * 3.5 + r / 90 + seed)) * 0.16
        t = np.clip(1 - r / (radius * (1 - ribs)), 0, 1)
        return height * t ** sharp

    peaks = np.maximum.reduce([
        summit(-165, 1035, 352, 500, 1.12, 5),
        summit(-290, 960, 268, 380, 1.12, 27),
        summit(150, 1065, 306, 450, 1.12, 9),
        summit(350, 1010, 200, 420, 1.1, 14),
        summit(-440, 720, 290, 330, 1.05, 19),
        summit(-665, 430, 270, 350, 1.05, 33),
        summit(620, 700, 176, 400, 1.05, 21),
        summit(640, 250, 210, 380, 1.05, 37),
    ])
    peaks = peaks * smoothstep(0, 120, away) * (0.86 + 0.26 * detail)
    mountains = np.maximum(mountains, peaks) + 0.25 * np.minimum(mountains, peaks)
    great = great_mountain(X, N)
    mountains = np.maximum(mountains, great)
    # Close the map: nothing past the rim should ever be visible or reachable.
    rim = np.maximum(np.abs(X), np.abs(Z)) / HALF + 0.10 * wob
    mountains = mountains + smoothstep(0.72, 1.0, rim) * (60 + 90 * ridge)
    height = floor + hills + mountains

    # --- the castle crag -----------------------------------------------------------------
    ang = np.arctan2(X - CRAG[0], -(N - CRAG[1]))  # 0 at south, +pi/2 at east
    ca, sa = np.cos(ang), np.sin(ang)
    bulge = crag_outline(ca, sa)
    t = (r_crag / bulge - PLATEAU_R) / (CRAG_R - PLATEAU_R)
    base = CRAG_BASE + (CRAG_TOP - CRAG_BASE) * crag_profile(t)
    mid = np.clip(4 * np.clip(t, 0, 1) * (1 - np.clip(t, 0, 1)), 0, 1)
    # Buttresses, sheared so the strata run down to the right instead of fanning out evenly.
    sheared = ang - 1.05 * np.clip(t, 0, 1.2)
    ribs = ridged(np.cos(sheared) * 2.7 + r_crag / 130, np.sin(sheared) * 2.7 - r_crag / 150, 67, 5, 0.55)
    crag = base + mid * (ribs - 0.45) * 27
    jag_x, jag_n = 5 * perlin(X / 15, N / 15, 111), 5 * perlin(X / 15, N / 15, 113)
    for bearing, down, tall, wide in SPIRES:
        b = math.radians(bearing)
        reach = (PLATEAU_R + down * (CRAG_R - PLATEAU_R)) * float(crag_outline(np.cos(b), np.sin(b)))
        d = np.hypot(X - CRAG[0] - reach * math.sin(b) + jag_x, N - CRAG[1] + reach * math.cos(b) + jag_n)
        crag = crag + tall * np.clip(1 - d / wide, 0, 1) ** 1.15
    crag = crag + mid * (ridged(X / 26, N / 26, 73, 4) - 0.4) * 9
    step = 8.0
    frac = crag / step - np.floor(crag / step)
    crag = crag + mid * 0.55 * step * (smoothstep(0.25, 0.75, frac) - frac)
    crag_w = smoothstep(CRAG_R + 26, CRAG_R - 14, r_crag / bulge)
    height = height * (1 - crag_w) + np.maximum(crag, height * 0.4) * crag_w
    height = np.where(t < 0, CRAG_TOP, height)

    height, gate_u, gate_v, gate_foot = carve_gate(height, X, N)

    # --- level ground under buildings ------------------------------------------------------
    sites = []
    for name, x, n, yaw, radius in SITES:
        level = float(bilinear(height, x, n))
        d = np.hypot(X - x, N - n)
        w = 1 - smoothstep(radius * 0.8, radius * 1.9, d)
        height = height * (1 - w) + level * w
        sites.append((name, x, n, yaw, radius))

    # --- the stream --------------------------------------------------------------------------
    stream = catmull(STREAM)
    d_stream = np.full(X.shape, 999.0)
    stamp_line(stream, 140, d_stream)
    pond = np.hypot((X - 152) / 1.35, N - 213)
    d_water = np.minimum(d_stream, np.maximum(pond - 19, 0))
    bank = 2.1 + 0.8 * perlin(X / 17, N / 17, 83)
    bed = WATER_LEVEL - 0.75
    # Banks lean back further the deeper the cut, so the stream runs in a dale, not a trench.
    lean = 9.0 + 3.0 * np.clip(box_blur(height, 10) - 2.0, 0, 40)
    w = 1 - smoothstep(bank, bank + lean, d_water)
    height = np.where(d_water < 140, np.minimum(height, height * (1 - w) + bed * w), height)

    # --- the road ----------------------------------------------------------------------------
    road = catmull(ROAD)
    road_h = smooth_line(bilinear(height_without_stream(height, d_water, w), road[:, 0], road[:, 1]), 30)

    # One full turn around the crag. At each bearing the road sits where the rock face is
    # already at the right height, so it reads as a cut ledge instead of a ramp.
    turns = np.linspace(0, 2 * np.pi, 1600)
    bul = crag_outline(np.cos(turns), np.sin(turns))
    foot_h = road_h[-1]
    lift = np.clip((turns - 0.10) / (2 * np.pi - 0.42), 0, 1)
    want = foot_h + (CRAG_TOP - foot_h) * lift
    tt = 1 - np.clip((want - CRAG_BASE) / (CRAG_TOP - CRAG_BASE), 0, 1) ** (1 / 1.55)
    rad = (PLATEAU_R + tt * (CRAG_R - PLATEAU_R)) * bul
    rad = smooth_line(rad, 60)
    rad = np.maximum(rad, PLATEAU_R + 4.0)
    spiral = np.stack([CRAG[0] + rad * np.sin(turns), CRAG[1] - rad * np.cos(turns)], 1)
    spiral = spiral[turns < 2 * np.pi - 0.10]
    gate = np.array([[CRAG[0], CRAG[1] - PLATEAU_R - 3.5], [CRAG[0], CRAG[1] - PLATEAU_R + 14]])
    joined = np.vstack([road[:-24], spiral[26:], gate])
    climb = resample(joined, 0.5)
    for _ in range(2):  # round the joins
        climb = np.stack([smooth_line(climb[:, 0], 9), smooth_line(climb[:, 1], 9)], 1)
        climb = resample(climb, 0.5)
    s = np.arange(len(climb)) * 0.5

    natural = bilinear(height_without_stream(height, d_water, w), climb[:, 0], climb[:, 1])
    r_line = np.hypot(climb[:, 0] - CRAG[0], climb[:, 1] - CRAG[1])
    first = int(np.argmin(np.abs(s - (len(road) - 24) * 0.5)))
    last = int(np.argmax((s > s[first] + 200) & (r_line < PLATEAU_R + 6.5)))
    level = smooth_line(natural, 26)
    level[first:last] = np.interp(s[first:last], [s[first], s[last]], [level[first], CRAG_TOP])
    level[last:] = CRAG_TOP
    level = smooth_line(limit_grade(level, 0.25 * 0.5), 12)

    lanes = []
    for lane in LANES:
        pts = catmull(lane)
        h = smooth_line(bilinear(height_without_stream(height, d_water, w), pts[:, 0], pts[:, 1]), 14)
        if lane is LANES[-1]:  # arrives level with the foot of the stair
            arrive = smoothstep(60, 14, np.arange(len(pts))[::-1] * 0.5)
            h = smooth_line(limit_grade(h * (1 - arrive) + gate_foot * arrive, 0.17 * 0.5), 24)
        near = int(np.argmin(np.hypot(climb[:, 0] - pts[0, 0], climb[:, 1] - pts[0, 1])))
        ease = smoothstep(0, 14, np.arange(len(pts)) * 0.5)
        lanes.append((pts, h * ease + level[near] * (1 - ease)))

    dist = np.full(X.shape, 99.0)
    target = np.zeros(X.shape)
    for pts, h in lanes:
        stamp_line(pts, 20, dist, target, h)
    lane_dist = dist.copy()
    main_dist = np.full(X.shape, 99.0)
    main_target = np.zeros(X.shape)
    stamp_line(climb, 20, main_dist, main_target, level)

    on_crag = smoothstep(CRAG_R + 8, CRAG_R - 24, r_crag)
    for d, tgt, half in ((lane_dist, target, 1.3), (main_dist, main_target, PATH_HALF)):
        shoulder = 11.0 * (1 - on_crag) + 5.0 * on_crag
        cut = 1 - smoothstep(half + 1.0, half + shoulder, d)
        height = height * (1 - cut) + tgt * cut
    plateau = smoothstep(PLATEAU_R + 1.0, PLATEAU_R - 3.0, r_crag)
    height = height * (1 - plateau) + CRAG_TOP * plateau

    # --- masks ------------------------------------------------------------------------------
    gy, gx = np.gradient(height)
    slope = np.hypot(gx, gy)
    path_edge = np.minimum(main_dist - PATH_HALF, lane_dist - 1.0)
    # Paved court between the castle gate and the great door.
    court = np.hypot((X - CRAG[0] - 2) / 1.45, N - (CRAG[1] - 33)) - 15.0
    path_edge = np.minimum(path_edge, court)
    before_stair = np.hypot(gate_u, gate_v - (STAIR_FOOT - 11)) - 12.5
    path_edge = np.minimum(path_edge, before_stair)

    # Keep a clean wedge open in front of the start so the first view is the painting.
    road_x = np.interp(N, climb[: 700, 1], climb[: 700, 0])
    open_half = np.interp(N, [-60, 0, 40, 85, 125, 170, 400], [7.5, 7.5, 15, 27, 58, 95, 190])
    wedge = np.abs(X - road_x * 0.6) - open_half
    clump = fbm(X / 46, N / 46, 91, 3)
    wooded = smoothstep(2, 34, away + 26 * clump)
    approach = smoothstep(-4, 9, wedge + 6 * clump) * smoothstep(196, 120, N) * smoothstep(-460, -300, N)
    density = np.maximum(wooded, approach)
    in_valley = 1 - smoothstep(0, 24, away)
    # Farmland: small copses, hedgerows that wander along the edges of fields, a leafy stream.
    farmed = in_valley * smoothstep(70, 105, N)
    copse = smoothstep(0.12, 0.26, fbm(X / 27, N / 21, 97, 3)) * 0.9
    line = np.abs(fbm(X / 74, N / 44, 121, 2) + 0.02)
    hedge = smoothstep(0.050, 0.022, line) * smoothstep(-0.5, 0.0, clump) * 0.95
    streamside = smoothstep(15, 4, d_water) * smoothstep(-0.35, 0.10, clump) * 0.9
    density = np.maximum(density, np.maximum.reduce([copse, hedge, streamside]) * farmed)
    # Bushes crowd the verges on the way down to the village.
    verge = smoothstep(2.6, 4.2, path_edge) * smoothstep(15, 7, path_edge + 5 * clump) * smoothstep(24, 44, N) * smoothstep(330, 290, N)
    verge = verge * smoothstep(-0.12, 0.22, fbm(X / 13, N / 13, 131, 2)) * 0.95
    density = np.maximum(density, verge)
    # A dark belt of firs closes the farmland off from the crag, thinner where the road goes through.
    belt = smoothstep(318, 340, N + 14 * clump) * smoothstep(440, 392, N) * smoothstep(12, 34, np.abs(X - road_x) + 14 * clump)
    density = np.maximum(density, 0.95 * belt * smoothstep(1.2, 0.8, (r_crag - 20) / (CRAG_R + 60)))
    density = density * smoothstep(1.5, 5.0, path_edge) * (1 - smoothstep(0.72, 1.0, slope))
    density = density * (1 - smoothstep(175, 235, height + 26 * clump))
    density = density * smoothstep(1.0, 3.5, d_water)
    # The king's stair stays open to the valley: no trees on it, few in the line of sight to it.
    vista = np.where(gate_v < 12, np.abs(gate_u) - (FORECOURT + 6 + 0.10 * np.maximum(-gate_v, 0)), 99.0)
    vista = np.where(gate_v < STAIR_TOP, np.abs(gate_u) - (17 + 0.16 * (STAIR_TOP - gate_v)), vista)
    vista = np.where(gate_v < STAIR_FOOT - 130, 99.0, vista)
    density = density * smoothstep(-3, 9, vista + 7 * clump)
    # The foot of the crag grows firs too, and they cling to its ledges and to the rim below
    # the walls on the side away from the road.
    moat = smoothstep(CRAG_R - 40, CRAG_R - 8, r_crag) * smoothstep(CRAG_R + 70, CRAG_R + 20, r_crag)
    moat = moat * smoothstep(-0.35, 0.1, clump) * smoothstep(1.5, 6.0, path_edge) * (1 - smoothstep(0.8, 1.1, slope))
    density = np.maximum(density, 0.9 * moat * smoothstep(345, 395, N))
    density = density * smoothstep(PLATEAU_R + 26, PLATEAU_R + 60, r_crag)
    rim = smoothstep(61, 64, r_crag) * smoothstep(100, 78, r_crag) * smoothstep(-0.1, 0.35, sa)
    ledges = smoothstep(0.04, 0.16, t) * smoothstep(1.05, 0.95, t) * smoothstep(-0.30, 0.15, clump) * 0.75
    cling = np.maximum(rim, ledges) * (1 - smoothstep(1.0, 1.5, slope)) * smoothstep(1.4, 4.0, path_edge)
    density = np.maximum(density, cling)
    # Nothing tall stands where its shadow would fall across the first stretch of path.
    lit = np.where((N > -14) & (N < 32), main_dist, 99.0)
    for stretch in range(3, 40, 3):  # metres of shadow; the sun is in the south-west
        cast = np.roll(lit, (round(stretch * SHADOW[1]), -round(stretch * SHADOW[0])), axis=(0, 1))
        density = density * smoothstep(4.0, 7.5, cast)
    # What grows: 0 firs, about a half mixed broadleaf, 1 nothing taller than a bush.
    leafy = np.maximum(0.62 * farmed * smoothstep(330, 300, N), 0.35 * in_valley * smoothstep(60, 110, N))
    leafy = np.where((verge > 0.05) & (path_edge < 14), 1.0, leafy) * (r_crag > CRAG_R + 10)
    for name, x, n, yaw, radius in sites:
        d = np.hypot(X - x, N - n)
        density = density * smoothstep(radius * 0.95, radius * 1.35, d)
        # Leave each house visible from the start.
        ux, un = -x, -n
        ll = np.hypot(ux, un)
        along = ((X - x) * ux + (N - n) * un) / ll
        across = np.abs((X - x) * un - (N - n) * ux) / ll
        clear = (along > 0) & (along < 34)
        density = np.where(clear, density * smoothstep(radius * 0.55, radius * 0.95, across), density)

    meadow = in_valley * smoothstep(120, 190, N) * smoothstep(372, 330, N)
    meadow = meadow * smoothstep(-0.35, 0.2, fbm(X / 40, N / 22, 101, 3) + 0.12)
    streaks = smoothstep(0.05, 0.4, fbm(X / 30, N / 9, 103, 3)) * 0.55 * (1 - meadow)
    fields = np.clip(np.maximum(meadow, streaks * in_valley), 0, 1) * (1 - density)

    def hollow(radius, gain, weight):
        return weight * np.clip(0.5 + gain * (height - box_blur(height, radius)), 0, 1)

    occlusion = sum(POOL.map(hollow, (3, 11, 40), (0.55, 0.16, 0.045), (0.3, 0.35, 0.35)))

    def half_size(a):
        return a.reshape(SIZE // 2, 2, SIZE // 2, 2).mean((1, 3))

    ground = np.stack([half_size(1 - np.clip(path_edge + 2.0, 0, 16) / 16),
                       half_size(np.clip(leafy, 0, 1)),
                       half_size(density)], 2)
    relief = np.stack([half_size(np.clip(occlusion, 0, 1)), half_size(fields),
                       half_size(1 - np.clip(d_water, 0, 12) / 12)], 2)
    write_png(os.path.join(OUT, "ground.png"), ground)
    write_png(os.path.join(OUT, "relief.png"), relief)
    # Snap to 1/256 m: invisible in play, and it shrinks the file a lot.
    write_exr_height(os.path.join(OUT, "height.exr"), np.round(height * 256) / 256)

    def world(x, n):
        return [round(float(x), 3), round(float(bilinear(height, x, n)), 3), round(float(START_Z - n), 3)]

    tiles = height.reshape(16, 128, 16, 128)
    layout = {
        "size": SIZE,
        "chunk_low": np.floor(tiles.min((1, 3))).astype(int).ravel().tolist(),
        "chunk_high": np.ceil(tiles.max((1, 3))).astype(int).ravel().tolist(),
        "water_level": WATER_LEVEL,
        "road": [world(x, n) for x, n in climb[::4]],
        "start": world(*climb[int(np.argmin(np.hypot(climb[:, 0], climb[:, 1])))]),
        "castle": world(*CRAG),
        "bridge": world(*climb[int(np.argmin(np.hypot(climb[:700, 0] - 0, climb[:700, 1] - 200)))]),
        "sites": [{"model": a, "position": world(x, n), "yaw": yaw} for a, x, n, yaw, _ in sites],
        "gate": {"position": [GATE[0], GATE_LEVEL, START_Z - GATE[1]], "turn": GATE_TURN, "foot": round(gate_foot, 3), "holes": HOLES,
                 "road": [world(x, n) for x, n in lanes[-1][0][::4]]},
    }
    with open(os.path.join(OUT, "layout.json"), "w") as f:
        json.dump(layout, f, indent=1)

    grade = np.abs(np.diff(level)) / 0.5
    worst = int(grade.argmax())
    print(f"road {s[-1]:.0f} m, steepest {grade.max() * 100:.0f}% grade at {s[worst]:.0f} m "
          f"(n={climb[worst, 1]:.0f}), height {height.min():.1f}..{height.max():.1f}")
    lane = lanes[-1][1]
    print(f"road to the gate {len(lane) * 0.5:.0f} m, {lane[0]:.1f}..{lane[-1]:.1f} m high, steepest "
          f"{np.abs(np.diff(lane)).max() * 200:.0f}%, stair climbs {GATE_LEVEL - gate_foot:.1f} m, summit {height[gate_v > 60].max():.0f} m")
    print("grade by 100 m:", " ".join(f"{grade[i:i + 200].max() * 100:.0f}%" for i in range(0, len(grade), 200)))
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], height, density, fields, path_edge, d_water)


def height_without_stream(height, d_water, w):
    """Heights with the stream channel bridged over, so the road does not dip into it."""
    return np.where(d_water < 14, np.maximum(height, 1.4), height)


def preview(path, height, density, fields, path_edge, d_water):
    gy, gx = np.gradient(height)
    nrm = 1 / np.sqrt(gx * gx + gy * gy + 1)
    light = np.clip((0.55 * gx + 0.45 * gy + 0.75) * nrm, 0, 1.2)
    col = np.stack([0.30 + 0.25 * fields, 0.40 + 0.12 * fields, 0.22 + 0 * fields], 2)
    rock = np.clip((np.hypot(gx, gy) - 0.8) * 2, 0, 1)[:, :, None]
    col = col * (1 - rock) + np.array([0.42, 0.38, 0.50]) * rock
    d = density[:, :, None] * 0.8
    col = col * (1 - d) + np.array([0.08, 0.22, 0.16]) * d
    col = col * (0.35 + 0.85 * light[:, :, None])
    col[path_edge < 0] = (0.92, 0.82, 0.6)
    col[(d_water < 2.2) & (height < WATER_LEVEL)] = (0.3, 0.4, 0.75)
    write_png(path, col[::2, ::2])


if __name__ == "__main__":
    main()
