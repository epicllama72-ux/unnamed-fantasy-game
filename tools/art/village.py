"""Cottages, barn, ruined abbey, bridge and farm props. Run with model names to build only those."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import TAU, Kit, export, fresh_scene  # noqa: E402

PLASTER, TIMBER, TILE, STONE = "plaster", "timber", "roof_tile", "fieldstone"


def window(k, x, y, z, facing, w, h, lit, shutters=True):
    with k.at(x, y, z, facing + 90):
        k.face([(-w / 2, -0.02, 0), (w / 2, -0.02, 0), (w / 2, -0.02, h), (-w / 2, -0.02, h)], "window_lit" if lit else "window_dark")
        t = 0.11
        k.box(0, -0.06, -t, w + 2 * t + 0.1, 0.20, t, TIMBER, cell=9)
        k.box(0, -0.05, h, w + 2 * t, 0.15, t, TIMBER, cell=9)
        for s in (-1, 1):
            k.box(s * (w / 2 + t / 2), -0.05, 0, t, 0.15, h, TIMBER, cell=9)
        k.box(0, -0.04, 0, 0.06, 0.08, h, TIMBER, cell=9)
        k.box(0, -0.04, h * 0.5 - 0.03, w, 0.08, 0.06, TIMBER, cell=9)
        if shutters:
            for s in (-1, 1):
                k.box(s * (w / 2 + t + w * 0.26), -0.05, -0.02, w * 0.48, 0.07, h + 0.04, "planks", cell=9)


def door(k, x, y, z, facing, w=1.1, h=2.1, mat="door"):
    with k.at(x, y, z, facing + 90):
        k.box(0, -0.03, 0, w, 0.08, h, mat, skip="n", cell=9)
        for s in (-1, 1):
            k.box(s * (w / 2 + 0.09), -0.06, 0, 0.18, 0.2, h, TIMBER, cell=9)
        k.box(0, -0.07, h, w + 0.42, 0.24, 0.2, TIMBER, cell=9)
        k.box(0, -0.55, -0.55, w + 0.5, 0.95, 0.5, STONE, cell=9)
        k.box(w * 0.34, -0.11, h * 0.46, 0.07, 0.07, 0.16, "iron", cell=9)


def roof(k, w, d, z, rise, over, mat=TILE, sag=0.14):
    """Gable roof along x, dipping slightly in the middle like an old one."""
    n = 5
    half, run = w / 2 + over, d / 2 + over
    drop = rise * over / (d / 2)
    thick = 0.16
    pts = []
    for i in range(n + 1):
        t = i / n
        dip = sag * (1 - (2 * t - 1) ** 2)
        pts.append((-half + 2 * half * t, z + rise - dip, z - drop - dip * 0.35))
    slope = math.hypot(run, rise + drop)
    for i in range(n):
        (x0, r0, e0), (x1, r1, e1) = pts[i], pts[i + 1]
        for s in (-1, 1):
            q = [(x0, s * run, e0), (x1, s * run, e1), (x1, 0, r1), (x0, 0, r0)]
            uv = [(x0 * -s, 0), (x1 * -s, 0), (x1 * -s, slope), (x0 * -s, slope)]
            if s > 0:
                q, uv = [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]]
            up = [(a, b, c + thick) for a, b, c in q]
            mids = [tuple((up[m][c] + up[3 - m][c]) / 2 for c in range(3)) for m in (0, 1)]
            muv = [((uv[m][0] + uv[3 - m][0]) / 2, slope / 2) for m in (0, 1)]
            k.face([up[0], up[1], mids[1], mids[0]], mat, [uv[0], uv[1], muv[1], muv[0]], tone=0.4)
            k.face([mids[0], mids[1], up[2], up[3]], mat, [muv[0], muv[1], uv[2], uv[3]], tone=0.55)
            k.face([q[1], q[0], q[3], q[2]], TIMBER, tone=0.2)
            k.face([q[0], q[1], up[1], up[0]], TIMBER, tone=0.5)
        k.beam((x0, 0, r0 + thick), (x1, 0, r1 + thick), 0.26, 0.16, mat, tone=0.9)
    for end in (0, n):
        x, r, e = pts[end]
        for s in (-1, 1):
            k.beam((x, s * (run + 0.02), e + 0.06), (x, 0, r + 0.08), 0.09, 0.30, TIMBER, up=(0, 0, 1), tone=0.6)


def frame_wall(k, a, b, z0, z1, posts, brace=True, rail=True):
    """Timbers laid over a wall that runs from a to b with its outside on the right."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    with k.at(ax, ay, 0, math.degrees(math.atan2(by - ay, bx - ax))):
        w, p = 0.19, 0.05
        y = -p + 0.05
        for z in (z0 + w / 2, z1 - w / 2):
            k.beam((0, y, z), (length, y, z), 0.12, w, TIMBER)
        xs = [w / 2] + [length * (i + 1) / (posts + 1) for i in range(posts)] + [length - w / 2]
        for x in xs:
            k.beam((x, y, z0), (x, y, z1), w, 0.12, TIMBER, up=(0, 1, 0))
        mid = z0 + (z1 - z0) * 0.52
        if rail:
            k.beam((0, y, mid), (length, y, mid), 0.11, 0.15, TIMBER)
        if brace and len(xs) > 2:
            k.beam((xs[0], y, z1 - 0.25), (xs[1], y, mid), 0.14, 0.11, TIMBER, up=(0, 1, 0))
            k.beam((xs[-1], y, z1 - 0.25), (xs[-2], y, mid), 0.14, 0.11, TIMBER, up=(0, 1, 0))


