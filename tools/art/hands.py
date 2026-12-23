"""What the player holds: a torch in the left hand, a sword in the right.

Modelled in centimetres in the camera's own space (x right, y away, z up, eye at the origin)
and shrunk to metres on export, so each arm drops straight onto the camera in Godot.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from sculpt import aim, fused, lay_flesh, pebble, tube  # noqa: E402

# --- the fist --------------------------------------------------------------------------------
def fist(bar, first, forearm, wrist, lefty=False):
    """A right hand closed around a bar of radius `bar` along z, seen from -y. `first` is the
    bearing of the knuckles in degrees and `forearm` the direction the arm leaves in."""
    parts, nails = [], []

    def ring(r, deg, z):
        return Vector((r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z))

    wrist = Vector(wrist)
    forearm = Vector(forearm).normalized()
    knuckles = []
    for z, long, thick in ((2.95, 0.95, 0.99), (0.98, 1.04, 1.02), (-0.98, 0.98, 0.97), (-2.80, 0.80, 0.86)):
        radii = [bar + 2.0, bar + 1.75, bar + 1.18, bar + 0.86]
        spots, bearing = [ring(radii[0], first, z)], first
        for a, b, bone in zip(radii[:-1], radii[1:], (4.9, 2.9, 2.3)):
            bone *= long
            bearing += math.degrees(math.acos(max(-1, min(1, (a * a + b * b - bone * bone) / (2 * a * b)))))
            spots.append(ring(b, bearing, z - 0.35 * (bearing - first) / 200))
        fat = [1.06, 0.97, 0.86, 0.70]
        for i in range(3):
            parts.append((spots[i], fat[i] * thick, spots[i + 1], fat[i + 1] * thick))
        knuckles.append((spots[0], thick))
        bone = (spots[3] - spots[2]).normalized()
        out = Vector((spots[3].x, spots[3].y, 0)).normalized()
        out = (out - bone * out.dot(bone)).normalized()
        nails.append((spots[2].lerp(spots[3], 0.93) + out * 0.62 * thick, bone * 0.62, Vector((0, 0, 0.50 * thick)), out * 0.20))

    side = forearm.cross(Vector((0, 0, 1))).normalized()
    broad = forearm.cross(side).normalized()
    for (spot, thick), slide in zip(knuckles, (-1.0, -0.35, 0.35, 1.0)):
        heel = wrist + broad * slide * 1.5
        parts.append((heel, 1.75, spot + Vector((0.55, -0.9, 0)), 1.22 * thick))
        parts.append((spot + Vector((0.55, -0.9, 0)), 1.2 * thick, spot, 1.10 * thick))  # knuckle

    # Thumb: a fat base low on the near side, then across the front to rest above the fingertips.
    base, joint, bend, tip = Vector((3.7, -3.4, -1.4)), Vector((2.9, -3.7, 2.0)), Vector((0.6, -3.75, 3.75)), Vector((-1.75, -2.9, 4.15))
    if bar > 1.7:  # around a thicker bar it reaches less far
        joint, bend, tip = Vector((3.3, -4.1, 2.7)), Vector((0.9, -4.3, 4.1)), Vector((-1.6, -3.6, 4.2))
    parts += [(wrist, 1.95, base, 1.85), (base, 1.85, joint, 1.28), (joint, 1.24, bend, 1.04), (bend, 1.02, tip, 0.78)]
    parts.append((wrist + Vector((0, 0.8, -0.2)), 1.7, Vector((bar + 1.75, -0.8, -3.0)), 1.35))  # heel of the palm
    bone = (tip - bend).normalized()
    out = Vector((-0.10, -0.80, 0.55))
    out = (out - bone * out.dot(bone)).normalized()
    nails.append((bend.lerp(tip, 0.90) + out * 0.70, bone * 0.72, bone.cross(out) * 0.58, out * 0.20))

    for s in (-1, 1):
        parts.append((wrist + broad * s * 0.8, 2.25, wrist + forearm * 13 + broad * s * 1.0, 2.8))

    if lefty:
        flip = lambda v: Vector((-v.x, v.y, v.z))
        parts = [(flip(Vector(a)), ra, flip(Vector(b)), rb) for a, ra, b, rb in parts]
        nails = [tuple(flip(Vector(v)) for v in n) for n in nails]
        wrist, forearm = flip(wrist), flip(forearm)
    return parts, nails, wrist, forearm


def lay_fist(k, parts, nails):
    lay_flesh(k, fused(parts))
    for centre, along, across, out in nails:
        pebble(k, centre, (along, across, out), "skin", 1.0)


def finish(kit, pivot):
    """Bake shading at centimetre scale, then shrink to metres around the pivot."""
    thing = kit.build(reach=3.6, rays=28, ground=False, floor=0.10)
    thing.data.transform(Matrix.Scale(0.01, 4) @ Matrix.Translation(-Vector(pivot)))
    for loop in thing.data.uv_layers[0].data:
        loop.uv = loop.uv * 0.01
    thing.location = Vector(pivot) * 0.01
    return thing


# --- right arm, and what it can hold -----------------------------------------------------------------
GRIP = Matrix.Translation((27.5, 54.0, -15.4)) @ aim((0.32, 0.50, 0.82))
PIVOT = (40, 32, -32)


def sword_arm():
    k = Kit("SwordArm", 4)
    inward = GRIP.inverted().to_3x3()
    parts, nails, wrist, forearm = fist(1.45, 64, inward @ Vector((0.52, -0.60, -0.61)), (5.3, -3.9, -4.3))
    with k.at(matrix=GRIP):
        lay_fist(k, parts, nails)
        # Bracer: tooled leather with rolled rims, wrapping the forearm from the wrist back.
        with k.at(*(wrist + forearm * 1.5), matrix=aim(forearm, (0, 0, 1))):
            profile = [(0.0, 3.75), (0.2, 4.05), (3, 4.15), (8, 4.7), (14, 5.35), (20, 5.9), (30, 6.5), (42, 7.0), (62, 7.7), (84, 8.4)]
            tube(k, profile, 28, "leather", 0.5, squash=0.90)
            for z, r, fat, tone in ((0.0, 3.95, 0.42, 0.95), (1.15, 4.05, 0.24, 0.7), (9.6, 4.95, 0.36, 0.9), (10.7, 5.05, 0.22, 0.6), (20.5, 6.0, 0.4, 0.85)):
                ring = [(z + fat * math.sin(a), r + fat * math.cos(a)) for a in (-1.5, -0.8, 0.0, 0.8, 1.5)]
                tube(k, ring, 28, "bronze", tone, squash=0.90)
    return finish(k, PIVOT)


# Each weapon is drawn in centimetres round its grip: +z up the blade, +x its right hand side.
def bevelled(k, steps, mat, tones, thick=0.46):
    """A blade from (height, half-width) steps: two broad bevels meeting at a bright central ridge."""
    for (z0, w0), (z1, w1) in zip(steps[:-1], steps[1:]):
        for near in (-1, 1):
            def across(w, z):
                d = thick * min(1.0, w / 1.4) * near
                return [Vector((-w, 0, z)), Vector((-0.16 * w, d, z)), Vector((0.16 * w, d, z)), Vector((w, 0, z))]
            a, b = across(w0, z0), across(w1, z1)
            for i, tone in enumerate(tones):
                q = [a[i], a[i + 1], b[i + 1], b[i]]
                uv = [(p.x, p.z) for p in q]
                k.face(q if near < 0 else q[::-1], mat, uv if near < 0 else uv[::-1], tone, shades=[0.95] * 4)


def travellers_sword(k):
    bevelled(k, [(7.2, 2.15), (14, 2.10), (24, 2.02), (34, 1.92), (44, 1.80), (52, 1.64), (57, 1.30), (60.5, 0.72), (62.6, 0.05)], "steel", (0.50, 1.0, 0.16))

    # Guard: a bar that dips toward the blade at its ends, with a knop on each.
    def bar(t):
        return Vector((t * 8.6, 0, 6.35 + 0.75 * t * t))
    for i in range(-6, 6):
        p, q = bar(i / 6), bar((i + 1) / 6)
        r0, r1 = (0.62 + 0.42 * (1 - abs(v / 6)) ** 1.5 for v in (i, i + 1))
        with k.at(*p, matrix=aim(q - p, (0, 0, 1))):
            tube(k, [(0, r0), ((q - p).length, r1)], 10, "bronze", 0.55)
    for s in (-1, 1):
        tip = bar(s)
        pebble(k, tip, ((1.15, 0, 0.1), (0, 1.05, 0), (0, 0, 1.15)), "bronze", 0.8)
        for up in (-1, 1):
            pebble(k, tip + Vector((-s * 0.7, 0, up * 1.0)), ((0.55, 0, 0), (0, 0.6, 0), (0, 0, 0.6)), "bronze", 0.7, 7, 4)
    k.box(0, 0, 5.4, 3.4, 2.1, 2.0, "bronze", cell=9, tone=0.5)
    tube(k, [(-6.4, 1.25), (-3, 1.5), (2, 1.5), (5.6, 1.35)], 12, "grip", 0.5)
    # Pommel: a knotted ball held by a collar.
    tube(k, [(-6.9, 1.2), (-6.6, 1.75), (-6.2, 1.75), (-5.9, 1.2)], 14, "bronze", 0.7)
    pebble(k, (0, 0, -8.7), ((2.25, 0, 0), (0, 2.0, 0), (0, 0, 2.15)), "bronze", 0.45, 14, 9)
    for i in range(9):
        a = TAU * i / 9
        d = Vector((math.cos(a) * 1.62, math.sin(a) * 1.45, -8.7 + 1.0 * (-1) ** i))
        pebble(k, d, ((0.55, 0, 0), (0, 0.55, 0), (0, 0, 0.55)), "bronze", 0.95, 6, 4)


def last_stone(k):
    """The mason's setting maul: a block of his own limestone, strapped to an ash haft."""
    knots = lambda a, z: 1 + 0.04 * math.sin(3 * a + z * 0.4)
    tube(k, [(-15, 0.0), (-14.8, 1.55), (-8, 1.45), (2, 1.45), (16, 1.55), (31, 1.7), (43.5, 1.8), (43.6, 0.0)], 12, "timber", 0.5, wobble=knots)
    for z in (-10.5, 12.0, 15.0):
        tube(k, [(z - 1.0, 1.55), (z - 0.8, 1.85), (z + 0.8, 1.85), (z + 1.0, 1.55)], 12, "leather", 0.6)
    chamfer = [(-10.2, 3.9), (-9.0, 5.2), (9.0, 5.2), (10.2, 3.9)]  # along x: half-size of the head
    for (x0, h0), (x1, h1) in zip(chamfer[:-1], chamfer[1:]):
        for turn in range(4):
            with k.at(0, 0, 35.5, matrix=Matrix.Rotation(math.radians(90 * turn), 4, "X")):
                k.face([(x0, -h0, -h0), (x1, -h1, -h1), (x1, -h1, h1), (x0, -h0, h0)], "maul_stone", [(x0, -h0), (x1, -h1), (x1, h1), (x0, h0)], 0.5 + 0.12 * (turn % 2))
    for s in (-1, 1):
        q = [(s * 10.2, -3.9, 31.6), (s * 10.2, 3.9, 31.6), (s * 10.2, 3.9, 39.4), (s * 10.2, -3.9, 39.4)]
        k.face(q if s > 0 else q[::-1], "maul_stone", tone=0.8)
        for turn in range(4):  # iron straps
            with k.at(0, 0, 35.5, matrix=Matrix.Rotation(math.radians(90 * turn), 4, "X")):
                k.face([(s * 5.6 - 1.1, -5.45, -5.45), (s * 5.6 + 1.1, -5.45, -5.45), (s * 5.6 + 1.1, -5.45, 5.45), (s * 5.6 - 1.1, -5.45, 5.45)], "iron", tone=0.7)
                pebble(k, (s * 5.6, -5.5, 3.0), ((0.6, 0, 0), (0, 0.4, 0), (0, 0, 0.6)), "iron", 0.95, 6, 4)
    for x, z in ((-2.2, 37.4), (-2.2, 34.6), (0.2, 37.4), (0.2, 34.6), (2.4, 36.0)):  # his mark
        k.box(x, -5.3, z - 1.1, 0.7, 0.3, 2.2, "tomb_dark", cell=9)


