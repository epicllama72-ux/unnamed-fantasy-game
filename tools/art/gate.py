"""The king's gate: a facade like a crown cut into the mountain, two colossal kings raising
their cups over the door, and the long stair up to it lined with mourners.

Origin at the middle of the threshold. +y leads into the mountain, -z is down the stair.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from font import GLYPHS  # noqa: E402
from kit import TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from sculpt import fused, lay_flesh, pebble  # noqa: E402
from stonework import (Opening, arch_orders, boulder, cornice, flat_floor, hash01, lining, moulding,  # noqa: E402
                       slope, stairs, wall)
from terrain import FORECOURT, GATE_FOOT, GATE_LEVEL, STAIR  # noqa: E402

STONE, TRIM, FLOOR, STATUE, ROCK, STEP = "gate_stone", "carved_stone", "tomb_floor", "statue_stone", "cliff_rock", "stair_stone"
CLIMB = GATE_LEVEL - GATE_FOOT
STEPS_HALF = 13.0
CURB = 2.2  # width of the sloping walls beside the stair
# Where mourners stand along each side, as y. One on the right is missing: only its feet are left.
MOURNERS = [y0 + (y1 - y0) * f for (y0, _), (y1, _) in ((STAIR[0], STAIR[1]), (STAIR[2], STAIR[3]), (STAIR[4], STAIR[5])) for f in (0.14, 0.5, 0.86)]


def stair_z(y):
    ys, shares = zip(*STAIR)
    return float(np.interp(y, ys, shares)) * CLIMB - CLIMB


# --- the colossal kings ------------------------------------------------------------------------
def king(k, s, head=True):
    """32 m tall, facing -y, feet at the local origin. `s` is the side (-1 or 1) of the raised arm."""
    o = -s
    parts = [
        ((0, 0, 15.6), 3.2, (0, 0, 19.0), 3.0), ((-1.5, 0, 19), 2.5, (-2.3, 0, 23.2), 2.7), ((1.5, 0, 19), 2.5, (2.3, 0, 23.2), 2.7),
        ((-4.1, 0.1, 25.3), 1.9, (4.1, 0.1, 25.3), 1.9), ((0, 0, 17.0), 3.3, (0, 0, 1.2), 5.0),
        ((o * 1.3, -0.9, 13), 2.5, (o * 1.9, -2.6, 1.0), 2.9), ((s * 1.6, 0, 12), 2.6, (s * 2.4, -1.2, 1.0), 2.9),
        # Cloak: a slab down the back and a heavy fold down each side.
        [(x * w, y, z) for x in (-1, 1) for w, y, z in ((7.2, 0.4, 0), (7.0, 4.2, 0), (5.7, 0.2, 25.6), (5.0, 3.4, 26.6), (3.0, 1.0, 27.4))],
        ((-4.7, -1.0, 24.6), 1.25, (-6.2, -1.7, 0.6), 1.7), ((4.7, -1.0, 24.6), 1.25, (6.2, -1.7, 0.6), 1.7),
        ((-4.2, -1.3, 25.2), 1.2, (4.2, -1.3, 25.2), 1.2),
        # The arm that rests on the sword.
        ((o * 5.2, 0, 25.0), 1.95, (o * 6.3, -1.4, 19.9), 1.75), ((o * 6.3, -1.4, 19.9), 1.7, (o * 4.3, -4.7, 17.1), 1.30),
        ((o * 4.3, -4.8, 17.2), 1.20, (o * 3.9, -5.2, 16.6), 1.05), ((o * 6.4, -1.5, 19.6), 1.5, (o * 6.7, -1.8, 14.6), 0.8),
        # The arm that lifts the cup, its sleeve falling back from the wrist.
        ((s * 5.0, 0, 25.4), 1.95, (s * 8.1, -1.7, 27.0), 1.75), ((s * 8.1, -1.7, 27.0), 2.0, (s * 8.9, -3.2, 32.0), 1.45),
        ((s * 8.9, -3.2, 32.0), 1.10, (s * 9.0, -3.4, 34.2), 1.05), ((s * 8.9, -3.4, 34.6), 1.35, (s * 9.2, -3.4, 35.3), 1.15),
        ((s * 8.2, -1.6, 26.6), 1.7, (s * 7.4, -0.9, 21.4), 0.7),
    ]
    if head:
        parts += [
            ((0, 0.1, 26.0), 1.55, (0, -0.2, 28.6), 1.45), ((0, 0.1, 31.4), 2.0, (0, -0.35, 29.9), 1.8),
            ((-1.15, -1.72, 31.45), 0.42, (1.15, -1.72, 31.45), 0.42), ((-1.0, -1.45, 30.1), 0.62, (-0.7, -1.6, 29.7), 0.5),
            ((1.0, -1.45, 30.1), 0.62, (0.7, -1.6, 29.7), 0.5),
            [(-0.42, -1.7, 29.9), (0.42, -1.7, 29.9), (0, -2.95, 30.0), (-0.24, -1.7, 31.5), (0.24, -1.7, 31.5), (0, -2.15, 31.4)],
            ((-0.25, -2.15, 29.45), 0.42, (-1.5, -1.7, 28.4), 0.30), ((0.25, -2.15, 29.45), 0.42, (1.5, -1.7, 28.4), 0.30),
            ((0, -1.35, 28.9), 1.65, (0, -2.35, 24.6), 1.45), ((0, -2.35, 24.6), 1.40, (0, -2.7, 21.2), 0.40),
            ((-1.75, 0.2, 31.0), 1.05, (-2.6, 0.2, 26.8), 1.25), ((1.75, 0.2, 31.0), 1.05, (2.6, 0.2, 26.8), 1.25),
        ]
    else:  # snapped off at the neck, one side lower than the other
        parts += [[(-1.5, -1.5, 26), (1.5, -1.5, 26), (1.4, 1.5, 26), (-1.4, 1.5, 26), (-1.2, -0.9, 27.6), (1.1, -1.1, 28.6), (0.9, 1.0, 28.9), (-1.2, 1.1, 27.4)]]

    def press(p, n):
        x, y, z = p.T
        around = np.arctan2(y, x)
        low = np.clip((17.5 - z) / 17.5, 0, 1)
        folds = np.sin(around * 13 + 0.7 * np.sin(z * 0.33 + around * 3)) * (0.06 + 0.42 * low) * (z < 17.6)
        cape = np.sin(x * 2.6 + 0.6 * np.sin(z * 0.25)) * 0.30 * ((np.abs(x) > 3.6) & (z > 14) & (z < 25))
        beard = np.sin(x * 7.5 + 1.1 * np.sin(z * 0.8)) * 0.20 * ((np.abs(x) < 2.0) & (y < -1.4) & (z > 20.8) & (z < 28.6))
        hair = np.sin(np.arctan2(y, x) * 26 + z * 0.8) * 0.14 * ((np.abs(x) > 1.5) & (z > 26.4) & (z < 31.4) & (y > -1.0) & (np.abs(x) < 3.9))
        worn = 0.14 * np.sin(x * 0.9 + z * 0.5) * np.sin(y * 1.1 - z * 0.35)
        return p + n * (folds + cape + beard * head + hair * head + worn)[:, None]

    lay_flesh(k, fused(parts, voxel=0.23, smooth=2, faces=17000, press=press), STATUE, 0.55)

    # Crisp things: belt, sword, cup, crown.
    k.lathe(0, 0, [(3.45, 16.7), (3.7, 16.9), (3.7, 18.0), (3.4, 18.2)], 24, TRIM, tone=0.7)
    k.box(0, -3.75, 16.6, 1.7, 0.5, 1.8, TRIM, tone=0.95)
    with k.at(o * 4.1, -5.2, 0):
        for near in (-1, 1):
            for a, b, tone in ((-0.95, 0.0, 0.75), (0.0, 0.95, 0.35)):
                low = [(a, near * (0.34 if a == 0 else 0.0), 0.5), (b, near * (0.34 if b == 0 else 0.0), 0.5)]
                high = [(b * 1.25, near * (0.4 if b == 0 else 0.0), 13.9), (a * 1.25, near * (0.4 if a == 0 else 0.0), 13.9)]
                q = [low[0], low[1], high[0], high[1]]
                k.face(q if near < 0 else q[::-1], STATUE, tone=tone)
        k.box(0, 0, 13.8, 6.2, 0.95, 0.9, TRIM, tone=0.8)
        for q in (-1, 1):
            k.lathe(q * 3.1, 0, [(0.0, 13.5), (0.7, 13.8), (0.7, 14.7), (0.0, 15.0)], 8, TRIM, tone=0.9)
        k.lathe(0, 0, [(0.5, 14.7), (0.5, 16.2)], 8, TRIM, tone=0.3)
        k.lathe(0, 0, [(0.0, 17.6), (0.75, 18.0), (0.75, 18.7), (0.0, 19.1)], 8, TRIM, tone=0.9)
    k.lathe(s * 9.1, -3.4, [(0.0, 34.6), (1.5, 34.8), (1.5, 35.1), (0.62, 35.6), (0.55, 36.5), (0.95, 36.8), (0.6, 37.1), (1.6, 37.7), (2.6, 38.9), (2.95, 40.4),
                            (3.1, 40.5), (3.1, 41.0), (2.6, 41.0), (2.3, 39.8), (0.0, 39.2)], 18, TRIM, tone=0.75)
    if head:
        crown(k, 0, 0.05, 31.9, 2.15)


def crown(k, x, y, z, r):
    k.lathe(x, y, [(r * 0.98, z), (r * 1.10, z + r * 0.08), (r * 1.10, z + r * 0.50), (r * 1.02, z + r * 0.56)], 24, TRIM, tone=0.85)
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        with k.at(x + math.cos(a) * r * 1.04, y + math.sin(a) * r * 1.04, z + r * 0.5, math.degrees(a) + 90):
            w, h = r * 0.34, r * (1.35 if i % 2 else 1.0)
            for near in (-1, 1):
                q = [(-w, near * r * 0.09, 0), (w, near * r * 0.09, 0), (w * 0.25, near * r * 0.05, h), (-w * 0.25, near * r * 0.05, h)]
                k.face(q if near < 0 else q[::-1], TRIM, tone=0.7)
            for e in (-1, 1):
                q = [(e * w, -r * 0.09, 0), (e * w, r * 0.09, 0), (e * w * 0.25, r * 0.05, h), (e * w * 0.25, -r * 0.05, h)]
                k.face(q if e > 0 else q[::-1], TRIM, tone=0.4)
            k.lathe(0, 0, [(0.0, h - 0.05), (r * 0.14, h + r * 0.10), (0.0, h + r * 0.26)], 6, TRIM, tone=0.95)
    k.lathe(x, y, [(r * 1.0, z + r * 0.4), (0.0, z + r * 0.7)], 16, STATUE, tone=0.3)


# --- the people on the stair -------------------------------------------------------------------
def mourner():
    """A veiled figure hiding its face. Shares one model for the whole stair."""
    k = Kit("Mourner", 6)
    parts = [
        ((0, 0, 0.75), 1.10, (0, 0, 2.6), 0.72), ((0, 0, 2.6), 0.74, (0, -0.08, 3.35), 0.70),
        ((-0.62, -0.05, 3.30), 0.44, (0.62, -0.05, 3.30), 0.44), ((0, -0.22, 3.85), 0.46, (0, -0.46, 4.22), 0.47),
        [(0, -0.75, 4.62), (-0.42, -0.35, 4.55), (0.42, -0.35, 4.55), (-0.95, 0.35, 3.0), (0.95, 0.35, 3.0), (-0.8, 0.75, 1.2), (0.8, 0.75, 1.2), (0, 0.1, 4.7)],
        ((-0.85, -0.10, 3.20), 0.36, (-0.92, -0.78, 2.82), 0.32), ((0.85, -0.10, 3.20), 0.36, (0.92, -0.78, 2.82), 0.32),
        ((-0.92, -0.78, 2.82), 0.30, (-0.24, -0.98, 3.80), 0.21), ((0.92, -0.78, 2.82), 0.30, (0.24, -0.98, 3.80), 0.21),
        ((-0.24, -0.98, 3.80), 0.20, (-0.12, -0.92, 4.25), 0.15), ((0.24, -0.98, 3.80), 0.20, (0.12, -0.92, 4.25), 0.15),
        ((-0.9, -0.72, 2.75), 0.30, (-0.82, -0.5, 1.75), 0.12), ((0.9, -0.72, 2.75), 0.30, (0.82, -0.5, 1.75), 0.12),
    ]

    def press(p, n):
        x, y, z = p.T
        around = np.arctan2(y, x)
        folds = np.sin(around * 11 + 0.8 * np.sin(z * 2.0)) * (0.015 + 0.075 * np.clip((3.0 - z) / 3.0, 0, 1))
        veil = np.sin(around * 9 + z * 1.5) * 0.03 * ((y > -0.3) & (z > 2.4))
        return p + n * (folds + veil)[:, None]

    k.box(0, 0, 0, 2.5, 2.5, 0.5, TRIM, tone=0.7)
    k.box(0, 0, 0.5, 2.1, 2.1, 0.3, STATUE, skip="b", tone=0.5)
    with k.at(0, 0, 0.55):
        lay_flesh(k, fused(parts, voxel=0.052, smooth=2, faces=2600, press=press), STATUE, 0.5)
    whole = k.build(reach=2.4, rays=22, floor=0.12)
    export("mourner", [whole])
    fresh_scene()

    k = Kit("MournerBroken", 7)
    k.box(0, 0, 0, 2.5, 2.5, 0.5, TRIM, tone=0.7)
    k.box(0, 0, 0.5, 2.1, 2.1, 0.3, STATUE, skip="b", tone=0.5)
    # Two bare feet, turned away from the door.
    for s in (-1, 1):
        lay_flesh(k, fused([((s * 0.30, 0.25, 0.98), 0.19, (s * 0.36, 0.62, 0.90), 0.13), ((s * 0.30, 0.16, 0.95), 0.18, (s * 0.29, 0.10, 1.35), 0.16),
                            [(s * 0.29 + a, 0.1 + b, 1.30 + 0.18 * a + 0.3 * b) for a in (-0.15, 0.15) for b in (-0.15, 0.15)]],
                           voxel=0.035, smooth=1, faces=260), STATUE, 0.6)
    for i in range(9):
        a, r = TAU * hash01(i, 5), 1.7 + 1.9 * hash01(i, 6)
        size = 0.18 + 0.38 * hash01(i, 7)
        boulder(k, math.cos(a) * r, math.sin(a) * r * 0.8, size * 0.4 - 0.5, size, size * 0.8, size * 0.7, STATUE, i + 3, 0.2, 2)
    export("mourner_broken", [k.build(reach=2.4, rays=22, floor=0.12)])


# --- the facade --------------------------------------------------------------------------------
def inscription(k, text, x, z, tall):
    """Raised letters, each a few blocks, centred on x with their feet at z."""
    dot = tall / 7
    wide = sum(len(GLYPHS[c].split("|")[0]) + 1 for c in text) - 1
    left = x - wide * dot / 2
    for c in text:
        rows = GLYPHS[c].split("|")
        for j, row in enumerate(rows):
            i = 0
            while i < len(row):
                if row[i] == "#":
                    run = i
                    while run < len(row) and row[run] == "#":
                        run += 1
                    k.box(left + (i + run) / 2 * dot, -0.16, z + (6 - j) * dot, (run - i) * dot, 0.32, dot * 1.02, "gilded", skip="n", cell=99, tone=0.75)
                    i = run
                i += 1
        left += (len(rows[0]) + 1) * dot


def small_figure(k, x, y, z, tall, turn=0.0, lean=0.0, tone=0.6):
    """One of the household walking to the door: hood, shoulders, long robe."""
    with k.at(x, y, z, turn, Matrix.Rotation(lean, 4, "X") @ Matrix.Scale(tall / 3.2, 4)):
        k.lathe(0, 0, [(0.62, 0), (0.52, 0.8), (0.40, 1.7), (0.52, 2.2), (0.40, 2.5), (0.16, 2.62)], 7, STATUE, tone=tone)
        pebble(k, (0, -0.10, 2.86), ((0.30, 0, 0), (0, 0.33, 0), (0, 0, 0.36)), STATUE, tone + 0.2, 7, 4)
        k.beam((-0.45, -0.1, 2.1), (-0.12, -0.62, 1.65), 0.2, 0.2, STATUE, tone=tone + 0.1)
        k.beam((0.45, -0.1, 2.1), (0.12, -0.62, 1.65), 0.2, 0.2, STATUE, tone=tone + 0.1)


def pilaster(k, x, wide, deep, top):
    k.box(x, -deep / 2, 0, wide, deep, top, STONE, skip="nb", cell=3.4)
    for z, w, h in ((0, 0.7, 1.6), (1.6, 0.35, 0.8), (top - 2.6, 0.35, 0.7), (top - 1.9, 0.8, 1.9)):
        k.box(x, -(deep + w * 0.5) / 2, z, wide + w, deep + w * 0.5, h, TRIM, skip="n", cell=4, tone=0.8)


def facade():
    k = Kit("Facade", 21)
    wide, top = 33.4, 48.0
    door = Opening(0, 10.4, 9.4, 16.4, -0.05, 9)
    window = Opening(0, 12.4, 35.2, 44.4, 24.0, 9)
    niches = [Opening(s * 28.4, 4.8, z + 6.2, z + 9.2, z, 5) for s in (-1, 1) for z in (4.0, 25.0)]
    crack = Opening(30.0, 2.1, 1.6, 2.6, 0.0, 4)  # where Wren would have come out
    wall(k, -wide, wide, -1.0, top, STONE, [door, window, crack] + niches, 3.3, 0.5)
    arch_orders(k, door, [(0.8, 0.55), (0.9, 0.55), (0.9, 0.6), (1.2, 0.6)], TRIM)
    arch_orders(k, window, [(0.6, 0.35), (0.9, 0.45)], TRIM)
    lining(k, door.outline(), 1.6, STONE, 3.0, 0.4)
    lining(k, window.outline(), 1.6, STONE, 3.0, 0.4)
    for o in niches:
        lining(k, o.outline(), 2.4, STONE, 3.0, 0.35)
        wall(k, o.left, o.right, o.sill, o.apex, "tomb_dark", (), 5, 0.3, 2.4)
        flat_floor(k, o.left, o.right, 0, 2.4, o.sill, STONE)
        moulding(k, o.outline(), [(0, 0), (0, 0.4), (0.6, 0.4), (0.75, 0)], TRIM, 0.75)
        k.box(o.x, -0.5, o.sill - 0.9, 6.4, 1.6, 0.9, TRIM, skip="n", tone=0.8)
        small_figure(k, o.x, 1.0, o.sill, 6.4, 0, 0.05)
    for s in (-1, 1):
        for x, w, d in ((24.0, 2.0, 1.5), (32.4, 2.0, 1.9), (9.9, 1.5, 1.2)):
            pilaster(k, s * x, w, d, top - 1.6)

    # What it says over the door, on a great beam carried clear of the arch by two piers, so that
    # it can be read all the way up the stair.
    front = 2.8
    for z in (19.0, 23.1):
        cornice(k, -23, 23, z, [(0, 0), (0, 0.5), (0.35, 0.75), (0.6, 0.75), (0.75, 0.3), (0.75, 0)], TRIM)
    k.box(0, -front / 2, 18.7, 21.0, front, 4.65, STONE, skip="n", cell=3.0, tone=0.45)
    wall(k, -9.4, 9.4, 19.3, 22.3, "tomb_dark", (), 5, 0.4, -front - 0.04)
    with k.at(0, -front, 0):
        cornice(k, -10.5, 10.5, 18.7, [(0, 0), (0, 0.16), (0.22, 0.28), (0.42, 0.28), (0.55, 0.0)], TRIM, 0.85)
        cornice(k, -10.5, 10.5, 22.3, [(0, 0), (0, 0.22), (0.3, 0.42), (0.52, 0.42), (0.75, 0.75), (1.05, 0.75), (1.05, 0)], TRIM, 0.75)
        inscription(k, "HALDOR THE BELOVED", 0, 20.95, 1.08)
        inscription(k, "AND ALL WHO LOVED HIM", 0, 19.58, 0.94)
    for s in (-1, 1):
        k.box(s * 9.7, -front / 2, 0, 1.36, front, 18.7, STONE, skip="nb", cell=3.4, tone=0.5)
        for z, w, h in ((0, 0.34, 1.7), (1.7, 0.18, 0.6), (9.0, 0.18, 0.9), (16.6, 0.18, 0.5), (17.1, 0.34, 1.6)):
            k.box(s * 9.7, -(front + w) / 2, z, 1.36 + w, front + w, h, TRIM, skip="n", cell=4, tone=0.8)

    # Balcony in front of the king's window.
    k.box(0, -2.4, 23.35, 18.0, 5.6, 0.65, TRIM, skip="b", cell=3, tone=0.6, top=FLOOR)
    k.face([(-9, 0.4, 23.35), (9, 0.4, 23.35), (9, -5.2, 23.35), (-9, -5.2, 23.35)], STONE, tone=0.2)
    for x, y, w, d in ((0, -5.0, 18.0, 0.4), (-8.8, -2.6, 0.4, 5.2), (8.8, -2.6, 0.4, 5.2)):  # its parapet
        k.box(x, y, 24.0, w, d, 0.16, TRIM, skip="b", cell=3, tone=0.6)
        k.box(x, y, 24.85, w + 0.12, d + 0.12, 0.18, TRIM, cell=3, tone=0.85)
        n = round(max(w, d) / 0.62)
        for i in range(n + 1):
            f = i / n - 0.5
            k.lathe(x + (f * (w - 0.3) if w > d else 0), y + (f * (d - 0.3) if d > w else 0), [(0.13, 24.15), (0.17, 24.35), (0.09, 24.6), (0.14, 24.85)], 6, TRIM, tone=0.7)
    for x in (-8.5, 8.5):
        k.box(x, -2.35, 22.75, 0.9, 4.7, 0.62, TRIM, skip="n", cell=9)

    # The top edge is a crown: tall points with balls, highest in the middle.
    cornice(k, -wide, wide, top - 2.0, [(0, 0), (0.4, 0.8), (1.0, 0.8), (1.6, 1.7), (2.2, 1.7), (2.2, 0)], TRIM)
    flat_floor(k, -wide, wide, -1.7, 3.0, top + 0.2, STONE)
    for i in range(9):
        x = (i - 4) * 8.0
        tall = 15.0 - abs(i - 4) * 1.7
        with k.at(x, 0.6, top + 0.2):
            k.lathe(0, 0, [(2.9, 0), (2.9, 1.2), (2.4, 1.8), (1.7, tall * 0.55), (0.55, tall - 1.2)], 4, STONE, TAU / 8, 0.55)
            k.lathe(0, 0, [(0.0, tall - 1.6), (1.15, tall - 0.8), (1.3, tall), (0.9, tall + 0.9), (0.0, tall + 1.3)], 10, "gilded" if i == 4 else TRIM, tone=0.9)
            k.lathe(0, 0, [(2.05, tall * 0.33), (2.4, tall * 0.35), (2.4, tall * 0.40), (1.95, tall * 0.43)], 4, TRIM, TAU / 8, 0.9)
    for i in range(8):  # arches between the points
        x = (i - 3.5) * 8.0
        o = Opening(x, 4.0, top + 2.2, top + 4.4, top + 0.2, 4)
        wall(k, x - 2.8, x + 2.8, top + 0.2, top + 6.0, STONE, [o], 4, 0.5, 0.2)
        k.box(x, 0.9, top + 6.0, 5.8, 1.6, 0.6, TRIM, cell=9)
        with k.at(0, 1.6, 0, 180):
            wall(k, -x - 2.8, -x + 2.8, top + 0.2, top + 6.0, STONE, [Opening(-x, 4.0, top + 2.2, top + 4.4, top + 0.2, 4)], 4, 0.5)

    # Plinths under the kings, with the household filing in from both sides.
    for s in (-1, 1):
        x = s * 17.2
        k.box(x, -5.2, -0.3, 13.4, 9.6, 1.2, TRIM, skip="nb", cell=3, tone=0.7)
        k.box(x, -5.0, 0.9, 12.4, 9.0, 3.5, STONE, skip="nb", cell=3, tone=0.4)
        k.box(x, -5.2, 4.4, 13.4, 9.6, 0.9, TRIM, skip="nb", cell=3, tone=0.8)
        for i in range(8):
            tall = (2.9, 2.7, 1.7, 2.8, 2.6, 1.3, 2.9, 2.5)[i] * 0.98
            small_figure(k, x + s * (-4.9 + i * 1.4), -9.6, 0.95, tall, -s * 62, 0.0, 0.7)
        for i in range(5):  # and round the inner corner
            tall = (2.8, 1.5, 2.7, 2.9, 2.2)[i]
            small_figure(k, x - s * 6.35, -8.2 + i * 1.7, 0.95, tall, -s * 150, 0.0, 0.65)
    main = k.build(reach=11.0, rays=26, floor=0.16)

    k = Kit("Kings", 33)
    with k.at(17.2, -4.6, 5.3):
        king(k, -1, True)
    with k.at(-17.2, -4.6, 5.3):
        king(k, 1, False)
    kings = k.build(reach=7.0, rays=22, ground=False, floor=0.14)
    return main, kings


def leaf(side):
    """One bronze door leaf, hinged on its outer edge at the local origin."""
    k = Kit("DoorRight" if side > 0 else "DoorLeft", 40 + side)
    shape = Opening(0, 10.3, 9.4, 16.3, 0.02, 9)
    outline = [p for p in shape.outline() if p[0] * side >= -1e-6]
    outline = [(x - side * 5.15, z) for x, z in outline]
    outline.append((-side * 5.15, 0.02))
    if side < 0:  # keep them all running clockwise seen from -y
        outline = [(-side * 5.15, 0.02)] + [p for p in outline[:-1]]
    for y, flip in ((-0.22, False), (0.22, True)):
        pts = [(x, y, z) for x, z in outline]
        middle = (-side * 2.6, y, 6.5)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            k.face([middle, b, a] if not flip else [middle, a, b], "bronze_door", tone=0.45)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        k.face([(a[0], -0.22, a[1]), (a[0], 0.22, a[1]), (b[0], 0.22, b[1]), (b[0], -0.22, b[1])][::-1], "bronze_door", tone=0.6)
    mid = -side * 2.58
    for y, turn in ((-0.22, 0), (0.22, 180)):
        with k.at(mid, y, 0, turn):
            for z, h in ((0.5, 2.5), (3.4, 2.5), (6.3, 2.5), (9.2, 2.2)):
                moulding(k, [(-1.95, z), (-1.95, z + h), (1.95, z + h), (1.95, z), (-1.95, z)], [(0, 0), (0, 0.07), (0.16, 0.13), (0.30, 0.07), (0.30, 0)], "bronze_door", 0.85)
                for q in (-1.2, 0.0, 1.2):  # cups in relief, all of them full
                    k.lathe(q, -0.05, [(0.0, z + 0.45), (0.28, z + 0.5), (0.08, z + 0.75), (0.08, z + 1.0), (0.34, z + 1.3), (0.42, z + 1.85), (0.0, z + 1.75)], 8, "bronze_door",
                            tone=0.95, arc=(math.pi, TAU))
            ring = [(1.95 * -1 if turn == 0 else 1.95, 5.9)]
            for x, z in ring:
                k.lathe(x * side, -0.1, [(0.0, z - 0.22), (0.24, z - 0.05), (0.24, z + 0.05), (0.0, z + 0.22)], 8, "iron", tone=0.9)
    for z in (1.4, 7.6):
        k.lathe(0, 0, [(0.30, z), (0.34, z + 0.1), (0.34, z + 0.9), (0.30, z + 1.0)], 8, "iron", tone=0.6)
    thing = k.build(reach=3.0, rays=16, ground=False, smooth=30, floor=0.3)
    thing.location = (side * 5.15, 0.95, 0)
    return thing


def broken_seal():
    """The door was walled up from outside. Someone has just knocked a way through."""
    k = Kit("BrokenSeal", 52)
    course, long = 0.62, 1.5
    for j in range(13):
        z = j * course
        x = -5.2 + (0.75 if j % 2 else 0.0) - 0.75
        while x < 5.2:
            a, b = max(x, -5.2), min(x + long, 5.2)
            x += long
            if b - a < 0.2:
                continue
            mid = (a + b) / 2
            ragged = 0.4 + 0.9 * hash01(j, mid) - 0.14 * j
            if mid > ragged and not (mid > 4.3 and j < 5):
                continue
            slip = 0.10 * hash01(mid, j, 2)
            k.box(mid, -0.62 - slip, z, b - a - 0.04, 0.8, course - 0.035, "fieldstone", cell=9)
    for i in range(30):
        a, r = TAU * hash01(i, 11), 3.6 * math.sqrt(hash01(i, 12))
        x, y = 3.4 + math.cos(a) * r * 1.0, -3.2 + math.sin(a) * r * 0.75
        if 0.6 < x < 5.2:  # leave a way through
            x += 4.8
        with k.at(x, y, 0.0, 360 * hash01(i, 13), Matrix.Rotation(0.5 * (hash01(i, 14) - 0.5), 4, "X")):
            k.box(0, 0, -0.05 + 0.32 * (hash01(i, 15) > 0.75), 1.1 + 0.4 * hash01(i, 16), 0.75, 0.55, "fieldstone", cell=9)
    # A chain, cut, hanging from its staple.
    for i in range(9):
        with k.at(-3.6 + i * 0.05, -1.12, 5.6 - i * 0.36, 90 * (i % 2)):
            ring = [(0.13 * math.cos(TAU * j / 8), 0.24 * math.sin(TAU * j / 8)) for j in range(9)]
            for (ax, az), (bx, bz) in zip(ring[:-1], ring[1:]):
                k.beam((ax, 0, az), (bx, 0, bz), 0.07, 0.07, "iron", up=(0, 1, 0))
    return k.build(reach=3.0, rays=16, floor=0.25)


# --- the way up --------------------------------------------------------------------------------
def way_up():
    k = Kit("Stair", 60)
    for (y0, a), (y1, b) in zip(STAIR[:-1], STAIR[1:]):
        z0, z1 = a * CLIMB - CLIMB, b * CLIMB - CLIMB
        if a != b:
            stairs(k, -STEPS_HALF, STEPS_HALF, y0, z0, y1, z1, STEP, 0.33, 5, 0.72, 0.05)
        else:
            flat_floor(k, -STEPS_HALF, STEPS_HALF, y0, y1, z0, FLOOR, 3.2, 0.8)
    # Sloping walls either side.
    for s in (-1, 1):
        x0, x1 = (STEPS_HALF, STEPS_HALF + CURB) if s > 0 else (-STEPS_HALF - CURB, -STEPS_HALF)
        ys = [STAIR[0][0] - 1.5] + [y for y, _ in STAIR]
        for ya, yb in zip(ys[:-1], ys[1:]):
            n = max(1, round((yb - ya) / 3.5))
            for i in range(n):
                p, q = ya + (yb - ya) * i / n, ya + (yb - ya) * (i + 1) / n
                zp, zq = stair_z(p) + 0.95, stair_z(q) + 0.95
                k.face([(x0, p, zp), (x1, p, zp), (x1, q, zq), (x0, q, zq)], TRIM, tone=0.75)
                k.panel((x1, p, zp - 5.5), (x1, q, zq - 5.5), (x1, q, zq), (x1, p, zp), STONE, 3.5, 0.45)
                k.panel((x0, q, zq - 5.5), (x0, p, zp - 5.5), (x0, p, zp), (x0, q, zq), STONE, 3.5, 0.45)
        k.panel((x0, ys[0], stair_z(ys[0]) - 4), (x1, ys[0], stair_z(ys[0]) - 4), (x1, ys[0], stair_z(ys[0]) + 0.95), (x0, ys[0], stair_z(ys[0]) + 0.95), STONE, 3.5)
        mid = (x0 + x1) / 2
        for y in MOURNERS:
            k.box(mid, y, stair_z(y) - 1.2, 3.0, 3.0, 3.6, STONE, skip="b", cell=3, tone=0.6)
        for y in ((STAIR[1][0] + STAIR[2][0]) / 2, (STAIR[3][0] + STAIR[4][0]) / 2, STAIR[0][0] - 2.4):
            z = stair_z(y)
            k.box(mid, y, z - 2.0, 3.6, 3.6, 4.2, STONE, skip="b", cell=3, tone=0.5)
            k.box(mid, y, z + 2.2, 4.0, 4.0, 0.5, TRIM, cell=5, tone=0.85)
            k.lathe(mid, y, [(0.9, z + 2.7), (0.5, z + 3.1), (0.5, z + 3.6), (1.5, z + 4.4), (1.75, z + 5.0), (1.5, z + 5.0), (0.0, z + 4.4)], 12, TRIM, tone=0.7)

    # The terrace, its retaining wall and a low parapet along the drop.
    f = FORECOURT - 0.3
    flat_floor(k, -f, f, STAIR[-1][0], 1.6, 0.0, FLOOR, 3.0, 0.8)
    front = STAIR[-1][0]
    for s in (-1, 1):
        a, b = (STEPS_HALF, f) if s > 0 else (-f, -STEPS_HALF)
        with k.at(0, front, 0):
            wall(k, a, b, -15, 0, STONE, (), 3.4, 0.45)
        k.box((a + b) / 2, front + 0.5, 0, b - a, 1.0, 1.15, TRIM, skip="b", cell=3.5, tone=0.7)
        with k.at(s * f, 0, 0, EAST_OF[s]):
            wall(k, -36 if s > 0 else 0, 0 if s > 0 else 36, -15, 0, STONE, (), 3.4, 0.45)
        k.box(s * (f - 0.5), front / 2 - 4, 0, 1.0, -front - 8, 1.15, TRIM, skip="b", cell=3.5, tone=0.7)
        # Corner towers of the terrace, each with a cold fire bowl.
        x = s * (f - 1.6)
        k.box(x, front + 1.4, -14, 4.6, 4.6, 16.4, STONE, skip="b", cell=3.2, tone=0.5)
        k.box(x, front + 1.4, 2.4, 5.2, 5.2, 0.6, TRIM, cell=5, tone=0.85)
        k.lathe(x, front + 1.4, [(1.2, 3.0), (0.6, 3.5), (0.6, 4.2), (1.9, 5.2), (2.2, 6.0), (1.9, 6.0), (0.0, 5.2)], 12, TRIM, tone=0.7)
    way = k.build(reach=6.0, rays=18, floor=0.2)

    # What you really stand on: ramps, because feet catch on steps.
    r = Kit("Ramp", 61)
    for (y0, a), (y1, b) in zip(STAIR[:-1], STAIR[1:]):
        slope(r, -STEPS_HALF, STEPS_HALF, y0, a * CLIMB - CLIMB, y1, b * CLIMB - CLIMB, FLOOR)
    slope(r, -f, f, STAIR[-1][0], 0, 1.6, 0, FLOOR)
    slope(r, -STEPS_HALF - CURB, STEPS_HALF + CURB, STAIR[0][0] - 9, -CLIMB - 1.2, STAIR[0][0], -CLIMB, FLOOR)  # rises out of the ground
    for s in (-1, 1):
        x0, x1 = (STEPS_HALF, STEPS_HALF + CURB) if s > 0 else (-STEPS_HALF - CURB, -STEPS_HALF)
        for (y0, _), (y1, _) in zip(STAIR[:-1], STAIR[1:]):
            z0, z1 = stair_z(y0), stair_z(y1)
            for x, flip in ((x0, True), (x1, False)):
                q = [(x, y0, z0 - 5), (x, y1, z1 - 5), (x, y1, z1 + 0.95), (x, y0, z0 + 0.95)]
                r.face(q[::-1] if flip else q, FLOOR)
            slope(r, x0, x1, y0, z0 + 0.95, y1, z1 + 0.95, FLOOR)
        a, b = (STEPS_HALF, f) if s > 0 else (-f, -STEPS_HALF)
        r.box((a + b) / 2, front + 0.5, 0, b - a, 1.0, 1.15, FLOOR, skip="b", cell=99)
        r.box(s * (f - 0.5), front / 2 - 4, 0, 1.0, -front - 8, 1.15, FLOOR, skip="b", cell=99)
        r.box(s * (f - 1.6), front + 1.4, 0, 4.6, 4.6, 6, FLOOR, skip="b", cell=99)
        for y in MOURNERS + [(STAIR[1][0] + STAIR[2][0]) / 2, (STAIR[3][0] + STAIR[4][0]) / 2, STAIR[0][0] - 2.4]:
            r.box((x0 + x1) / 2, y, stair_z(y) - 1, 3.2, 3.2, 7, FLOOR, skip="b", cell=99)
    ramp = r.build(shade=False)
    return way, ramp


EAST_OF = {1: 90, -1: -90}


def cliffs():
    """Living rock closing the gaps between the cut stone and the mountain."""
    k = Kit("Cliffs", 71)
    for i in range(26):  # a brow over the crown and down both ends
        f = i / 25
        a = math.pi * f
        x = -math.cos(a) * 40.0
        z = 6 + math.sin(a) ** 0.6 * 52 + 5 * (hash01(i, 1) - 0.5)
        y = 5.5 + 2.4 * hash01(i, 2) + 1.5 * abs(math.cos(a))
        size = 7.0 + 3.4 * hash01(i, 3)
        boulder(k, x, y, z, size * 1.05, size * 0.85, size * 1.25, ROCK, i * 1.7, 0.34, 6)
    for i in range(18):  # the lower ends, where the terrace meets the cliff
        s = 1 if i % 2 else -1
        x = s * (37.5 + 6.5 * hash01(i, 21))
        y = 4.0 - 30 * hash01(i, 22) ** 1.5
        size = 3.0 + 4.2 * hash01(i, 23) * (1 if y > -12 else 0.6)
        if s > 0 and 26 < x < 35 and y > -6:
            continue
        boulder(k, x, y, size * 0.35, size, size * 0.9, size * 1.35, ROCK, 40 + i * 1.3, 0.34, 5)
    for i in range(14):  # rubble along the foot of the walls
        s = 1 if i % 2 else -1
        x, y = s * (25.5 + 6.5 * hash01(i, 31)), -2.0 - 11 * hash01(i, 32)
        if s > 0 and x > 26.5 and y > -8:
            continue
        size = 0.35 + 1.0 * hash01(i, 33) ** 2
        boulder(k, x, y, size * 0.3, size, size * 0.85, size * 0.7, ROCK, 80 + i, 0.3, 3)
    return k.build(reach=8.0, rays=18, ground=False, floor=0.2)


def fallen_head():
    """The left king's head, where it came to rest at the bottom of the stair."""
    k = Kit("FallenHead", 81)
    tilt = Matrix.Rotation(math.radians(-34), 4, "X") @ Matrix.Rotation(math.radians(24), 4, "Y")
    with k.at(0, 0, 1.1, 0, tilt):
        head = [
            ((0, 0.1, 1.8), 2.0, (0, -0.35, 0.3), 1.8), ((0, 0.2, -1.6), 1.5, (0, 0, 0.2), 1.6),
            ((-1.15, -1.72, 1.85), 0.42, (1.15, -1.72, 1.85), 0.42), ((-1.0, -1.45, 0.5), 0.62, (-0.7, -1.6, 0.1), 0.5), ((1.0, -1.45, 0.5), 0.62, (0.7, -1.6, 0.1), 0.5),
            [(-0.42, -1.7, 0.3), (0.42, -1.7, 0.3), (0, -2.95, 0.4), (-0.24, -1.7, 1.9), (0.24, -1.7, 1.9), (0, -2.15, 1.8)],
            ((-0.25, -2.15, -0.15), 0.42, (-1.5, -1.7, -1.2), 0.30), ((0.25, -2.15, -0.15), 0.42, (1.5, -1.7, -1.2), 0.30),
            ((0, -1.35, -0.7), 1.65, (0, -2.2, -4.0), 1.35), ((-1.75, 0.2, 1.4), 1.05, (-2.4, 0.2, -2.2), 1.2), ((1.75, 0.2, 1.4), 1.05, (2.4, 0.2, -2.2), 1.2),
        ]

        def press(p, n):
            x, y, z = p.T
            beard = np.sin(x * 7.5 + 1.1 * np.sin(z * 0.8)) * 0.20 * ((np.abs(x) < 2.0) & (y < -1.4) & (z < -1.0))
            hair = np.sin(np.arctan2(y, x) * 26 + z * 0.8) * 0.14 * ((np.abs(x) > 1.5) & (z < 1.8) & (y > -1.0))
            return p + n * (beard + hair + 0.14 * np.sin(x * 1.9 + z * 1.1) * np.sin(y * 1.7))[:, None]

        lay_flesh(k, fused(head, voxel=0.13, smooth=2, faces=6500, press=press), STATUE, 0.55)
        crown(k, 0, 0.05, 2.3, 2.15)
    for i in range(12):
        a, r = TAU * hash01(i, 3), 3.4 + 3.4 * hash01(i, 4)
        size = 0.3 + 0.8 * hash01(i, 5) ** 2
        boulder(k, math.cos(a) * r, math.sin(a) * r, size * 0.2, size, size * 0.8, size * 0.6, STATUE, i, 0.25, 3)
    return k.build(reach=3.5, rays=20, floor=0.12)


