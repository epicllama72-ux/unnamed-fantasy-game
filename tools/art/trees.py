"""Trees and bushes, each at three levels of detail (name_0 near .. name_2 far)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Vector  # noqa: E402

GOLDEN = math.pi * (3 - math.sqrt(5))


def trunk(k, height, r, sides, lean=0.0, top=0.03):
    n = 5 if sides > 4 else 2
    prof = [(r * 1.7, -0.7), (r * 1.15, 0.25)]
    prof += [(r * (1 - 0.92 * (i / n) ** 0.9) + top, 0.25 + (height - 0.25) * i / n) for i in range(1, n + 1)]
    k.lathe(0, 0, prof, sides, "bark", tone=0.5)


def bough(k, angle, z, length, width, droop, lift, segments, start, rise, tone):
    """A limb of needles with a roof-shaped cross-section, so it has body seen side-on."""
    ca, sa = math.cos(angle), math.sin(angle)
    side = Vector((-sa, ca, 0))

    def spot(s, across):
        r = start + length * s
        h = z + length * (lift * s - droop * s * s + 0.10 * max(0.0, s - 0.75) ** 2 * 8)
        body = width * (0.55 + 0.45 * math.sin(math.pi * min(1, s * 0.9 + 0.1)))
        p = Vector((ca * r, sa * r, h)) + side * across * body
        p.z -= abs(across) * body * 0.62
        return p

    def lit(s, across):
        n = Vector((ca, sa, 0)) * (0.35 + 0.4 * s) + Vector((0, 0, 0.75)) + side * across * 0.7
        return n.normalized()

    def dark(s):
        return (0.16 + 0.84 * s ** 0.8) * (0.62 + 0.38 * rise)

    for i in range(segments):
        s0, s1 = i / segments, (i + 1) / segments
        for sgn in (-1, 1):
            v = 0.5 + sgn * 0.5
            pts = [spot(s0, 0), spot(s1, 0), spot(s1, sgn * 0.5), spot(s0, sgn * 0.5)]
            uv = [(s0, 0.5), (s1, 0.5), (s1, v), (s0, v)]
            nn = [lit(s0, 0), lit(s1, 0), lit(s1, sgn * 0.5), lit(s0, sgn * 0.5)]
            sh = [dark(s0), dark(s1), dark(s1) * 0.86, dark(s0) * 0.86]
            sw = [s0 * s0, s1 * s1, s1 * s1, s0 * s0]
            if sgn > 0:
                pts, uv, nn, sh, sw = (a[::-1] for a in (pts, uv, nn, sh, sw))
            k.face(pts, "fir", uv, tone, sw, nn, sh)


def fir(name, seed, height, clear, spread, rows, per_row, droop, lift=0.12, ragged=0.15, shape=0.85, girth=0.26):
    out = []
    # Near: every limb. Middle: fewer, broader limbs. Far: a stack of ragged cones.
    for lod, (row_share, limb_share, segments, sides, fat) in enumerate(((1.0, 1.0, 4, 8, 1.0), (0.52, 0.62, 2, 4, 1.65))):
        k = Kit(f"{name}_{lod}", seed)
        rng = random.Random(seed)
        trunk(k, height, girth, sides)
        n = max(5, round(rows * row_share))
        turn = 0.0
        for i in range(n):
            t = i / (n - 1)
            z = clear + (height * 0.985 - clear) * t ** 0.92
            reach = spread * (1 - t) ** shape + 0.35
            limbs = max(3, round(per_row * limb_share * (1 - 0.45 * t)))
            for j in range(limbs):
                turn += GOLDEN if lod == 0 else TAU / limbs
                if lod == 0 and rng.random() < ragged * (1 - t):
                    continue
                length = reach * rng.uniform(1 - ragged * 1.6, 1.12)
                a = turn + rng.uniform(-0.25, 0.25) + i * 0.7
                bough(k, a, z + rng.uniform(-0.2, 0.2), length, (length * 0.46 + 0.22) * fat, droop * rng.uniform(0.75, 1.25) * (1 - 0.55 * t),
                      lift + 0.35 * t, segments, girth * 0.5 * (1 - t), t, rng.random())
        for f in range(3):
            bough(k, f * TAU / 3, height * 0.93, 0.75, 0.5 * fat, -0.9, 0.2, max(1, segments // 2), 0.0, 1.0, 0.6)
        out.append(k.build(shade=False))

    k = Kit(f"{name}_2", seed)
    rng = random.Random(seed + 5)
    tiers = 6
    for i in range(tiers):
        t = i / tiers
        z0 = clear * 0.8 + (height - clear * 0.8) * t ** 0.95
        z1 = min(height, z0 + (height - clear) * (0.40 - 0.10 * t))
        r = (spread * (1 - t) ** shape + 0.3) * 0.92
        points = 9 if i < 4 else 7
        phase = rng.uniform(0, TAU)
        rim = []
        for j in range(points):
            a = phase + TAU * j / points
            q = r * (1.0 if j % 2 == 0 else 0.66) * rng.uniform(0.85, 1.1)
            rim.append(Vector((math.cos(a) * q, math.sin(a) * q, z0 - (0.09 * r if j % 2 == 0 else -0.10 * r))))
        tip = Vector((0, 0, z1))
        for j in range(points):
            a, b = rim[j], rim[(j + 1) % points]
            nn = [(Vector((p.x, p.y, 0)).normalized() + Vector((0, 0, 0.65))).normalized() for p in (a, b)] + [Vector((0, 0, 1))]
            mid = (nn[0] + nn[1] + Vector((0, 0, 0.6))).normalized()
            k.face([a, b, tip], "fir_far", None, rng.random(), None, [nn[0], nn[1], mid], [0.95, 0.95, 0.42 + 0.35 * t])
    if clear > 1.2:
        k.lathe(0, 0, [(girth * 1.2, -0.6), (girth * 0.9, clear + 1.0)], 4, "bark", tone=0.5)
    out.append(k.build(shade=False))
    return out


def leaf_card(k, centre, size, normal, shade, tone, sway):
    """Modelled flat facing the front; the shader swings each one round to face the camera."""
    c, h = Vector(centre), size / 2
    pts = [c + Vector((-h, 0, -h)), c + Vector((h, 0, -h)), c + Vector((h, 0, h)), c + Vector((-h, 0, h))]
    k.face(pts, "leaves", [(0, 0), (1, 0), (1, 1), (0, 1)], tone, [sway] * 4, [normal] * 4, [shade] * 4, size=size)


def blob_cards(k, rng, centre, radius, squash, count, size, crown_centre, height):
    c = Vector(centre)
    for i in range(count):
        z = 1 - 1.72 * (i + 0.5) / count
        r = math.sqrt(max(0, 1 - z * z))
        a = GOLDEN * i + rng.uniform(-0.3, 0.3)
        d = Vector((r * math.cos(a), r * math.sin(a), z))
        p = c + Vector((d.x, d.y, d.z * squash)) * radius * rng.uniform(0.72, 0.98)
        n = (d * 0.75 + (p - Vector(crown_centre)).normalized() * 0.6 + Vector((0, 0, 0.15))).normalized()
        shade = 0.42 + 0.58 * min(1, max(0, 0.5 + 0.55 * d.z))
        leaf_card(k, p, size * rng.uniform(0.82, 1.2), n, shade, rng.random(), min(1, p.z / height))


def lump(k, rng, centre, radius, squash, sides, rings):
    """Faceted ball for the far version."""
    c = Vector(centre)

    def pt(i, j):
        phi = math.pi * j / rings
        a = TAU * (i % sides) / sides + (0.4 if j % 2 else 0)
        wob = 0.86 + 0.24 * random.Random(hash((i % sides, j, round(c.x * 10), round(c.y * 10)))).random()
        d = Vector((math.sin(phi) * math.cos(a), math.sin(phi) * math.sin(a), math.cos(phi)))
        return c + Vector((d.x, d.y, d.z * squash)) * radius * wob, d

    for j in range(rings):
        for i in range(sides):
            quad = [pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j), pt(i, j)]
            if j == 0:
                quad = quad[:3]
            elif j == rings - 1:
                quad = quad[1:]
            k.face([q[0] for q in quad], "leaves_far", None, rng.random(), None, [q[1] for q in quad],
                   [0.42 + 0.58 * min(1, max(0, 0.5 + 0.55 * q[1].z)) for q in quad])


def broadleaf(name, seed, height, blobs, card, counts, trunk_r=0.0, squash=0.82):
    out = []
    crown = sum((Vector(b[:3]) for b in blobs), Vector()) / len(blobs)
    for lod in (0, 1):
        k = Kit(f"{name}_{lod}", seed)
        rng = random.Random(seed)
        if trunk_r:
            base = crown.z * 0.86
            k.lathe(0, 0, [(trunk_r * 1.7, -0.6), (trunk_r * 1.1, 0.3), (trunk_r * 0.85, base * 0.6), (trunk_r * 0.6, base)], 7 if lod == 0 else 4, "bark", tone=0.5)
            for b in blobs[1:] if lod == 0 else ():
                k.beam((0, 0, base * 0.62), (b[0] * 0.85, b[1] * 0.85, b[2] - b[3] * 0.25), trunk_r * 0.7, trunk_r * 0.7, "bark", up=(0.3, 1, 0), tone=0.4)
        for x, y, z, r in blobs:
            n = max(5, round(counts[lod] * (r / blobs[0][3]) ** 1.6))
            blob_cards(k, rng, (x, y, z), r, squash, n, card * (1.0, 1.55)[lod], crown, height)
        out.append(k.build(shade=False))
    k = Kit(f"{name}_2", seed)
    rng = random.Random(seed)
    if trunk_r:
        k.lathe(0, 0, [(trunk_r * 1.3, -0.6), (trunk_r, crown.z)], 4, "bark", tone=0.5)
    for x, y, z, r in blobs[:4]:
        lump(k, rng, (x, y, z), r * 1.02, squash, 6, 4)
    out.append(k.build(shade=False))
    return out


fresh_scene()
everything = []
# Tall forest fir, a ragged old one with a bare lower trunk, and a slim young one.
everything += fir("fir_tall", 3, 17.0, 1.7, 3.7, 19, 7, 0.52)
everything += fir("fir_old", 8, 21.0, 6.2, 4.3, 15, 6, 0.66, lift=0.05, ragged=0.42, shape=0.62, girth=0.36)
everything += fir("fir_slim", 21, 10.5, 0.7, 1.75, 17, 6, 0.42, lift=0.22, ragged=0.06, shape=0.72, girth=0.15)
everything += broadleaf("oak", 5, 9.5, [(0, 0, 5.8, 2.7), (1.9, 0.6, 4.9, 1.9), (-1.7, 1.1, 5.0, 2.0), (-0.5, -1.9, 4.6, 1.9), (0.5, 0.2, 7.5, 1.7)], 1.75, (36, 14), 0.30)
everything += broadleaf("bush", 14, 2.4, [(0, 0, 0.95, 1.25), (1.0, 0.35, 0.72, 0.9), (-0.85, 0.5, 0.75, 0.95)], 0.98, (30, 11), squash=0.86)
everything += broadleaf("shrub", 31, 1.1, [(0, 0, 0.42, 0.62), (0.5, -0.2, 0.34, 0.45)], 0.55, (18, 8))
for i, thing in enumerate(everything):
    print(f"built {thing.name}: {sum(len(p.vertices) - 2 for p in thing.data.polygons)} triangles")
export("trees", everything)