def hemlock(k):
    """The cook's cleaver, its edge stained by the last thing it chopped."""
    tube(k, [(-7.6, 0.0), (-7.4, 1.65), (-5, 1.35), (0, 1.5), (5.6, 1.4), (7.2, 1.3)], 12, "timber", 0.6)
    for z in (-3.8, 0.5, 4.8):
        pebble(k, (0, -1.45, z), ((0.42, 0, 0), (0, 0.22, 0), (0, 0, 0.42)), "bronze", 0.9, 6, 4)
    outline = [(-1.6, 7.0), (1.9, 7.0), (2.1, 31.5), (-0.6, 33.2), (-7.4, 32.2), (-8.6, 27.0), (-8.2, 12.0), (-5.2, 8.6)]
    edge = [(1.6, 7.6), (1.7, 31.0), (-6.4, 31.4), (-7.0, 13.0)]
    for near in (-1, 1):
        body = [(1.9, 0.42 * near, 7.0), (2.1, 0.42 * near, 31.5), (-0.6, 0.36 * near, 33.2), (-6.2, 0.24 * near, 31.4), (-6.8, 0.24 * near, 13.0), (-1.6, 0.42 * near, 7.0)]
        k.face(body[::-1] if near > 0 else body, "steel", tone=0.42)
        hone = [(-6.2, 0.24 * near, 31.4), (-7.4, 0.0, 32.2), (-8.6, 0.0, 27.0), (-8.2, 0.0, 12.0), (-6.8, 0.24 * near, 13.0)]
        k.face(hone[::-1] if near > 0 else hone, "venom_edge", tone=0.8)
        heel = [(-6.8, 0.24 * near, 13.0), (-8.2, 0.0, 12.0), (-5.2, 0.0, 8.6), (-1.6, 0.42 * near, 7.0)]
        k.face(heel[::-1] if near > 0 else heel, "steel", tone=0.7)
        pebble(k, (-0.2, 0.42 * near, 29.4), ((1.0, 0, 0), (0, 0.06, 0), (0, 0, 1.0)), "tomb_dark", 0.1, 9, 4)
        for i, (x, z, r) in enumerate(((-3.4, 24.0, 1.5), (-2.0, 15.5, 1.1), (-4.4, 18.5, 0.9), (0.2, 21.5, 0.8))):
            pebble(k, (x, 0.34 * near, z), ((r, 0, 0), (0, 0.05, 0), (0, 0, r * 1.5)), "stain", 0.5, 8, 4)
    k.face([(1.9, -0.42, 7.0), (1.9, 0.42, 7.0), (2.1, 0.42, 31.5), (2.1, -0.42, 31.5)], "steel", tone=0.9)
    k.face([(2.1, -0.42, 31.5), (2.1, 0.42, 31.5), (-0.6, 0.36, 33.2), (-0.6, -0.36, 33.2)], "steel", tone=0.8)


