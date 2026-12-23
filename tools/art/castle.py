"""The castle on the crag. Heights and widths follow the silhouette in the painting."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import TAU, Kit, export, fresh_scene  # noqa: E402

STONE, ROOF, LIT, DARK = "castle_stone", "castle_roof", "window_lit", "window_dark"


def lancet(k, x, y, z, facing, wide, tall, lit=False, frame=0.28):
    """Pointed window. `facing` is the outward direction in degrees, 270 being south."""
    with k.at(x, y, z, facing + 90):
        w, h = wide / 2, tall
        shape = [(-w, 0), (w, 0), (w, h * 0.68), (w * 0.55, h * 0.87), (0, h), (-w * 0.55, h * 0.87), (-w, h * 0.68)]
        k.face([(a, -0.06, b) for a, b in shape], LIT if lit else DARK, tone=k.rng.random())
        big = [(a * (1 + 2 * frame / wide), b if b == 0 else b + frame * (1.2 if a == 0 else 0.8)) for a, b in shape]
        for i in range(1, len(shape)):
            j = (i + 1) % len(shape)
            a0, a1, b0, b1 = shape[i], shape[j], big[i], big[j]
            k.face([(b0[0], -0.3, b0[1]), (b1[0], -0.3, b1[1]), (a1[0], -0.3, a1[1]), (a0[0], -0.3, a0[1])], STONE, tone=0.85)
            k.face([(b1[0], -0.3, b1[1]), (b0[0], -0.3, b0[1]), (b0[0], 0.05, b0[1]), (b1[0], 0.05, b1[1])], STONE, tone=0.6)
            k.face([(a0[0], -0.3, a0[1]), (a1[0], -0.3, a1[1]), (a1[0], 0.0, a1[1]), (a0[0], 0.0, a0[1])], STONE, tone=0.2)
        k.box(0, -0.22, -0.3, wide + 2.6 * frame, 0.5, 0.3, STONE, tone=0.9)


def finial(k, x, y, z, size):
    k.lathe(x, y, [(0.05 * size, z - 0.4 * size), (0.22 * size, z), (0.05 * size, z + 0.25 * size), (0.0, z + 2.1 * size)], 5, ROOF)


def spire(k, x, y, z, r, h, sides=12):
    k.lathe(x, y, [(r * 0.92, z - 0.5), (r * 1.16, z), (r * 0.80, z + h * 0.16), (r * 0.42, z + h * 0.50), (r * 0.14, z + h * 0.85), (0.09, z + h)], sides, ROOF)
    finial(k, x, y, z + h, max(0.6, r * 0.22))


def tiered_spire(k, x, y, z, r, h, sides=12):
    """The great tower's telescoping top: each stage is narrower, with a lip between."""
    stages = ((1.0, 0.62, 0.0, 0.26), (0.66, 0.40, 0.26, 0.52), (0.42, 0.10, 0.52, 0.90))
    for wide, thin, a, b in stages:
        k.lathe(x, y, [(r * wide * 0.9, z + h * a - 0.4), (r * wide * 1.14, z + h * a + 0.2), (r * wide * 1.02, z + h * a + h * 0.03),
                       (r * thin, z + h * b)], sides, ROOF)
        if wide > 0.5:
            for i in range(6):
                a0 = TAU * (i + 0.5) / 6
                needle(k, x + math.cos(a0) * r * wide * 0.98, y + math.sin(a0) * r * wide * 0.98, z + h * a + 0.4, r * 0.09, h * 0.15)
    k.lathe(x, y, [(r * 0.10, z + h * 0.88), (0.06, z + h * 1.0)], 6, ROOF)
    finial(k, x, y, z + h * 0.93, 1.3)


def needle(k, x, y, z, w, h):
    """A pinnacle: slim post with its own little spire."""
    k.lathe(x, y, [(w, z), (w, z + h * 0.42), (w * 1.35, z + h * 0.45), (w * 1.2, z + h * 0.52), (0.03, z + h)], 4,
            [STONE, STONE, STONE, ROOF], phase=TAU / 8)


def merlons(k, x, y, r, z, count, wide, deep, tall, phase=0.0):
    for i in range(count):
        a = phase + TAU * i / count
        with k.at(x + math.cos(a) * r, y + math.sin(a) * r, z, math.degrees(a) + 90):
            k.box(0, 0, 0, wide, deep, tall, STONE, skip="b", cell=9)