def chimney(k, x, y, z0, z1, w=0.95, d=0.8):
    k.box(x, y, z0, w, d, z1 - z0, STONE, skip="b", cell=1.6)
    k.box(x, y, z1, w + 0.2, d + 0.2, 0.18, STONE, cell=9)
    for s in (-0.2, 0.2):
        k.lathe(x + s, y, [(0.14, z1 + 0.18), (0.11, z1 + 0.55), (0.0, z1 + 0.5)], 6, "roof_tile")


def block(k, w, d, wall, rise, storeys=1, jetty=0.0, base=0.55, over=0.55, timber=True, wall_mat=PLASTER, posts=None, roof_mat=TILE):
    """One rectangular house body with its ridge along x. Returns the height of the eaves."""
    k.box(0, 0, -2.2, w + 0.24, d + 0.24, 2.2 + base, STONE, skip="b", cell=2.0)
    z = base
    ww, dd = w, d
    for s in range(storeys):
        if s:
            ww, dd = ww + 2 * jetty, dd + 2 * jetty
            k.box(0, 0, z - 0.22, ww + 0.06, dd + 0.06, 0.24, TIMBER, cell=9)
        k.box(0, 0, z, ww, dd, wall, wall_mat, skip="tb", cell=1.5)
        if timber:
            n = posts or max(1, round(ww / 2.0) - 1)
            m = max(1, round(dd / 2.2) - 1)
            x, y = ww / 2, dd / 2
            frame_wall(k, (-x, -y), (x, -y), z, z + wall, n)
            frame_wall(k, (x, y), (-x, y), z, z + wall, n)
            frame_wall(k, (x, -y), (x, y), z, z + wall, m)
            frame_wall(k, (-x, y), (-x, -y), z, z + wall, m)
        z += wall
    x, y = ww / 2, dd / 2
    for s in (-1, 1):
        tri = [(s * x, -s * y, z), (s * x, s * y, z), (s * x, 0, z + rise)]
        a, b, c = tri
        m0 = tuple((a[i] + c[i]) / 2 for i in range(3))
        m1 = tuple((b[i] + c[i]) / 2 for i in range(3))
        k.face([a, b, m1, m0], wall_mat)
        k.face([m0, m1, c], wall_mat)
        if timber:
            q = s * (x + 0.02)
            k.beam((q, 0, z), (q, 0, z + rise * 0.94), 0.18, 0.12, TIMBER, up=(1, 0, 0))
            k.beam((q, -y * 0.52, z + rise * 0.46), (q, y * 0.52, z + rise * 0.46), 0.12, 0.17, TIMBER)
            for t in (-1, 1):
                k.beam((q, t * y * 0.9, z + 0.1), (q, t * y * 0.08, z + rise * 0.46), 0.14, 0.11, TIMBER, up=(1, 0, 0))
    roof(k, ww, dd, z, rise, over, roof_mat)
    return z