def winterkeep(k):
    """The captain's axe. Frost has never left it."""
    tube(k, [(-17, 0.0), (-16.6, 1.9), (-15.2, 1.9), (-14.6, 1.35), (0, 1.42), (30, 1.35), (54, 1.25), (57.5, 0.8), (58.5, 0.0)], 12, "timber", 0.35)
    for i in range(9):
        z = -11.5 + i * 2.3
        if z < -6 or z > 5:
            tube(k, [(z, 1.42), (z + 0.3, 1.68), (z + 1.5, 1.68), (z + 1.8, 1.42)], 10, "leather", 0.4 + 0.2 * (i % 2))
    tube(k, [(41.5, 1.5), (42.0, 2.2), (53.0, 2.2), (53.6, 1.5)], 12, "iron", 0.7)
    crescent = [(-2.0, 51.5), (-7.0, 53.5), (-12.5, 58.0), (-15.4, 53.0), (-16.6, 46.0), (-15.6, 38.5), (-12.6, 32.0), (-9.0, 38.0), (-6.2, 42.0), (-2.0, 43.5)]
    core = [(-2.0, 51.5), (-7.0, 52.5), (-11.2, 54.6), (-13.0, 50.6), (-13.8, 46.0), (-13.2, 40.6), (-11.6, 36.0), (-8.6, 39.4), (-6.0, 42.6), (-2.0, 43.5)]
    for near in (-1, 1):
        mid = (-6.8, 0.95 * near, 47.4)
        pts = [(x, 0.40 * near, z) for x, z in core]
        for p, q in zip(pts[:-1], pts[1:]):
            k.face([mid, p, q] if near > 0 else [mid, q, p], "frost_steel", tone=0.4)
        for i in range(1, 8):
            q = [(core[i][0], 0.40 * near, core[i][1]), (crescent[i][0], 0.0, crescent[i][1]), (crescent[i + 1][0], 0.0, crescent[i + 1][1]), (core[i + 1][0], 0.40 * near, core[i + 1][1])]
            k.face(q if near > 0 else q[::-1], "frost_steel", tone=0.95)
        for a, c, r in ((-9.0, 49.5, 0.5), (-10.4, 45.0, 0.6), (-8.2, 43.6, 0.4)):  # rime
            pebble(k, (a, 0.7 * near, c), ((r, 0, 0), (0, 0.3, 0), (0, 0, r)), "frost_steel", 1.0, 6, 4)
    for s, z0, z1 in ((1, 50.5, 44.5),):  # the spike behind
        tip = (9.2, 0, 46.6)
        ring = [(2.0, -1.3, z1), (2.0, 1.3, z1), (2.0, 1.3, z0), (2.0, -1.3, z0)]
        for i in range(4):
            k.face([ring[i], ring[(i + 1) % 4], tip][::-1], "frost_steel", tone=0.4 + 0.15 * i)
    for i in range(5):  # icicles under the head
        x = -3.4 - i * 1.7
        with k.at(x, 0, 41.2 - i * 1.4):
            k.lathe(0, 0, [(0.0, -2.4 - 1.3 * (i % 2)), (0.42, 0.3), (0.0, 0.6)], 5, "frost_steel", tone=1.0)