def tower(k, x, y, r, top, spire_h, base=0.0, sides=16, tiers=False, needles=8, bands=(), windows=(), foot=1.16):
    """Round tower with a flared, battlemented crown and a spire rising from inside it."""
    crown = r * 1.24
    lip = r * 0.34
    prof = [(r * foot, base), (r * (1 + (foot - 1) * 0.5), base + 2.5), (r, base + 6)]
    z, span = base + 6, top - lip * 3 - (base + 6)
    for i in range(1, max(2, int(span / 9)) + 1):
        prof.append((r, z + span * i / max(2, int(span / 9))))
    prof += [(r * 1.05, top - lip * 2.3), (r * 1.09, top - lip * 1.9), (crown, top - lip * 0.7), (crown, top + lip * 0.45)]
    k.lathe(x, y, prof, sides, STONE)
    inner = crown - max(0.55, r * 0.10)
    k.lathe(x, y, [(crown, top + lip * 0.45), (inner, top + lip * 0.45)], sides, STONE)
    k.lathe(x, y, [(inner, top + lip * 0.45), (inner, top - lip * 0.35), (0.0, top - lip * 0.35)], sides, STONE)
    for b in bands:
        k.lathe(x, y, [(r * 0.99, b - 0.5), (r * 1.055, b - 0.2), (r * 1.055, b + 0.35), (r * 0.99, b + 0.7)], sides, STONE, tone=0.9)
    count = max(8, int(TAU * crown / 3.1))
    wide = TAU * crown / count * 0.56
    merlons(k, x, y, (crown + inner) / 2, top + lip * 0.45, count, wide, crown - inner + 0.1, wide * 1.25)
    for i in range(needles):
        a = TAU * (i + 0.5) / needles
        needle(k, x + math.cos(a) * crown * 0.98, y + math.sin(a) * crown * 0.98, top - lip * 0.4, r * 0.085 + 0.12, r * 0.95 + 1.5)
    # Corbels under the crown give it teeth when seen from below.
    for i in range(count):
        a = TAU * (i + 0.5) / count
        with k.at(x + math.cos(a) * r * 1.09, y + math.sin(a) * r * 1.09, top - lip * 2.1, math.degrees(a) + 90):
            k.box(0, 0, 0, wide * 0.6, r * 0.16, lip * 1.2, STONE, skip="b", cell=9, tone=0.75)
    drum = r * 0.70
    if spire_h > 0:
        rise = r * 0.55
        k.lathe(x, y, [(drum, top - lip * 0.4), (drum, top + rise)], sides, STONE)
        for i in range(4):
            a = TAU * (i + 0.5) / 4 + 0.3
            lancet(k, x + math.cos(a) * drum * 0.985, y + math.sin(a) * drum * 0.985, top + rise * 0.15, math.degrees(a), drum * 0.26, rise * 0.72, False, 0.12)
        (tiered_spire if tiers else spire)(k, x, y, top + rise, drum * 1.02, spire_h, 12)
    for deg, z, w, h, lit in windows:
        a = math.radians(deg)
        flat = math.cos(math.pi / sides)
        lancet(k, x + math.cos(a) * r * flat, y + math.sin(a) * r * flat, z, deg, w, h, lit)