def camp():
    """Three people slept here a week ago. The fire has been out for days."""
    k = Kit("Camp", 91)
    # Two ridge tents, one slumped.
    for x, y, turn, sag in ((21.0, -21.5, 18, 0.0), (25.6, -17.0, 64, 0.55)):
        with k.at(x, y, 0, turn):
            h, w, d = 1.9 - sag, 1.45, 1.7
            for s in (-1, 1):
                q = [(s * w, -d, 0), (s * w, d, 0), (0, d, h), (0, -d, h + 0.05)]
                k.face(q if s > 0 else q[::-1], "canvas", tone=0.5 + 0.2 * s)
                k.face((q if s < 0 else q[::-1]), "canvas", tone=0.1)
            k.face([(w, d, 0), (-w, d, 0), (0, d, h)], "canvas", tone=0.3)
            k.beam((0, -d - 0.1, 0), (0, -d - 0.1, h + 0.25), 0.08, 0.08, "timber")
            k.beam((0, d + 0.1, 0), (0, d + 0.1, h + 0.2), 0.08, 0.08, "timber")
            k.box(0.35, 0, 0, 0.7, 2.2, 0.12, "wool_red", tone=0.6)
            k.box(0.35, 0.95, 0.12, 0.5, 0.35, 0.14, "canvas", tone=0.8)
    with k.at(20.0, -15.5, 0):  # dead fire, a log to sit on, a pot
        for i in range(9):
            a = TAU * i / 9
            boulder(k, math.cos(a) * 0.75, math.sin(a) * 0.75, 0.08, 0.2, 0.17, 0.16, ROCK, i + 0.5, 0.2, 2)
        k.lathe(0, 0, [(0.62, 0.02), (0.3, 0.10), (0.0, 0.12)], 9, "charcoal", tone=0.4)
        for a in (0.3, 1.5, 2.6):
            k.beam((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.08), (-math.cos(a) * 0.35, -math.sin(a) * 0.35, 0.22), 0.11, 0.11, "charcoal")
        k.beam((-1.9, -0.9, 0.22), (-1.5, 1.2, 0.22), 0.42, 0.42, "bark")
        k.lathe(0.35, 0.1, [(0.0, 0.16), (0.2, 0.18), (0.26, 0.34), (0.24, 0.42), (0.21, 0.40), (0.0, 0.24)], 9, "iron", tone=0.7)
    with k.at(26.0, -24.5, 0, 24):  # hand cart with the first of the loot
        k.box(0, 0, 0.62, 1.3, 2.1, 0.1, "planks", tone=0.5)
        for s in (-1, 1):
            k.box(s * 0.65, 0, 0.72, 0.07, 2.1, 0.42, "planks", tone=0.6)
            k.beam((s * 0.55, -1.05, 0.66), (s * 0.45, -2.35, 0.34), 0.08, 0.08, "timber")
            with k.at(s * 0.82, 0.15, 0.58):
                for i in range(12):
                    a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
                    k.beam((0, math.cos(a0) * 0.55, math.sin(a0) * 0.55), (0, math.cos(a1) * 0.55, math.sin(a1) * 0.55), 0.09, 0.1, "timber", up=(1, 0, 0))
                    if i % 2:
                        k.beam((0, 0, 0), (0, math.cos(a0) * 0.52, math.sin(a0) * 0.52), 0.05, 0.05, "timber", up=(1, 0, 0))
        k.box(0.1, 0.3, 0.72, 0.8, 0.7, 0.45, "crate", tone=0.6)
        k.lathe(-0.25, -0.55, [(0.0, 0.72), (0.14, 0.73), (0.05, 0.86), (0.05, 0.98), (0.17, 1.1), (0.21, 1.28), (0.17, 1.26), (0.0, 1.14)], 9, "gold", tone=0.7)
    for x, y, s, t in ((17.4, -18.2, 0.75, 12), (18.3, -18.8, 0.6, 40), (17.6, -18.4, 0.5, 65)):
        k.box(x, y, 0.75 if t == 65 else 0, s, s, s, "crate", tone=0.4 + 0.01 * t)
    # Tools against the wall: two picks and a spade, three owners.
    for x, lean in ((8.9, 0.1), (9.5, 0.16), (10.1, 0.07)):
        k.beam((x, -10.6, 0), (x + lean, -10.05, 1.5), 0.06, 0.06, "timber")
        k.beam((x + lean - 0.34, -10.1, 1.42), (x + lean + 0.34, -10.1, 1.36), 0.09, 0.09, "iron")
    return k.build(reach=2.5, rays=18, floor=0.2)