def dormer(k, x, y, z, lit):
    """Little gabled window poking out of the south slope."""
    with k.at(x, y, z):
        k.box(0, 0.6, 0, 1.35, 1.9, 1.15, PLASTER, skip="bn", cell=9)
        k.face([(-0.675, -0.35, 1.15), (0.675, -0.35, 1.15), (0, -0.35, 1.95)], PLASTER)
        window(k, 0, -0.35, 0.25, 270, 0.65, 0.75, lit, False)
        for s in (-1, 1):
            q = [(s * 0.95, -0.65, 0.95), (s * 0.95, 1.7, 0.95), (0, 1.7, 2.08), (0, -0.65, 2.08)]
            k.face(q if s > 0 else q[::-1], TILE, [(0, 0), (2.3, 0), (2.3, 1.4), (0, 1.4)] if s > 0 else [(0, 1.4), (2.3, 1.4), (2.3, 0), (0, 0)], tone=0.6)
            k.beam((s * 0.95, -0.66, 0.93), (0, -0.66, 2.06), 0.08, 0.2, TIMBER)


def cottage_a(k):
    z = block(k, 7.4, 5.2, 2.35, 3.5)
    door(k, 0.9, -2.6, 0.55, 270)
    window(k, -1.7, -2.6, 1.35, 270, 0.95, 0.9, True)
    window(k, 2.75, -2.6, 1.35, 270, 0.7, 0.9, False, False)
    window(k, 3.7, 0.0, 1.35, 0, 0.8, 0.9, False)
    window(k, -3.7, 0.0, z + 0.6, 180, 0.6, 0.8, True, False)
    window(k, 0.5, 2.6, 1.35, 90, 0.9, 0.9, True)
    chimney(k, -2.4, 0.75, 2.0, z + 4.2)


def cottage_b(k):
    z = block(k, 6.2, 5.0, 2.4, 3.9)
    door(k, -0.9, -2.5, 0.55, 270)
    window(k, 1.45, -2.5, 1.3, 270, 1.0, 0.95, True)
    window(k, 3.1, 0.4, z + 0.55, 0, 0.7, 0.85, True, False)
    window(k, -3.1, 0.2, 1.3, 180, 0.8, 0.9, False)
    window(k, 0.0, 2.5, 1.3, 90, 0.9, 0.9, False)
    chimney(k, 3.35, -0.95, -1.0, z + 4.6, 1.1, 1.3)
    # Lean-to for firewood.
    with k.at(-4.2, 0.4):
        for sy in (-1.5, 1.5):
            k.beam((-0.9, sy, -1.0), (-0.9, sy, 1.75), 0.16, 0.16, TIMBER, up=(0, 1, 0))
        q = [(-1.25, -1.9, 1.7), (1.0, -1.9, 2.75), (1.0, 1.9, 2.75), (-1.25, 1.9, 1.7)]
        k.face(q, TILE, [(0, 0), (0, 2.5), (3.8, 2.5), (3.8, 0)], tone=0.35)
        k.face(q[::-1], TIMBER)
        for row in range(4):
            for i in range(9 - row):
                yy = -1.35 + i * 0.32 + row * 0.16
                k.beam((-0.55, yy, 0.12 + row * 0.27), (0.75, yy, 0.12 + row * 0.27), 0.27, 0.26, "planks")


