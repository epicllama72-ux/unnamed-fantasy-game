"""Architecture for the Blender scripts: walls with arched openings, mouldings, vaults, columns,
stairs, boulders and caves, all added to a Kit.

A wall is drawn in its own frame: it runs along x, stands on z and faces -y. `Kit.at` turns it
to where it belongs. Surfaces face the side you look at them from, so rooms face inward.
"""
import math

from kit import TAU
from mathutils import Vector, noise

# How far to turn a wall so that it faces into a room from each side of it.
NORTH, EAST, SOUTH, WEST = 0, -90, 180, 90


def pointed(half, spring, apex, steps=6):
    """A pointed arch as (x, z) points from the left springing over the top to the right one.
    With `apex - spring == half` it is a plain round arch; lower than that, the same arch squashed."""
    rise = apex - spring
    if rise < half * 1.12:
        squash = rise / (half * 1.12)
        return [(x, spring + z * squash) for x, z in pointed(half, 0.0, half * 1.12, steps)]
    radius = (half * half + rise * rise) / (2 * half)
    end = math.atan2(rise, radius - half)
    right = [(half - radius + radius * math.cos(end * i / steps), spring + radius * math.sin(end * i / steps)) for i in range(steps + 1)]
    return [(-x, z) for x, z in right] + right[::-1][1:]


class Opening:
    """A hole in a wall: a doorway, window or niche, `x` being its middle."""

    def __init__(self, x, wide, spring, apex=None, sill=0.0, steps=6):
        self.x, self.half, self.sill = x, wide / 2, sill
        top = [(-wide / 2, spring), (wide / 2, spring)] if apex is None else pointed(wide / 2, spring, apex, steps)
        self.curve = [(x + a, z) for a, z in top]
        self.left, self.right = x - wide / 2, x + wide / 2
        self.apex = spring if apex is None else apex

    def outline(self):
        """Up the left side, over the top and down the right."""
        return [(self.left, self.sill)] + self.curve + [(self.right, self.sill)]

    def top_at(self, x):
        for (x0, z0), (x1, z1) in zip(self.curve[:-1], self.curve[1:]):
            if x0 - 1e-6 <= x <= x1 + 1e-6 and x1 > x0:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return self.curve[0][1]


def wall(k, x0, x1, z0, z1, mat, openings=(), cell=3.5, tone=None, y=0.0):
    """A flat wall facing -y, cut around its openings and split up finely enough to shade."""
    tone = k.rng.random() if tone is None else tone
    cuts = {x0, x1}
    for o in openings:
        cuts.update(x for x, _ in o.curve if x0 < x < x1)
    cuts = sorted(cuts)
    xs = [cuts[0]]
    for a, b in zip(cuts[:-1], cuts[1:]):
        n = max(1, round((b - a) / cell))
        xs += [a + (b - a) * i / n for i in range(1, n + 1)]

    def patch(a, b, low, high):
        tall = max(high[0] - low[0], high[1] - low[1])
        if tall < 1e-4:
            return
        n = max(1, round(tall / cell))
        for i in range(n):
            f, g = i / n, (i + 1) / n
            q = [(a, y, low[0] + (high[0] - low[0]) * f), (b, y, low[1] + (high[1] - low[1]) * f),
                 (b, y, low[1] + (high[1] - low[1]) * g), (a, y, low[0] + (high[0] - low[0]) * g)]
            k.face(q, mat, [(p[0], p[2]) for p in q], tone)

    for a, b in zip(xs[:-1], xs[1:]):
        if b - a < 1e-5:
            continue
        low = (z0, z0)
        for o in sorted((o for o in openings if o.left < (a + b) / 2 < o.right), key=lambda o: o.sill):
            if o.sill > low[0]:
                patch(a, b, low, (o.sill, o.sill))
            low = (o.top_at(a), o.top_at(b))
        patch(a, b, low, (z1, z1))