def waystone():
    """Marks the turning by the village bridge: a crowned stone and a hand pointing up the valley."""
    k = Kit("Waystone", 95)
    k.box(0, 0, -0.4, 1.7, 1.3, 0.7, "gate_stone", cell=3, tone=0.5)
    k.box(0, 0, 0.3, 1.05, 0.7, 2.7, "gate_stone", cell=1, tone=0.7)
    k.box(0, 0, 3.0, 1.35, 0.95, 0.28, TRIM, cell=2, tone=0.8)
    crown(k, 0, 0, 3.28, 0.42)
    with k.at(0, -0.36, 0):
        for x0, x1, z, h in ((-0.42, 0.20, 1.82, 0.16), (0.02, 0.24, 1.98, 0.13), (0.02, 0.24, 1.69, 0.13), (0.20, 0.44, 1.84, 0.12)):
            k.box((x0 + x1) / 2, -0.03, z, x1 - x0, 0.09, h, "gilded", skip="n", cell=9)
        inscription(k, "HALDOR", 0, 2.35, 0.17)
    return k.build(reach=2.0, rays=18, floor=0.2)


if __name__ == "__main__":
    fresh_scene()
    mourner()
    for name, make in (("fallen_head", fallen_head), ("waystone", waystone)):
        fresh_scene()
        thing = make()
        export(name, [thing], solid=[thing])
    fresh_scene()
    main, kings = facade()
    doors = [leaf(-1), leaf(1)]
    way, ramp = way_up()
    others = [broken_seal(), cliffs(), camp()]
    export("gate", [main, kings, *doors, way, ramp, *others], solid=[main, kings, *doors, others[0], others[1], others[2]], unseen=[ramp])