def cottage_c(k):
    z = block(k, 8.4, 5.4, 2.4, 3.7)
    with k.at(1.9, -2.9, 0, 90):
        block(k, 4.0, 3.6, 2.4, 2.9, posts=1)
    door(k, -0.9, -2.7, 0.55, 270)
    window(k, -2.8, -2.7, 1.3, 270, 0.95, 0.9, True)
    window(k, 1.9, -4.9, 1.3, 270, 1.0, 0.95, True)
    window(k, 1.9, -4.9, z + 0.3, 270, 0.55, 0.7, False, False)
    window(k, 4.2, 0.6, 1.3, 0, 0.8, 0.9, True)
    window(k, -4.2, 0.0, z + 0.5, 180, 0.6, 0.8, False, False)
    window(k, -1.0, 2.7, 1.3, 90, 0.9, 0.9, False)
    chimney(k, -3.0, 0.9, 2.0, z + 4.5)


def house_a(k):
    z = block(k, 7.2, 5.4, 2.45, 4.1, storeys=2, jetty=0.32)
    door(k, 1.5, -2.7, 0.55, 270)
    window(k, -1.4, -2.7, 1.35, 270, 1.2, 0.95, True)
    for q, lit in ((-2.2, False), (0.0, True), (2.2, True)):
        window(k, q, -3.02, 3.75, 270, 0.75, 0.95, lit, False)
    window(k, 3.92, 0.0, 3.75, 0, 0.8, 0.95, True, False)
    window(k, 3.92, 0.55, z + 0.7, 0, 0.55, 0.8, False, False)
    window(k, -3.92, 0.0, 3.75, 180, 0.8, 0.95, False, False)
    window(k, -3.6, 0.5, 1.35, 180, 0.8, 0.9, True)
    window(k, 0.0, 3.02, 3.75, 90, 0.9, 0.95, True, False)
    window(k, 0.6, 2.7, 1.35, 90, 0.9, 0.9, False)
    chimney(k, -2.6, 1.0, 5.0, z + 4.9)


def house_b(k):
    z = block(k, 9.2, 6.0, 2.5, 4.4, storeys=2, jetty=0.28)
    door(k, -0.4, -3.0, 0.55, 270, 1.25, 2.15)
    for q, lit in ((-3.0, True), (2.4, False)):
        window(k, q, -3.0, 1.35, 270, 1.1, 0.95, lit)
    for q, lit in ((-3.3, False), (-1.1, True), (1.1, False), (3.3, True)):
        window(k, q, -3.28, 3.8, 270, 0.75, 0.95, lit, False)
    dormer(k, -1.9, -2.35, z + 0.9, True)
    dormer(k, 1.9, -2.35, z + 0.9, False)
    window(k, 4.88, 0.0, 3.8, 0, 0.8, 0.95, True, False)
    window(k, -4.88, 0.0, 3.8, 180, 0.8, 0.95, True, False)
    window(k, 1.0, 3.28, 3.8, 90, 0.8, 0.95, False, False)
    chimney(k, 3.4, 0.9, 5.2, z + 5.1)
    chimney(k, -3.6, -0.8, 5.2, z + 4.9)


def farmhouse(k):
    z = block(k, 13.5, 6.4, 2.7, 5.0, storeys=1)
    with k.at(4.2, -4.0, 0, 90):
        zw = block(k, 7.6, 5.4, 2.7, 4.3, storeys=1, posts=2)
    door(k, -1.0, -3.2, 0.55, 270, 1.25, 2.2)
    for q, lit in ((-5.2, True), (-3.1, True)):
        window(k, q, -3.2, 1.4, 270, 1.0, 1.0, lit)
    dormer(k, -3.8, -2.45, z + 1.0, True)
    dormer(k, -0.8, -2.45, z + 1.0, False)
    window(k, 4.2, -7.8, 1.4, 270, 1.15, 1.0, True)
    window(k, 4.2, -7.8, zw + 0.7, 270, 0.75, 0.95, True, False)
    window(k, 6.9, -4.5, 1.4, 0, 0.9, 1.0, False)
    window(k, 6.75, 0.4, z + 0.9, 0, 0.75, 0.95, True, False)
    window(k, -6.75, 0.0, 1.4, 180, 0.9, 1.0, True)
    window(k, -6.75, 0.4, z + 0.9, 180, 0.75, 0.95, False, False)
    window(k, 0.0, 3.2, 1.4, 90, 1.0, 1.0, True)
    chimney(k, -5.6, 1.1, 2.6, z + 6.0, 1.15, 0.95)
    chimney(k, 1.6, 0.9, 2.6, z + 6.1, 1.15, 0.95)