def rampart(k, a, b, z, height, thick, walk=True):
    """Wall from a to b with battlements on its outer (right-hand) edge."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    with k.at((ax + bx) / 2, (ay + by) / 2, z, math.degrees(math.atan2(by - ay, bx - ax))):
        k.box(0, 0, 0, length, thick, height, STONE, skip="b", cell=4)
        k.box(0, -thick / 2 - 0.22, 0, length, 0.9, 2.2, STONE, skip="bn", cell=5, tone=0.35)
        k.box(0, -thick / 2 - 0.12, height - 1.6, length, 0.5, 0.6, STONE, skip="n", cell=9, tone=0.9)
        n = max(2, int(length / 2.7))
        for i in range(n):
            k.box(-length / 2 + (i + 0.5) * length / n, -thick / 2 + 0.35, height, length / n * 0.58, 0.8, 1.9, STONE, skip="b", cell=9)
        if walk:
            k.box(0, thick / 2 - 0.2, height, length, 0.35, 0.8, STONE, skip="b", cell=9)
        for i in range(max(1, int(length / 9))):
            q = -length / 2 + (i + 0.5) * length / max(1, int(length / 9))
            k.box(q, -thick / 2 - 0.55, 0, 1.5, 1.4, height * 0.72, STONE, skip="bn", cell=5)
            k.face([(q - 0.75, -thick / 2 - 1.25, height * 0.72), (q + 0.75, -thick / 2 - 1.25, height * 0.72),
                    (q + 0.75, -thick / 2, height * 0.72 + 1.9), (q - 0.75, -thick / 2, height * 0.72 + 1.9)], ROOF)


def hall(k, x, y, w, d, height, roof, turn=0.0, battlements=True):
    """Tall block with buttresses, lancets and a steep roof rising behind battlements."""
    with k.at(x, y, 0, turn):
        k.box(0, 0, 0, w, d, height, STONE, skip="b", cell=4)
        k.box(0, 0, height, w + 1.0, d + 1.0, 0.9, STONE, cell=9, tone=0.85)
        top = height + 0.9
        if battlements:
            for side, span, off in (("s", w, d), ("n", w, d), ("e", d, w), ("w", d, w)):
                n = max(2, int(span / 2.8))
                for i in range(n):
                    q = -span / 2 + (i + 0.5) * span / n
                    px, py = {"s": (q, -off / 2), "n": (q, off / 2), "e": (off / 2, q), "w": (-off / 2, q)}[side]
                    wide = span / n * 0.58
                    k.box(px, py, top, wide if side in "sn" else 0.8, wide if side in "ew" else 0.8, 1.9, STONE, skip="b", cell=9)
        if roof > 0:
            iw, idp = w / 2 - 1.6, d / 2 - 1.6
            k.panel((-iw, -idp, top), (iw, -idp, top), (iw * 0.82, 0, top + roof), (-iw * 0.82, 0, top + roof), ROOF, 5)
            k.panel((iw, idp, top), (-iw, idp, top), (-iw * 0.82, 0, top + roof), (iw * 0.82, 0, top + roof), ROOF, 5)
            k.face([(iw, -idp, top), (iw, idp, top), (iw * 0.82, 0, top + roof)], ROOF)
            k.face([(-iw, idp, top), (-iw, -idp, top), (-iw * 0.82, 0, top + roof)], ROOF)


def buttress(k, x, y, deg, reach, wide, height, pin=5.0):
    with k.at(x, y, 0, deg + 90):
        for r, h0, h1 in ((reach, 0, height * 0.45), (reach * 0.66, height * 0.45, height * 0.78), (reach * 0.36, height * 0.78, height)):
            k.box(0, -r / 2, h0, wide, r, h1 - h0, STONE, skip="bn", cell=5)
            k.face([(-wide / 2, -r, h1), (wide / 2, -r, h1), (wide / 2, 0, h1 + r * 1.1), (-wide / 2, 0, h1 + r * 1.1)], ROOF)
        if pin:
            needle(k, 0, -reach * 0.2, height * 0.98, wide * 0.36, pin)


def arch_gate(k, x, y, wide, tall, deep, height, block):
    """Gatehouse block with a real pointed passage through it, running north-south."""
    w, half = wide / 2, block / 2
    curve = [(w, tall * 0.60), (w * 0.86, tall * 0.76), (w * 0.52, tall * 0.91), (0, tall), (-w * 0.52, tall * 0.91), (-w * 0.86, tall * 0.76), (-w, tall * 0.60)]
    y0, y1 = y - deep / 2, y + deep / 2
    for yy, flip in ((y0, False), (y1, True)):
        def f(pts):
            pts = [(x + a, yy, b) for a, b in pts]
            k.face(pts[::-1] if flip else pts, STONE, tone=0.45)
        f([(-half, 0), (-w, 0), (-w, tall * 0.6), (-half, tall * 0.6)])
        f([(w, 0), (half, 0), (half, tall * 0.6), (w, tall * 0.6)])
        for i in range(len(curve) - 1):
            a, b = curve[i], curve[i + 1]
            f([(a[0], a[1]), (a[0] if i else half, height if i else a[1]), (b[0], height), b] if i else
              [(w, a[1]), (half, a[1]), (half, height), (b[0], height), b])
        f([curve[-1], (curve[-1][0], height), (-half, height), (-half, tall * 0.6)])
        rim = [(w, 0)] + curve + [(-w, 0)]
        out = yy + (0.45 if flip else -0.45)
        for i in range(len(rim) - 1):
            a, b = rim[i], rim[i + 1]
            grow = lambda p: (p[0] * 1.17, p[1] * 1.07)
            ga, gb = grow(a), grow(b)
            q = [(x + a[0], out, a[1]), (x + ga[0], out, ga[1]), (x + gb[0], out, gb[1]), (x + b[0], out, b[1])]
            k.face(q[::-1] if flip else q, STONE, tone=0.95)
            q = [(x + ga[0], out, ga[1]), (x + ga[0], yy, ga[1]), (x + gb[0], yy, gb[1]), (x + gb[0], out, gb[1])]
            k.face(q[::-1] if flip else q, STONE, tone=0.7)
    rim = [(w, 0)] + curve + [(-w, 0)]
    for i in range(len(rim) - 1):
        a, b = rim[i], rim[i + 1]
        k.panel((x + a[0], y1 + 0.45, a[1]), (x + a[0], y0 - 0.45, a[1]), (x + b[0], y0 - 0.45, b[1]), (x + b[0], y1 + 0.45, b[1]), STONE, 3)
    k.panel((x - half, y1, 0), (x - half, y0, 0), (x - half, y0, height), (x - half, y1, height), STONE)
    k.panel((x + half, y0, 0), (x + half, y1, 0), (x + half, y1, height), (x + half, y0, height), STONE)
    k.panel((x - half, y0, height), (x + half, y0, height), (x + half, y1, height), (x - half, y1, height), STONE)
    # Raised portcullis: just its iron teeth, well overhead.
    for i in range(7):
        q = x - w * 0.78 + i * w * 1.56 / 6
        k.beam((q, y0 + 1.6, tall * 0.62), (q, y0 + 1.6, tall * 0.97), 0.16, 0.16, "iron")
        k.lathe(q, y0 + 1.6, [(0.0, tall * 0.56), (0.14, tall * 0.62)], 4, "iron")
    k.beam((x - w * 0.95, y0 + 1.6, tall * 0.66), (x + w * 0.95, y0 + 1.6, tall * 0.66), 0.16, 0.16, "iron")


def castle():
    fresh_scene()
    k = Kit("Castle", 4)

    # Outer ring. Corners run anticlockwise from just east of the gate.
    ring = [(11.5, -50.0), (33, -43), (49, -21), (51, 8), (38, 34), (12, 48), (-17, 47), (-41, 31), (-52, 5), (-47, -23), (-31, -43), (-11.5, -50.0)]
    for a, b in zip(ring[:-1], ring[1:]):
        rampart(k, a, b, 0, 16.0, 3.6)
    corners = [(1, 5.0, 25, 17), (2, 4.2, 33, 20), (3, 5.4, 24, 15), (4, 4.4, 30, 17), (5, 5.2, 23, 14), (6, 4.4, 28, 16),
               (7, 5.6, 25, 16), (8, 4.3, 31, 18), (9, 5.2, 24, 15), (10, 4.4, 29, 19)]
    for i, r, top, sp in corners:
        x, y = ring[i]
        out = math.degrees(math.atan2(y, x))
        tower(k, x, y, r, top, sp, sides=12, needles=0, bands=(14.5,), windows=[(out, 9, 0.7, 3.0, False), (270 if y < 20 else out, 17.5, 0.8, 3.0, i in (1, 2, 9, 10))])

    # Gatehouse.
    arch_gate(k, 0, -50, 7.4, 10.5, 9.0, 25.0, 13.0)
    for s in (-1, 1):
        tower(k, s * 9.6, -51.5, 5.2, 31, 19, sides=14, needles=6, bands=(13, 22),
              windows=[(270, 15, 0.8, 3.4, True), (270, 24, 0.7, 2.6, False), (270 + s * 45, 7, 0.6, 2.4, False)])
    for i, q in enumerate((-3.2, 0, 3.2)):
        lancet(k, q, -54.5, 14.4, 270, 1.3, 5.4, i == 1)
    for i in range(5):
        k.box(-4.4 + i * 2.2, -54.2, 25.0, 1.25, 0.8, 1.9, STONE, skip="b", cell=9)

    # The keep: a broad block, a taller front bay with the great door, and side wings.
    hall(k, 2, 12, 46, 34, 44, 17)
    hall(k, 2, -9, 24, 16, 52, 15)
    hall(k, -30, 14, 22, 26, 27, 15)
    hall(k, 32, 16, 18, 24, 31, 14)
    for q in (-20, -13, 17, 24):
        buttress(k, q, -5, 270, 3.6, 2.0, 40)
    for q in (-9.4, -4.6, 8.6, 13.4):
        buttress(k, q, -17, 270, 3.0, 1.5, 47, 7)
    for q in (3, 13, 23):
        buttress(k, 25, q, 0, 3.4, 2.0, 38)
        buttress(k, -21, q, 180, 3.4, 2.0, 38)
    for q in (-16.5, 20.5):
        lancet(k, q, -5, 12, 270, 1.9, 11, False)
        lancet(k, q, -5, 28, 270, 1.9, 9, q > 0)
    # Great door, with a rose window over it.
    lancet(k, 2, -17, 0.0, 270, 6.2, 12.5, False, 0.9)
    for s in (-1, 1):
        with k.at(2, -17.12, 0):
            k.face([(s * 0.05, -0.05, 0) if s > 0 else (-2.95, -0.05, 0), (2.95, -0.05, 0) if s > 0 else (-0.05, -0.05, 0),
                    (2.95, -0.05, 8.2) if s > 0 else (-0.05, -0.05, 11.6), (0.05, -0.05, 11.6) if s > 0 else (-2.95, -0.05, 8.2)], "door")
    for i in range(12):
        a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
        ring_pt = lambda a, r, d: (2 + math.cos(a) * r, -17 - d, 22.5 + math.sin(a) * r)
        k.face([ring_pt(a0, 0.6, 0.06), ring_pt(a0, 3.0, 0.06), ring_pt(a1, 3.0, 0.06), ring_pt(a1, 0.6, 0.06)], LIT if i % 3 else DARK)
        k.face([ring_pt(a0, 3.0, 0.4), ring_pt(a0, 3.7, 0.4), ring_pt(a1, 3.7, 0.4), ring_pt(a1, 3.0, 0.4)], STONE, tone=0.9)
        k.face([ring_pt(a0, 3.7, 0.4), ring_pt(a0, 3.7, 0.0), ring_pt(a1, 3.7, 0.0), ring_pt(a1, 3.7, 0.4)], STONE, tone=0.5)
        k.beam(ring_pt(a0, 0.5, 0.2), ring_pt(a0, 3.1, 0.2), 0.22, 0.3, STONE, up=(0, 1, 0), tone=0.8)
    for q in (-1.5, 2, 5.5):
        lancet(k, q, -17, 31, 270, 1.5, 12.5, q == 2)

    # The three towers that make the skyline, and the thin turrets between them.
    tower(k, 0, 10, 11.0, 122, 44, sides=20, tiers=True, needles=8, bands=(48, 74, 100),
          windows=[(262, 86, 2.0, 7.5, True), (285, 62, 1.7, 6.5, False), (240, 104, 1.7, 6.0, False), (300, 92, 1.6, 6.0, False),
                   (95, 80, 1.8, 7, True), (180, 70, 1.7, 6.5, False), (10, 96, 1.7, 6.5, True)], foot=1.10)
    tower(k, 25, 4, 7.0, 82, 31, sides=16, needles=8, bands=(46, 64),
          windows=[(268, 70, 1.4, 5.0, False), (250, 54, 1.4, 5.0, True), (0, 60, 1.4, 5, False)], foot=1.10)
    tower(k, -23, 1, 5.8, 61, 27, sides=14, needles=6, bands=(34, 48),
          windows=[(272, 52, 1.2, 4.4, True), (255, 38, 1.2, 4.4, False), (180, 44, 1.2, 4.4, False)], foot=1.10)
    for x, y, r, top, sp, lit in ((-10.5, -15.5, 2.3, 58, 14, False), (14.5, -15.5, 2.3, 60, 15, True), (13, 25, 3.2, 66, 18, False),
                                  (-14, 27, 3.0, 58, 17, False), (-38, 3, 2.7, 37, 14, True), (-27, 2.5, 2.0, 40, 13, False),
                                  (40, 5, 2.6, 42, 15, False), (-40, 25, 2.6, 34, 13, False)):
        tower(k, x, y, r, top, sp, sides=10, needles=0, bands=(top * 0.72,), windows=[(270, top - r * 2.4 - 3, 0.7, 2.6, lit)], foot=1.05)

    # Iron baskets either side of the gate and the great door. The game lights them.
    for x, y in ((-6.2, -58.5), (6.2, -58.5), (-5.2, -23.5), (9.2, -23.5)):
        k.lathe(x, y, [(0.42, 0), (0.12, 0.25), (0.10, 1.5), (0.55, 1.75), (0.72, 2.3), (0.62, 2.3), (0.0, 1.85)], 8, "iron")

    thing = k.build(reach=9.0, rays=14, smooth=32)
    export("castle", [thing], solid=[thing])


castle()