def wrens_spoon(k):
    """A silver serving spoon, dug down to a point. It has moved more stone than the maul."""
    for i in range(7):  # rag wound round the handle, long since shaped to a smaller hand
        z = -6.6 + i * 1.75
        tube(k, [(z, 0.9), (z + 0.35, 1.32), (z + 1.4, 1.32), (z + 1.75, 0.9)], 9, "linen", 0.4 + 0.25 * (i % 2))
    tube(k, [(-8.6, 0.0), (-8.4, 1.1), (-7.6, 1.2), (-6.4, 0.7), (6, 0.62), (14, 0.52), (19.5, 0.60)], 8, "silver", 0.7, squash=0.6)
    rows = [(18.8, 0.55, 0.0), (20.6, 1.9, 0.35), (23.2, 2.75, 0.75), (26.2, 2.7, 0.85), (28.8, 1.9, 0.55), (31.2, 0.75, 0.18), (32.8, 0.03, 0.0)]
    for (z0, w0, d0), (z1, w1, d1) in zip(rows[:-1], rows[1:]):
        for i in range(6):
            f0, f1 = -1 + i / 3, -1 + (i + 1) / 3
            pt = lambda f, w, d, z, back: Vector((f * w, d * (1 - f * f) * 1.4 + (0.18 if back else 0), z))
            front = [pt(f0, w0, d0, z0, False), pt(f1, w0, d0, z0, False), pt(f1, w1, d1, z1, False), pt(f0, w1, d1, z1, False)]
            k.face(front, "silver", tone=0.35 + 0.12 * i)
            back = [pt(f0, w0, d0, z0, True), pt(f1, w0, d0, z0, True), pt(f1, w1, d1, z1, True), pt(f0, w1, d1, z1, True)]
            k.face(back[::-1], "silver", tone=0.8)
    with k.at(0, -0.62, 12.0, matrix=Matrix.Scale(1.0, 4)):  # a wren on the stem
        k.face([(-0.9, 0, -0.2), (-0.3, 0, -0.9), (0.6, 0, -0.8), (1.1, 0, 0.0), (0.4, 0, 0.5), (-0.5, 0, 0.5)], "gold", tone=0.8)
        k.face([(0.8, 0, -0.1), (1.6, 0, 1.3), (1.0, 0, 1.4), (0.5, 0, 0.3)], "gold", tone=0.6)