def barn(k):
    z = block(k, 12.0, 7.6, 3.5, 4.8, timber=False, wall_mat="planks", over=0.7)
    for x in (-6, -3, 3, 6):
        for y in (-3.85, 3.85):
            k.beam((x, y, 0.3), (x, y, 4.05), 0.26, 0.2, TIMBER, up=(0, 1, 0))
    for y in (-3.85, 3.85):
        k.beam((-6, y, 4.0), (6, y, 4.0), 0.2, 0.26, TIMBER)
    for s in (-1, 1):
        k.box(s * 1.15, -3.9, 0.1, 2.2, 0.14, 3.3, "planks", cell=9)
        k.beam((s * 0.15, -4.0, 0.4), (s * 2.15, -4.0, 3.1), 0.2, 0.09, TIMBER, up=(0, 1, 0))
        k.beam((s * 0.1, -4.0, 3.15), (s * 2.2, -4.0, 3.15), 0.09, 0.22, TIMBER)
        k.beam((s * 0.1, -4.0, 0.45), (s * 2.2, -4.0, 0.45), 0.09, 0.22, TIMBER)
    k.box(0, -3.92, 3.4, 5.0, 0.24, 0.3, TIMBER, cell=9)
    k.face([(6.04, -0.8, z + 0.3), (6.04, 0.8, z + 0.3), (6.04, 0.8, z + 2.1), (6.04, -0.8, z + 2.1)], "window_dark")
    k.beam((6.0, 0, z + 2.9), (7.5, 0, z + 2.9), 0.16, 0.18, TIMBER)


def arcade(k, bays, bay, height, thick, sill, tall, heights, mat):
    """Wall along +x with a pointed opening in each bay. `heights` lets it crumble."""
    for i in range(bays):
        x0, x1 = i * bay, (i + 1) * bay
        mid, w = (x0 + x1) / 2, bay * 0.27
        h0, h1 = heights[i], heights[i + 1]
        curve = [(w, tall * 0.60), (w * 0.84, tall * 0.77), (w * 0.5, tall * 0.92), (0, tall), (-w * 0.5, tall * 0.92), (-w * 0.84, tall * 0.77), (-w, tall * 0.60)]
        curve = [(mid + a, sill + b) for a, b in curve]
        broken = min(h0, h1) < sill + tall + 0.5
        for y, flip in ((-thick / 2, False), (thick / 2, True)):
            def f(pts):
                q = [(a, y, b) for a, b in pts]
                k.face(q[::-1] if flip else q, mat)
            low = sill + tall * 0.6
            f([(x0, 0), (x1, 0), (x1, sill), (x0, sill)])
            if broken:
                f([(x0, sill), (mid - w, sill), (mid - w, min(low, h0)), (x0, h0)])
                f([(mid + w, sill), (x1, sill), (x1, h1), (mid + w, min(low, h1))])
                continue
            f([(x0, sill), (mid - w, sill), (mid - w, low), (x0, low)])
            f([(mid + w, sill), (x1, sill), (x1, low), (mid + w, low)])
            top = lambda x: h0 + (h1 - h0) * (x - x0) / (x1 - x0)
            f([(mid + w, low), (x1, low), (x1, h1), (curve[1][0], top(curve[1][0])), curve[1]])
            for a, b in zip(curve[1:5], curve[2:6]):
                f([a, (a[0], top(a[0])), (b[0], top(b[0])), b])
            f([(x0, low), (mid - w, low), curve[5], (curve[5][0], top(curve[5][0])), (x0, h0)])
        t = thick / 2
        jamb = [(mid + w, sill)] + curve + [(mid - w, sill)]
        if broken:
            for x, top, s in ((mid - w, min(sill + tall * 0.6, h0), -1), (mid + w, min(sill + tall * 0.6, h1), 1)):
                q = [(x, -t, sill), (x, t, sill), (x, t, top), (x, -t, top)]
                k.face(q if s < 0 else q[::-1], mat)
            k.face([(mid - w, -t, min(sill + tall * 0.6, h0)), (mid - w, t, min(sill + tall * 0.6, h0)), (x0, t, h0), (x0, -t, h0)], mat)
            k.face([(mid + w, t, min(sill + tall * 0.6, h1)), (mid + w, -t, min(sill + tall * 0.6, h1)), (x1, -t, h1), (x1, t, h1)], mat)
        else:
            for a, b in zip(jamb[:-1], jamb[1:]):
                k.face([(a[0], t, a[1]), (a[0], -t, a[1]), (b[0], -t, b[1]), (b[0], t, b[1])], mat)
            k.face([(x0, -t, h0), (x1, -t, h1), (x1, t, h1), (x0, t, h0)], mat)
        k.face([(mid - w, -t, sill), (mid + w, -t, sill), (mid + w, t, sill), (mid - w, t, sill)], mat)
    for i in range(bays + 1):
        if heights[i] > 3:
            k.box(i * bay, -thick / 2 - 0.35, 0, 0.85, 0.75, min(heights[i] * 0.82, 6.4), mat, skip="bn", cell=2.2)
    for x, h, s in ((0, heights[0], -1), (bays * bay, heights[-1], 1)):
        q = [(x, -thick / 2, 0), (x, thick / 2, 0), (x, thick / 2, h), (x, -thick / 2, h)]
        k.panel(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), mat)