def lining(k, path, depth, mat, cell=3.0, tone=None, y=0.0):
    """The inside of an opening or vault: a strip `depth` deep that follows a path of (x, z)
    points and faces whatever lies on the right as you travel along it."""
    tone = k.rng.random() if tone is None else tone
    n = max(1, round(abs(depth) / cell))
    run = 0.0
    for (ax, az), (bx, bz) in zip(path[:-1], path[1:]):
        leg = math.hypot(bx - ax, bz - az)
        parts = max(1, round(leg / cell))
        for j in range(parts):
            f, g = j / parts, (j + 1) / parts
            px, pz, qx, qz = ax + (bx - ax) * f, az + (bz - az) * f, ax + (bx - ax) * g, az + (bz - az) * g
            for i in range(n):
                y0, y1 = y + depth * i / n, y + depth * (i + 1) / n
                q = [(px, y0, pz), (px, y1, pz), (qx, y1, qz), (qx, y0, qz)]
                uv = [(y0, run + leg * f), (y1, run + leg * f), (y1, run + leg * g), (y0, run + leg * g)]
                k.face(q, mat, uv, tone)
        run += leg


def moulding(k, path, profile, mat, tone=None, y=0.0, ends=False):
    """Sweep a profile along a path of (x, z) points. The profile is (outward, forward) pairs:
    metres to the left of the direction of travel, and metres out from the wall."""
    tone = k.rng.random() if tone is None else tone
    outward = []
    for i in range(len(path)):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((-d.y, d.x))
        if 0 < i < len(path) - 1:  # keep the width even round a corner
            e = Vector((path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1])).normalized()
            n = n / max(0.5, n.dot(Vector((-e.y, e.x))))
        outward.append(n)

    def spot(i, j):
        out, forward = profile[j]
        return (path[i][0] + outward[i].x * out, y - forward, path[i][1] + outward[i].y * out)

    along = [0.0]
    for a, b in zip(path[:-1], path[1:]):
        along.append(along[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    across = [0.0]
    for a, b in zip(profile[:-1], profile[1:]):
        across.append(across[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i in range(len(path) - 1):
        for j in range(len(profile) - 1):
            k.face([spot(i, j + 1), spot(i, j), spot(i + 1, j), spot(i + 1, j + 1)], mat,
                   [(along[i], across[j + 1]), (along[i], across[j]), (along[i + 1], across[j]), (along[i + 1], across[j + 1])],
                   tone if isinstance(tone, float) else tone[j])
    if ends:
        k.face([spot(0, j) for j in range(len(profile))], mat, tone=0.4)
        k.face([spot(len(path) - 1, j) for j in reversed(range(len(profile)))], mat, tone=0.4)


def arch_orders(k, opening, orders, mat, tones=(0.85, 0.35), y=0.0):
    """Nested bands stepping back into a doorway, widest and furthest forward last."""
    out, forward = 0.0, 0.0
    for i, (wide, step) in enumerate(orders):
        path = opening.outline()
        roll = wide * 0.28
        profile = [(out, forward), (out, forward + step - roll * 0.5), (out + roll, forward + step), (out + wide, forward + step)]
        moulding(k, path, profile, mat, tones[i % 2], y)
        out, forward = out + wide, forward + step
    moulding(k, opening.outline(), [(out, forward), (out, 0.0)], mat, 0.3, y)


def cornice(k, x0, x1, z, profile, mat, tone=0.8, y=0.0, ends=True):
    """A straight band along a wall. The profile is (up, forward) pairs from bottom to top."""
    moulding(k, [(x0, z), (x1, z)], profile, mat, tone, y, ends)


def vault(k, y0, y1, half, spring, apex, mat, cell=2.6, steps=6, tone=0.45):
    """A pointed barrel vault running along y, seen from below."""
    lining(k, pointed(half, spring, apex, steps), y1 - y0, mat, cell, tone, y0)


def rib(k, y, half, spring, apex, wide, deep, mat, steps=6, foot=None, tone=0.8):
    """An arch standing proud of a vault, carried down to `foot` as a flat pier."""
    outer = pointed(half, spring, apex, steps)
    inner = pointed(half - deep, spring, apex - deep, steps)
    if foot is not None:
        outer = [(-half, foot)] + outer + [(half, foot)]
        inner = [(-half + deep, foot)] + inner + [(half - deep, foot)]
    lining(k, inner, wide, mat, 2.6, tone, y - wide / 2)
    for i in range(len(outer) - 1):
        a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
        for side in (-1, 1):
            q = [(p[0], y + side * wide / 2, p[1]) for p in (a, b, c, d)]
            k.face(q[::-1] if side < 0 else q, mat, [(p[0], p[2]) for p in (q[::-1] if side < 0 else q)], tone * 0.7)


def flat_floor(k, x0, x1, y0, y1, z, mat, cell=2.6, tone=0.5):
    k.panel((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, cell, tone)


def flat_ceiling(k, x0, x1, y0, y1, z, mat, cell=2.6, tone=0.4):
    k.panel((x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z), mat, cell, tone)


def stairs(k, x0, x1, y0, z0, y1, z1, mat, rise=0.17, split=2, tone=0.55, nose=0.03, sides=""):
    """Steps climbing or dropping along +y. They only look solid: pair them with `slope`. Name the
    sides that can be seen, "w" or "e", to have them filled in down to the foot of a climb."""
    n = max(1, round(abs(z1 - z0) / rise))
    up = z1 > z0
    for i in range(n):
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        low, high = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        shade = tone + 0.22 * (k.rng.random() - 0.5)
        if "w" in sides:
            k.face([(x0, yb, z0), (x0, ya - nose, z0), (x0, ya - nose, high), (x0, yb, high)], mat, tone=shade * 0.7)
        if "e" in sides:
            k.face([(x1, ya - nose, z0), (x1, yb, z0), (x1, yb, high), (x1, ya - nose, high)], mat, tone=shade * 0.7)
        for j in range(split):
            a, b = x0 + (x1 - x0) * j / split, x0 + (x1 - x0) * (j + 1) / split
            if up:
                k.face([(a, ya, low), (b, ya, low), (b, ya - nose, high), (a, ya - nose, high)], mat, tone=shade * 0.45, shades=[0.55, 0.55, 0.9, 0.9])
                k.face([(a, ya - nose, high), (b, ya - nose, high), (b, yb, high), (a, yb, high)], mat, tone=shade, shades=[1.0, 1.0, 0.7, 0.7])
            else:
                k.face([(a, ya, low), (b, ya, low), (b, yb + nose, low), (a, yb + nose, low)], mat, tone=shade, shades=[0.7, 0.7, 1.0, 1.0])
                k.face([(b, yb, high), (a, yb, high), (a, yb + nose, low), (b, yb + nose, low)], mat, tone=shade * 0.45, shades=[0.55, 0.55, 0.9, 0.9])


def slope(k, x0, x1, y0, z0, y1, z1, mat="stone", drop=0.0):
    k.face([(x0, y0, z0 - drop), (x1, y0, z0 - drop), (x1, y1, z1 - drop), (x0, y1, z1 - drop)], mat)


def pillar(k, x, y, z0, z1, r, mat, trim=None, sides=8, base=0.9, head=1.1, bands=()):
    """A shaft with a stepped foot and a spreading head."""
    trim = trim or mat
    turn = TAU / sides / 2
    k.lathe(x, y, [(r * 1.5, z0), (r * 1.5, z0 + base * 0.35), (r * 1.3, z0 + base * 0.45), (r * 1.3, z0 + base * 0.7), (r * 1.02, z0 + base)],
            sides, trim, turn, 0.7)
    n = max(1, round((z1 - z0 - base - head) / 2.6))
    k.lathe(x, y, [(r, z0 + base + (z1 - z0 - base - head) * i / n) for i in range(n + 1)], sides, mat, turn, 0.5)
    for z in bands:
        k.lathe(x, y, [(r, z - 0.22), (r * 1.1, z - 0.16), (r * 1.1, z + 0.16), (r, z + 0.22)], sides, trim, turn, 0.9)
    k.lathe(x, y, [(r, z1 - head), (r * 1.12, z1 - head * 0.9), (r * 1.12, z1 - head * 0.75), (r * 1.55, z1 - head * 0.3), (r * 1.6, z1 - head * 0.3), (r * 1.6, z1)],
            sides, trim, turn, 0.8)


def hash01(*key):
    """A steady pseudo-random number for any mix of numbers."""
    return math.modf(abs(math.sin(sum((i + 1) * 12.9898 * float(v) for i, v in enumerate(key))) * 43758.5453))[0]


def boulder(k, x, y, z, sx, sy, sz, mat, seed=0.0, rough=0.35, cuts=3, sink=0.0, tone=None):
    """A rock: a cube blown out into a lumpy ball, then pressed flat here and there."""
    tone = k.rng.random() if tone is None else tone
    n = cuts
    planes = []
    for i in range(7):
        a, b = TAU * hash01(seed, i, 1), math.acos(2 * hash01(seed, i, 2) - 1)
        planes.append((Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))), 0.72 + 0.22 * hash01(seed, i, 3)))

    def point(face, i, j):
        u, v = 2 * i / n - 1, 2 * j / n - 1
        p = [Vector((u, -1, v)), Vector((1, u, v)), Vector((-u, 1, v)), Vector((-1, -u, v)), Vector((u, v, 1)), Vector((u, -v, -1))][face]
        p = p.normalized() * (1 + rough * noise.noise(p.normalized() * 1.7 + Vector((seed * 7.1, seed * 3.3, 0))))
        for normal, reach in planes:
            over = p.dot(normal) - reach
            if over > 0:
                p = p - normal * over
        return Vector((x + p.x * sx, y + p.y * sy, z + p.z * sz - sink))

    for face in range(6):
        for i in range(n):
            for j in range(n):
                k.face([point(face, i, j), point(face, i + 1, j), point(face, i + 1, j + 1), point(face, i, j + 1)], mat, tone=tone)


def tunnel(k, path, mat, floor_mat=None, sides=14, rough=0.25, scale=0.45, step=1.4, seed=0.0, flat=0.42, caps=(False, False)):
    """A rough passage seen from inside. `path` holds (x, y, floor z, half-width, height)."""
    floor_mat = floor_mat or mat
    stations = []
    for a, b in zip(path[:-1], path[1:]):
        n = max(1, round(math.dist(a[:3], b[:3]) / step))
        stations += [tuple(a[i] + (b[i] - a[i]) * j / n for i in range(5)) for j in range(n)]
    stations.append(tuple(path[-1]))
    # Round the corners.
    for _ in range(3):
        stations = [stations[0]] + [tuple((stations[i - 1][c] + 2 * stations[i][c] + stations[i + 1][c]) / 4 for c in range(5))
                                    for i in range(1, len(stations) - 1)] + [stations[-1]]
    rings, runs, run = [], [], 0.0
    for i, (x, y, z, half, tall) in enumerate(stations):
        a, b = stations[max(i - 1, 0)], stations[min(i + 1, len(stations) - 1)]
        ahead = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        right = Vector((ahead.y, -ahead.x, 0))
        if i:
            run += math.dist(stations[i - 1][:3], (x, y, z))
        runs.append(run)
        ring = []
        for j in range(sides):
            t = TAU * (j + 0.5) / sides - math.pi / 2  # starts under the floor, turns to the right wall
            across, up = math.cos(t), math.sin(t)
            up = max(up, -flat)
            p = Vector((x, y, z)) + right * across * half + Vector((0, 0, (up + flat) / (1 + flat) * tall))
            lump = noise.noise(p * scale + Vector((seed, seed * 2, 0))) + 0.5 * noise.noise(p * scale * 2.7)
            if up > -flat + 0.01:
                p += (right * across + Vector((0, 0, up))) * lump * rough * min(half, tall)
            else:
                p.z += lump * 0.10
            ring.append(p)
        rings.append(ring)
    around = [0.0]
    for j in range(sides):
        around.append(around[-1] + (rings[0][(j + 1) % sides] - rings[0][j]).length)
    for i in range(len(rings) - 1):
        for j in range(sides):
            m = (j + 1) % sides
            low = math.sin(TAU * (j + 0.5) / sides - math.pi / 2) < -flat + 0.01 and math.sin(TAU * (m + 0.5) / sides - math.pi / 2) < -flat + 0.01
            quad = [rings[i + 1][j], rings[i][j], rings[i][m], rings[i + 1][m]]
            uv = [(p.x, p.y) for p in quad] if low else [(runs[i + 1], around[j]), (runs[i], around[j]), (runs[i], around[j + 1]), (runs[i + 1], around[j + 1])]
            k.face(quad, floor_mat if low else mat, uv, tone=0.35 + 0.3 * hash01(i // 2, j // 2, seed))
    for end, wanted in ((0, caps[0]), (-1, caps[1])):
        if wanted:
            ring = rings[end]
            middle = sum(ring, Vector()) / len(ring)
            for j in range(sides):
                m = (j + 1) % sides
                k.face([middle, ring[j], ring[m]] if end == 0 else [middle, ring[m], ring[j]], mat, tone=0.4)
    return stations


def cavern(k, x, y, z, rx, ry, tall, mat, floor_mat=None, around=28, up=9, rough=0.30, scale=0.13, seed=0.0, mouths=()):
    """A natural chamber seen from inside: a rough dome over an uneven floor. `mouths` are
    (bearing in degrees, half-width in degrees, height) left open for passages."""
    floor_mat = floor_mat or mat

    def reach(a, f):
        d = Vector((math.cos(a), math.sin(a), 0))
        lump = noise.noise(Vector((d.x * 2.1 + seed, d.y * 2.1, f * 1.6))) + 0.5 * noise.noise(Vector((d.x * 5.3, d.y * 5.3 + seed, f * 3.4)))
        return 1 + rough * lump

    def shell(i, j):
        a, f = TAU * i / around, j / up
        lean = math.cos(f * math.pi / 2) ** 0.62 * reach(a, f)
        rise = math.sin(f * math.pi / 2) ** 1.05 * tall
        p = Vector((x + math.cos(a) * rx * lean, y + math.sin(a) * ry * lean, z + rise))
        p.z += 0.5 * noise.noise(p * 0.35) * (0 if j == 0 else 1)
        return p

    def open_here(i, j):
        middle = 360.0 * (i + 0.5) / around
        for bearing, half, high in mouths:
            off = abs((middle - bearing + 180) % 360 - 180)
            if off < half and shell(i, j + 1).z - z < high + 0.6:
                return True
        return False

    for i in range(around):
        for j in range(up):
            if open_here(i, j):
                continue
            quad = [shell(i + 1, j), shell(i, j), shell(i, j + 1), shell(i + 1, j + 1)]
            if j == up - 1:
                quad = quad[:3]
            u = TAU * (rx + ry) / 2 / around
            uv = [((i + 1) * u, shell(i, j).z), (i * u, shell(i, j).z), (i * u, shell(i, j + 1).z), ((i + 1) * u, shell(i, j + 1).z)][:len(quad)]
            k.face(quad, mat, uv, tone=0.3 + 0.4 * hash01(i // 2, j // 2, seed))
    rings = 5
    for i in range(around):
        for r in range(rings):
            def ground(ii, rr):
                q = shell(ii, 0)
                f = rr / rings
                p = Vector((x + (q.x - x) * f, y + (q.y - y) * f, z))
                p.z += (0.16 * noise.noise(p * 0.5) + 0.05) * (0 if rr == rings else 1)
                return p
            quad = [ground(i, r), ground(i, r + 1), ground(i + 1, r + 1), ground(i + 1, r)]
            quad = quad[1:] if r == 0 else quad
            k.face(quad, floor_mat, [(p.x, p.y) for p in quad], tone=0.5)