def beloved(k):
    """The king's own sword, lit from inside by whatever kept him up."""
    bevelled(k, [(9.0, 2.75), (20, 2.7), (34, 2.6), (48, 2.45), (60, 2.25), (68, 1.9), (73, 1.1), (76, 0.05)], "ghost_steel", (0.55, 1.0, 0.25), 0.55)
    for near in (-1, 1):  # letters down the ridge
        for i in range(9):
            z = 14 + i * 5.4
            k.box(0, near * 0.60, z, 0.34, 0.12, 2.6, "ghost_light", cell=9)
            k.box(0.5 * (-1) ** i, near * 0.60, z + 0.9, 0.8, 0.12, 0.34, "ghost_light", cell=9)
    for s in (-1, 1):  # a guard like two halves of a crown
        for x, h in ((2.0, 3.4), (4.6, 2.6), (7.2, 3.6)):
            k.lathe(s * x, 0, [(0.95, 6.4), (0.85, 7.6), (0.0, 7.4 + h)], 6, "gold", tone=0.8)
        with k.at(0, 0, 6.2, matrix=aim((s, 0, 0.06), (0, 0, 1))):
            tube(k, [(0, 1.15), (8.0, 0.95), (9.6, 0.0)], 10, "gold", 0.6)
    k.box(0, 0, 5.2, 3.8, 2.4, 2.6, "gold", cell=9, tone=0.5)
    pebble(k, (0, -1.35, 6.5), ((0.85, 0, 0), (0, 0.5, 0), (0, 0, 0.85)), "wine", 0.9, 8, 5)
    tube(k, [(-7.0, 1.3), (-3, 1.5), (2, 1.5), (5.4, 1.4)], 12, "robe_red", 0.4)
    tube(k, [(-8.0, 1.0), (-7.6, 1.8), (-7.0, 1.8), (-6.6, 1.2)], 12, "gold", 0.7)
    pebble(k, (0, 0, -9.8), ((2.1, 0, 0), (0, 2.1, 0), (0, 0, 2.2)), "gold", 0.6, 12, 8)
    pebble(k, (0, -1.7, -9.8), ((0.9, 0, 0), (0, 0.7, 0), (0, 0, 0.9)), "wine", 0.9, 8, 5)