def abbey(k):
    """Roofless nave and a tall bell tower in pale stone, with a small house still kept up."""
    P = "pale_stone"
    with k.at(-9, -4.2):
        k.box(9, 0, -2.5, 20, 1.1, 2.5, P, cell=3)
        arcade(k, 5, 4.0, 8, 0.9, 1.3, 5.2, [8.2, 8.0, 7.9, 6.2, 3.4, 1.5], P)
    with k.at(11, 4.2, 0, 180):
        k.box(11, 0, -2.5, 20, 1.1, 2.5, P, cell=3)
        arcade(k, 5, 4.0, 8, 0.9, 1.3, 5.2, [2.2, 4.6, 7.8, 8.1, 8.0, 8.2], P)
    with k.at(11, -4.2, 0, 90):
        k.box(4.2, 0, -2.5, 9.4, 1.1, 2.5, P, cell=3)
        arcade(k, 1, 8.4, 10, 0.9, 1.2, 7.4, [1.6, 5.4], P)
    # Tower: solid base, long belfry openings, four horned corners.
    with k.at(-11.5, 0):
        k.box(0, 0, -2.5, 7.2, 7.2, 5.0, P, skip="b", cell=2.4)
        k.box(0, 0, 2.5, 6.2, 6.2, 8.5, P, skip="b", cell=2.4)
        k.box(0, 0, 11.0, 6.7, 6.7, 0.5, P, cell=9, tone=0.9)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box(sx * 2.5, sy * 2.5, 11.5, 1.2, 1.2, 8.2, P, skip="b", cell=2.4)
                k.lathe(sx * 2.5, sy * 2.5, [(0.95, 19.7), (0.95, 20.4), (0.5, 21.2), (0.05, 24.2)], 4, P, phase=TAU / 8)
                k.box(sx * 3.3, sy * 3.3, -1, 1.2, 1.2, 10.0, P, skip="b", cell=2.4)
        for turn in (0, 90, 180, 270):
            with k.at(0, 0, 0, turn):
                k.box(0, -2.6, 11.5, 0.5, 0.7, 6.0, P, skip="b", cell=2.4)
                for s in (-1, 1):
                    x = s * 1.07
                    for y, flip in ((-2.95, False), (-2.25, True)):
                        q = [(x - 0.84, y, 15.9), (x, y, 17.4), (x + 0.84, y, 15.9), (x + 0.84, y, 19.0), (x - 0.84, y, 19.0)]
                        k.face(q if not flip else q[::-1], P)
                    k.face([(x - 0.84, -2.25, 15.9), (x, -2.25, 17.4), (x, -2.95, 17.4), (x - 0.84, -2.95, 15.9)], P, tone=0.1)
                    k.face([(x, -2.25, 17.4), (x + 0.84, -2.25, 15.9), (x + 0.84, -2.95, 15.9), (x, -2.95, 17.4)], P, tone=0.1)
                k.box(0, -2.6, 19.0, 4.0, 0.7, 0.9, P, cell=9, tone=0.8)
                for z in (4.6, 8.0):
                    k.face([(-0.32, -3.12, z), (0.32, -3.12, z), (0.32, -3.12, z + 1.5), (0, -3.12, z + 2.0), (-0.32, -3.12, z + 1.5)], "window_dark")
        door(k, 0, -3.6, 0.0, 270, 1.5, 2.6)
        k.box(0, 0, 19.2, 4.4, 4.4, 0.25, "planks", cell=9)
        k.lathe(0, 0, [(1.15, 13.6), (0.95, 14.0), (0.6, 15.2), (0.42, 15.6), (0.0, 15.75)], 10, "bronze")
        k.beam((0, 0, 15.7), (0, 0, 19.2), 0.1, 0.1, TIMBER, up=(0, 1, 0))
    with k.at(-20.5, 1.0):
        z = block(k, 8.0, 5.6, 2.6, 4.2, wall_mat=P, timber=False)
        door(k, 1.0, -2.8, 0.55, 270)
        window(k, -1.8, -2.8, 1.4, 270, 0.9, 1.0, True)
        window(k, -4.0, 0.0, z + 0.7, 180, 0.7, 0.9, True, False)
        chimney(k, 2.6, 0.9, 3.0, z + 5.0)
    # Fallen blocks.
    for i in range(26):
        x, y = k.rng.uniform(1, 14), k.rng.uniform(-8.5, 7.5)
        s = k.rng.uniform(0.35, 0.95)
        with k.at(x, y, -0.1, k.rng.uniform(0, 90)):
            k.box(0, 0, 0, s * 1.5, s, s * 0.75, P, skip="b", cell=9)


def bridge(k):
    """Two arched stone faces with parapets. The road itself is the ground between them."""
    length, inner, thick = 15.0, 2.75, 0.55
    crown = lambda x: 0.42 * (1 - (2 * x / length) ** 2)
    n = 10
    for s in (-1, 1):
        y = s * (inner + thick / 2)
        w, spring, rise = 2.7, -2.9, 2.35
        ring = [(math.cos(math.pi * i / 10) * w, spring + math.sin(math.pi * i / 10) * rise) for i in range(11)]
        xs = [-length / 2 + length * i / n for i in range(n + 1)]
        for face, flip in ((y + s * thick / 2, s > 0), (y - s * thick / 2, s < 0)):
            def f(pts, tone=None):
                q = [(a, face, b) for a, b in pts]
                k.face(q[::-1] if flip else q, STONE, tone=tone)
            f([(-length / 2, -4.6), (-w, -4.6), (-w, spring), (-length / 2, spring)])
            f([(w, -4.6), (length / 2, -4.6), (length / 2, spring), (w, spring)])
            f([(w, spring), (length / 2, spring), (length / 2, 0.9 + crown(length / 2)), (w, 0.9 + crown(w))])
            f([(-length / 2, spring), (-w, spring), (-w, 0.9 + crown(w)), (-length / 2, 0.9 + crown(length / 2))])
            for a, b in zip(ring[:-1], ring[1:]):
                f([a, (a[0], 0.9 + crown(a[0])), (b[0], 0.9 + crown(b[0])), b])
        out = y + s * (thick / 2 + 0.12)
        for a, b in zip(ring[:-1], ring[1:]):
            g = lambda p: (p[0] * 1.17, spring + (p[1] - spring) * 1.17)
            q = [(a[0], out, a[1]), (g(a)[0], out, g(a)[1]), (g(b)[0], out, g(b)[1]), (b[0], out, b[1])]
            k.face(q[::-1] if s > 0 else q, STONE)
            q = [(a[0], y - s * 0.6, a[1]), (a[0], out, a[1]), (b[0], out, b[1]), (b[0], y - s * 0.6, b[1])]
            k.face(q[::-1] if s < 0 else q, STONE, tone=0.1)
        k.face([(w, y - s * 0.62, -4.6), (w, y - s * 0.62, spring + rise), (-w, y - s * 0.62, spring + rise), (-w, y - s * 0.62, -4.6)][::(1 if s < 0 else -1)], "window_dark")
        for a, b in zip(xs[:-1], xs[1:]):
            k.beam((a, y, 0.98 + crown(a)), (b, y, 0.98 + crown(b)), thick + 0.16, 0.18, STONE)
        for x in (-length / 2, length / 2):
            k.box(x, y, -4.6, 0.9, 0.95, 6.0, STONE, skip="b", cell=2)
            k.lathe(x, y, [(0.72, 1.4), (0.72, 1.55), (0.0, 1.95)], 4, STONE, phase=TAU / 8)