WEAPONS = {"Sword": travellers_sword, "LastStone": last_stone, "Hemlock": hemlock, "Winterkeep": winterkeep, "WrensSpoon": wrens_spoon, "Beloved": beloved}


# --- left arm: the torch --------------------------------------------------------------------------
def torch_arm():
    k = Kit("TorchArm", 9)
    hold = Matrix.Translation((-27.0, 54.0, -20.0)) @ aim((0.05, 0.20, 0.97))
    inward = hold.inverted().to_3x3()
    mirrored = inward @ Vector((-0.60, -0.52, -0.60))
    parts, nails, wrist, forearm = fist(1.85, 50, (-mirrored.x, mirrored.y, mirrored.z), (5.4, -4.0, -3.9), lefty=True)
    knots = lambda a, z: 1 + 0.05 * math.sin(3 * a + z * 0.5) + 0.035 * math.sin(7 * a - z * 0.9)
    ribs = lambda a, z: 1 + 0.07 * math.sin(9 * a + 0.6 * math.sin(z * 0.6)) + 0.03 * math.sin(5 * a + z * 1.7)
    with k.at(matrix=hold):
        lay_fist(k, parts, nails)
        tube(k, [(-19, 0.0), (-18.9, 1.5), (-8, 1.72), (0, 1.85), (6, 1.95), (9.2, 2.1)], 16, "torch_wood", 0.35, wobble=knots)
        # Flared iron collar, then the pitch-soaked head bound with thorned bands.
        tube(k, [(8.6, 2.1), (8.9, 3.1), (9.5, 3.75), (9.9, 3.75), (10.2, 3.2), (10.9, 2.5)], 18, "iron", 0.7)
        tube(k, [(10.0, 2.35), (12, 2.65), (16, 2.8), (20, 2.95), (23.6, 3.1), (24.6, 2.9), (24.9, 2.2)], 20, "torch_wood", 0.55, wobble=ribs)
        for z, r in ((13.2, 2.95), (18.6, 3.12), (23.0, 3.25)):
            tube(k, [(z - 0.45, r - 0.2), (z - 0.35, r + 0.18), (z + 0.35, r + 0.18), (z + 0.45, r - 0.2)], 18, "iron", 0.75)
            for i in range(6):
                a = TAU * (i + 0.35 * (z > 15)) / 6
                out = Vector((math.cos(a), math.sin(a), 0.25))
                with k.at(math.cos(a) * r, math.sin(a) * r, z, matrix=aim(out, (0, 0, 1))):
                    tube(k, [(0, 0.34), (0.9, 0.16), (1.35, 0.0)], 6, "iron", 0.95)
        lumps = lambda a, z: 1 + 0.16 * math.sin(4 * a + 1.0) + 0.10 * math.sin(7 * a)
        tube(k, [(24.2, 2.5), (25.1, 2.2), (25.7, 1.2), (25.9, 0.0)], 12, "ember", 0.6, wobble=lumps)

        # Woollen sleeve with a turned-back cuff and slack folds.
        with k.at(*(wrist + forearm * 4.2), matrix=aim(forearm, (0, 0, 1))):
            folds = lambda a, z: 1 + 0.045 * math.sin(3 * a + z * 0.55) + 0.05 * math.sin(z * 0.9 + 2 * math.sin(a)) + 0.02 * math.sin(6 * a - z)
            tube(k, [(0.4, 3.3), (-0.3, 4.0), (0.0, 4.6), (3.2, 4.75), (3.6, 4.35)], 24, "sleeve", 0.75, wobble=folds, squash=0.92)
            tube(k, [(3.0, 4.2), (6, 4.6), (9, 4.8), (12, 5.3), (15, 5.4), (18, 6.0), (24, 6.4), (30, 7.0), (42, 7.6)], 24, "sleeve", 0.45, wobble=folds, squash=0.92)
    arm = finish(k, (-41, 32, -35))
    flame = bpy.data.objects.new("Flame", None)
    bpy.context.scene.collection.objects.link(flame)
    flame.location = (hold @ Vector((0, 0, 24.4))) * 0.01 - arm.location
    flame.parent = arm
    return arm, flame


fresh_scene()
arm = sword_arm()
torch, flame = torch_arm()
held = []
for name, draw in WEAPONS.items():
    k = Kit(name, 20)
    with k.at(matrix=GRIP):
        draw(k)
    weapon = finish(k, PIVOT)
    weapon.parent = arm
    weapon.location = (0, 0, 0)
    held.append(weapon)
export("hands", [arm, torch, flame, *held])

# The same weapons as you find them: grip at the origin, blade along +y, in metres.
for name, draw in WEAPONS.items():
    fresh_scene()
    k = Kit("Model", 20)
    with k.at(matrix=Matrix.Rotation(math.radians(-90), 4, "X")):
        draw(k)
    thing = k.build(reach=3.6, rays=20, ground=False, floor=0.2)
    thing.data.transform(Matrix.Scale(0.01, 4))
    for loop in thing.data.uv_layers[0].data:
        loop.uv = loop.uv * 0.01
    export("weapon_" + "".join("_" + c.lower() if c.isupper() else c for c in name).lstrip("_"), [thing])