def fence(k):
    """Three metres of split-rail fence along x, with one post so lengths can be chained."""
    k.beam((0, 0, -0.5), (0.03, 0, 1.18), 0.15, 0.14, "planks", up=(0, 1, 0))
    k.beam((1.5, 0, -0.5), (1.47, 0.02, 1.08), 0.13, 0.12, "planks", up=(0, 1, 0))
    for z, lean in ((0.42, 0.03), (0.86, -0.04)):
        k.beam((-0.1, -0.09, z), (3.1, -0.09, z + lean), 0.07, 0.13, "planks")


def field_wall(k):
    """Four metres of dry-stone wall along x."""
    for row in range(3):
        x = -0.1
        while x < 4.0:
            w = k.rng.uniform(0.4, 0.8)
            h, d = 0.30 + k.rng.uniform(-0.03, 0.04), 0.62 - row * 0.09
            with k.at(x + w / 2, k.rng.uniform(-0.04, 0.04), -0.35 + row * 0.33 + (0.0 if row else 0.02), k.rng.uniform(-5, 5)):
                k.box(0, 0, 0 if row else -0.4, w, d, h + (0 if row else 0.4), STONE, skip="b", cell=9)
            x += w


def haystack(k):
    k.lathe(0, 0, [(1.55, -0.3), (1.75, 0.6), (1.6, 1.4), (1.05, 2.3), (0.35, 2.95), (0.0, 3.05)], 12, "thatch")
    k.beam((0, 0, 2.7), (0.05, 0, 3.6), 0.09, 0.09, TIMBER, up=(0, 1, 0))


def well(k):
    k.lathe(0, 0, [(1.05, -0.6), (1.02, 0.85), (1.12, 0.9), (1.12, 1.05), (0.78, 1.05), (0.74, 0.1), (0.0, 0.1)], 12, STONE)
    k.face([(math.cos(TAU * i / 12) * 0.76, math.sin(TAU * i / 12) * 0.76, 0.35) for i in range(12)], "window_dark")
    for s in (-1, 1):
        k.beam((s * 1.0, 0, 0.3), (s * 1.0, 0, 2.5), 0.15, 0.15, TIMBER, up=(0, 1, 0))
    k.beam((-1.15, 0, 1.95), (1.35, 0, 1.95), 0.13, 0.13, TIMBER)
    k.beam((0.0, 0.02, 0.6), (0.0, 0.02, 1.95), 0.035, 0.035, TIMBER, up=(0, 1, 0))
    with k.at(0, 0, 0):
        roof(k, 2.3, 1.7, 2.45, 0.95, 0.28, sag=0.03)


MODELS = {
    "cottage_a": cottage_a, "cottage_b": cottage_b, "cottage_c": cottage_c, "house_a": house_a, "house_b": house_b,
    "farmhouse": farmhouse, "barn": barn, "abbey": abbey, "bridge": bridge, "fence": fence, "field_wall": field_wall,
    "haystack": haystack, "well": well,
}

wanted = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else list(MODELS)
for name in wanted:
    fresh_scene()
    kit = Kit(name.title().replace("_", ""), 11)
    MODELS[name](kit)
    big = name in ("abbey", "bridge")
    body = kit.build(reach=3.0 if not big else 4.5, rays=16, smooth=28, floor=0.22)
    export(name, [body], solid=[body])
