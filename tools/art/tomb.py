"""The tomb of Haldor the Beloved, room by room, with everything in it that never moves.

    blender --background --python tools/art/tomb.py -- vestibule feast_hall ...

Same axes as gate.py: the threshold is the origin, +y leads into the mountain, x is to the right
as you walk in. Three levels: the gate at 0, the household's rooms at LOW, the king's at HIGH.
Things that move, burn, fight or can be picked up are placed in scenes/tomb/tomb.tscn instead.

What happened here, so the props keep to one story: forty-four sat down to Haldor's last supper.
The cook brewed the wine, the priest blessed it, and Wren, the cupbearer, poured. Everybody drank
except two. Wren saw the first of them fall, and hid. The king had simply lost his nerve. She dug
for the daylight with a spoon while he sat upstairs, arranging his dead friends and talking to them.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bones as b  # noqa: E402
import furnishing as f  # noqa: E402
from kit import TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from stonework import (EAST, NORTH, SOUTH, WEST, Opening, arch_orders, boulder, cavern, cornice, flat_ceiling, flat_floor,  # noqa: E402
                       hash01, lining, moulding, pillar, pointed, rib, slope, stairs, tunnel, vault, wall)

LOW, HIGH = -10.0, 24.0
STONE, TRIM, FLOOR, DARK, ROCK = "tomb_stone", "tomb_trim", "tomb_floor", "tomb_dark", "cave_rock"
COLD, WARM = "ghost_light", "candle_light"


class Room:
    """Three meshes: `shell` is solid, `dress` is only looked at, `walk` is only walked on."""

    def __init__(self, name, seed):
        self.name = name
        self.shell, self.dress, self.walk = Kit("Shell", seed), Kit("Dressing", seed + 1), Kit("Walk", seed + 2)

    def finish(self, reach=4.5, extra=()):
        parts = [self.shell.build(reach=reach, rays=20, ground=False, floor=0.16)]
        if self.dress.faces:
            parts.append(self.dress.build(reach=1.2, rays=14, ground=False, floor=0.28))
        parts += extra
        unseen = []
        if self.walk.faces:
            unseen = [self.walk.build(shade=False)]
        export("tomb_" + self.name, parts + unseen, solid=[parts[0]], unseen=unseen)


def side(room, which):
    """The frame of one wall of a (x0, x1, y0, y1) room, and the sign that maps x or y into it."""
    x0, x1, y0, y1 = room
    return {"n": ((0, y1, 0, NORTH), 1), "s": ((0, y0, 0, SOUTH), -1), "e": ((x1, 0, 0, EAST), -1), "w": ((x0, 0, 0, WEST), 1)}[which]


def four_walls(k, room, z0, z1, mat=STONE, doors=(), cell=2.6, skip="", trims=True):
    """Walls that face inward. `doors` are (side, position, wide, spring, apex, depth) with heights
    above z0; each gets a lining `depth` deep and a moulded arch."""
    x0, x1, y0, y1 = room
    for which in "nesw":
        if which in skip:
            continue
        frame, sign = side(room, which)
        a, c = (x0, x1) if which in "ns" else (y0, y1)
        a, c = (a, c) if sign > 0 else (-c, -a)
        holes = []
        with k.at(*frame):
            for d in doors:
                if d[0] == which:
                    o = Opening(sign * d[1], d[2], z0 + d[3], z0 + d[4] if d[4] else None, z0, 6)
                    holes.append(o)
                    if d[5]:
                        lining(k, o.outline(), d[5], mat, 2.2, 0.4)
                        flat = [(o.left, 0, z0), (o.right, 0, z0), (o.right, d[5], z0), (o.left, d[5], z0)]
                        k.face(flat, FLOOR)
                    if trims:
                        moulding(k, o.outline(), [(0, 0), (0, 0.14), (0.10, 0.20), (0.34, 0.20), (0.42, 0.08), (0.42, 0)], TRIM, 0.7)
            wall(k, a, c, z0, z1, mat, holes, cell)


def skirting(k, room, z0, mat=TRIM, skip="", gaps=()):
    """A plinth along the foot of the walls and a string course above head height."""
    x0, x1, y0, y1 = room
    for which in "nesw":
        if which in skip:
            continue
        frame, sign = side(room, which)
        a, c = (x0, x1) if which in "ns" else (y0, y1)
        a, c = (a, c) if sign > 0 else (-c, -a)
        cuts = sorted((sign * at - half, sign * at + half) for w, at, half in gaps if w == which)
        with k.at(*frame):
            start = a
            for lo, hi in cuts + [(c, c)]:
                if lo - start > 0.05:
                    cornice(k, start, lo, z0, [(0, 0.16), (0.42, 0.16), (0.52, 0.05), (0.52, 0)], mat, 0.6)
                start = hi


def sloped_vault(k, y0, z0, y1, z1, half, spring, apex, mat, step=2.4, base=0.0):
    """A pointed vault and its side walls over a floor that climbs or drops."""
    curve = [(-half, base)] + pointed(half, spring, apex, 6) + [(half, base)]
    n = max(1, round(abs(y1 - y0) / step))
    for i in range(n):
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        run = 0.0
        for (ax, az), (bx, bz) in zip(curve[:-1], curve[1:]):
            leg = math.hypot(bx - ax, bz - az)
            parts = max(1, round(leg / 2.2))
            for j in range(parts):
                g, h = j / parts, (j + 1) / parts
                px, pz, qx, qz = ax + (bx - ax) * g, az + (bz - az) * g, ax + (bx - ax) * h, az + (bz - az) * h
                k.face([(px, ya, pz + za), (px, yb, pz + zb), (qx, yb, qz + zb), (qx, ya, qz + za)], mat,
                       [(ya, run + leg * g), (yb, run + leg * g), (yb, run + leg * h), (ya, run + leg * h)], 0.45)
            run += leg


# --- 1. where you leave your shoes -----------------------------------------------------------------
SHOE_SPOTS = [(s, 3.4 + 0.95 * i) for s in (-1, 1) for i in range(22)]
WRENS_SPOT = (1, 3.4 + 0.95 * 9)
DOOR_TO_LIFT = 16.0


def vestibule():
    r = Room("vestibule", 100)
    k, room = r.shell, (-7, 7, 1.6, 26)
    spring, apex = 9.0, 17.6
    four_walls(k, room, 0, apex, doors=[("s", 0, 10.4, 9.4, 16.4, 0), ("n", 0, 4.0, 3.4, 6.2, 1.0), ("e", DOOR_TO_LIFT, 2.4, 2.4, 3.7, 0)])
    vault(k, 1.6, 26, 7, spring, apex, STONE, 2.4, 7)
    for y in (2.1, 8, 14, 20, 25.5):
        rib(k, y, 7, spring, apex, 0.9, 0.62, TRIM, 7, 0.0)
    flat_floor(k, -7, 7, 1.6, 26, 0, FLOOR, 2.4)
    for s in (-1, 1):
        for y0, y1 in ((2.6, 7.5), (8.5, 13.5), (14.5, 19.5), (20.5, 25.0)):
            if s > 0 and y0 < DOOR_TO_LIFT < y1:
                y0 = DOOR_TO_LIFT + 1.5
            k.box(s * 6.62, (y0 + y1) / 2, 0, 0.76, y1 - y0, 0.46, TRIM, skip="b", cell=2.4, tone=0.7)
    # A great smiling face over the inner door, and a carpet worn to threads down the middle.
    with k.at(0, 25.95, 9.6):
        f.smile(k, 1.9)
    d = r.dress
    d.panel((-1.5, 3.5, 0.012), (1.5, 3.5, 0.012), (1.5, 24.5, 0.012), (-1.5, 24.5, 0.012), "robe_red", 1.6, 0.35)
    for i, (s, y) in enumerate(SHOE_SPOTS):  # cloaks above, one for every pair or so
        if i % 3 == 1 and not (s > 0 and abs(y - DOOR_TO_LIFT) < 1.6) and min(abs(y - q) for q in (2.1, 8, 14, 20, 25.5)) > 0.75:
            with d.at(s * 6.98, y, 2.15 if hash01(i, 5) > 0.3 else 1.75, EAST if s > 0 else WEST):
                f.cloak(d, ("robe_blue", "linen", "robe_ochre", "robe_red", "leather")[int(hash01(i, 6) * 4.99)], 1.35 if hash01(i, 5) > 0.3 else 0.85, i)
    for s, y in ((-1, 5.0), (1, 5.0), (-1, 11.0), (1, 11.0), (-1, 17.0), (-1, 22.8), (1, 22.8)):
        for q in (-1.9, 1.9):  # somebody still lights a candle for them
            with d.at(s * 6.85, y + q, 0.46):
                f.candle_cluster(d, 4, 0.07, y + q + s, COLD, 0.6)
    with d.at(-3.9, 4.6, 0, 200):  # the guest book on its stand
        d.box(0, 0, 0, 0.5, 0.42, 0.08, "old_oak", cell=9)
        d.box(0, 0, 0.08, 0.12, 0.12, 0.98, "old_oak", cell=9)
        with d.at(0, 0, 1.10, 0, Matrix.Rotation(math.radians(24), 4, "X")):
            d.box(0, 0, 0, 0.62, 0.44, 0.05, "old_oak", cell=9)
    # The three who broke in left what they could not carry down.
    with d.at(4.0, 22.6, 0, 30):
        d.lathe(0, 0, [(0.26, 0), (0.30, 0.06), (0.26, 0.12), (0.16, 0.12), (0.16, 0.0)], 12, "rope", tone=0.6)
        d.beam((0.5, -0.4, 0.03), (0.62, 0.5, 0.03), 0.045, 0.045, "iron")
        with d.at(-0.7, 0.2, 0, 15):
            f.sack(d, 4)
    slope(r.walk, -7, 7, 1.0, 0, 26, 0)
    # The household's shoes are a mesh of their own, because one day they will be gone.
    shoes = Kit("Shoes", 140)
    for i, (s, y) in enumerate(SHOE_SPOTS):
        if (s, y) == WRENS_SPOT or (s > 0 and abs(y - DOOR_TO_LIFT) < 1.45):
            continue
        small = hash01(i, 8)
        bench = not any(abs(y - q) < 0.62 for q in (8, 14, 20))
        with shoes.at(s * (6.56 if bench else 5.6), y, 0.46 if bench else 0.0, EAST if s > 0 else WEST):
            f.shoes(shoes, int(hash01(i, 9) * 4), 1.6 if small > 0.28 else 1.05 if small > 0.10 else 0.74, i)
    for i, x in enumerate((-3.4, -2.7, 2.5, 3.2)):  # the ones that would not fit along the walls
        with shoes.at(x, 25.0, 0):
            f.shoes(shoes, i, (1.45, 0.75, 1.5, 1.3)[i], 90 + i)
    r.finish(6.0, [shoes.build(reach=0.5, rays=12, ground=True, floor=0.3)])


# --- 2. the stair of faces, 3. the narrow way ----------------------------------------------------------
def descent():
    r = Room("descent", 200)
    k = r.shell
    half, y0, y1 = 2.6, 27.0, 50.0
    flat_floor(k, -half, half, 26.0, y0, 0, FLOOR)
    sloped_vault(k, 26.0, 0, y0, 0, half, 3.6, 6.4, STONE)
    sloped_vault(k, y0, 0, y1, LOW, half, 3.6, 6.4, STONE)
    sloped_vault(k, y1, LOW, 54.0, LOW, half, 3.6, 6.4, STONE)
    flat_floor(k, -half, half, y1, 54.0, LOW, FLOOR)
    stairs(r.dress, -half, half, y0, 0, y1, LOW, "tomb_step", 0.2, 3, 0.6)
    slope(r.walk, -half, half, y0 - 0.1, 0, y1, LOW, drop=0.06)
    for i in range(5):
        y = y0 + 2.6 + i * 4.5
        z = LOW * (y - y0) / (y1 - y0)
        for s in (-1, 1):
            with k.at(s * half, y, z + 1.9, EAST if s > 0 else WEST):
                moulding(k, [(-0.75, -0.95), (-0.75, 0.95), (0.75, 0.95), (0.75, -0.95), (-0.75, -0.95)], [(0, 0), (0, 0.16), (0.16, 0.16), (0.16, 0)], TRIM, 0.7)
                with k.at(0, 0.02, 0):
                    f.smile(k, 0.78)
            with r.dress.at(s * (half - 0.16), y - 1.0, z + 0.55, 0):
                r.dress.box(0, 0, -0.12, 0.34, 0.5, 0.12, TRIM, cell=9)
                f.candle_cluster(r.dress, 6, 0.12, i * 3 + s, COLD, 0.25)
    for y in (26.4, 38.5, 53.6):
        z = 0 if y < y0 else LOW * min(1, (y - y0) / (y1 - y0))
        with k.at(0, 0, z):
            rib(k, y, half, 3.6, 6.4, 0.6, 0.3, TRIM, 6, 0.0)
    with k.at(0, 54.0, 0):  # the end wall, with the way on
        o = Opening(0, 3.4, LOW + 3.0, LOW + 4.4, LOW)
        wall(k, -half, half, LOW, LOW + 6.4, STONE, [o], 2.0)
        moulding(k, o.outline(), [(0, 0), (0, 0.16), (0.3, 0.16), (0.3, 0)], TRIM, 0.7)
    r.finish(4.0)


# The traps: where slabs sink and where blades swing. tomb.tscn has the parts that move.
DART_ROWS, BLADE_ROWS = (59.0, 62.2), (65.6, 67.8)


def narrow_way():
    r = Room("narrow_way", 220)
    k, half = r.shell, 1.7
    path = [(-half, LOW), (-half, LOW + 3.0)] + pointed(half, LOW + 3.0, LOW + 4.4, 5)[1:-1] + [(half, LOW + 3.0), (half, LOW)]
    lining(k, path, 16.0, STONE, 1.8, 0.45, 54.0)
    flat_floor(k, -half, half, 54, 70, LOW, FLOOR, 1.6)
    for y in DART_ROWS:  # the same faces, but these have their mouths open
        for s in (-1, 1):
            with k.at(s * half, y, LOW + 1.35, EAST if s > 0 else WEST):
                moulding(k, [(-0.6, -0.72), (-0.6, 0.72), (0.6, 0.72), (0.6, -0.72), (-0.6, -0.72)], [(0, 0), (0, 0.10), (0.12, 0.10), (0.12, 0)], TRIM, 0.7)
                with k.at(0, 0.10, 0):
                    f.smile(k, 0.60, True)
    for y in BLADE_ROWS:  # slots worn bright by the blades
        k.box(0, y, LOW + 4.0, 3.2, 0.34, 0.5, DARK, cell=9)
        for s in (-1, 1):
            with k.at(s * half, y, LOW, EAST if s > 0 else WEST):
                k.box(0, -0.01, 0.5, 0.20, 0.04, 2.4, DARK, skip="n", cell=9)
    for y in (57.2, 64.0, 69.4):
        rib(k, y, half, LOW + 3.0, LOW + 4.4, 0.4, 0.18, TRIM, 5, LOW)
    # The first of the three. He saw the slab too late.
    d = r.dress
    with d.at(0.5, 60.9, LOW, -28):
        body_of_a_thief(d, b.SPRAWLED, 1)
        for i in range(5):
            x, y = 0.10 * (hash01(i, 1) - 0.5) - 0.05, -0.25 + 0.55 * hash01(i, 2)
            d.beam((x, y, 0.16), (x + 0.10 * (i % 3 - 1), y + 0.06, 0.52), 0.014, 0.014, "timber")
            d.beam((x + 0.085 * (i % 3 - 1), y + 0.05, 0.46), (x + 0.10 * (i % 3 - 1), y + 0.06, 0.52), 0.045, 0.045, "robe_red")
    for i in range(9):  # darts that missed
        with d.at((hash01(i, 5) - 0.5) * 2.6, 58.4 + 4.6 * hash01(i, 6), LOW + 0.012, 360 * hash01(i, 7)):
            d.beam((0, -0.15, 0), (0, 0.15, 0), 0.014, 0.014, "timber")
            d.beam((0, 0.10, 0), (0, 0.15, 0), 0.04, 0.02, "robe_red")
    with d.at(-1.1, 60.2, LOW, 0):  # his lantern, on its side
        d.lathe(0, 0, [(0.10, 0.0), (0.10, 0.22), (0.04, 0.28), (0.0, 0.28)], 8, "bronze")
    r.finish(3.2)


def body_of_a_thief(k, pose, kind):
    """Not one of the household: still in their boots, and still in their skin, more or less."""
    cloth = ("leather", "robe_ochre", "robe_blue", "wool_red")[kind]
    at = b.frames(pose)

    def fat(joint, p, q, r0, r1, mat):
        with k.at(matrix=at[joint]):
            d = Vector(q) - Vector(p)
            with k.at(*p, matrix=b.aim(d, (1, 0, 0))):
                b.tube(k, [(-r0 * 0.5, 0.0), (0, r0), (d.length * 0.5, max(r0, r1) * 1.05), (d.length, r1), (d.length + r1 * 0.5, 0.0)], 8, mat, 0.5)

    j = b.JOINTS
    fat("chest", (0, 0, 1.14), (0, 0, 1.42), 0.135, 0.155, cloth)
    fat("spine", (0, 0, 0.98), (0, 0, 1.16), 0.130, 0.130, cloth)
    fat("hips", (0, 0, 0.86), (0, 0, 1.02), 0.135, 0.130, "leather")
    with k.at(matrix=at["head"]):
        f.pebble(k, (0, 0.01, 1.63), ((0.082, 0, 0), (0, 0.100, 0), (0, 0, 0.115)), "skin_dead", 0.5, 10, 7)
        f.pebble(k, (0, -0.012, 1.665), ((0.093, 0, 0), (0, 0.108, 0), (0, 0, 0.100)), "bark" if kind % 2 else "robe_ochre", 0.3, 10, 6)
        f.pebble(k, (0, 0.108, 1.615), ((0.014, 0, 0), (0, 0.020, 0), (0, 0, 0.024)), "skin_dead", 0.6, 6, 4)
    for s, t in ((1, "r"), (-1, "l")):
        for a, c, r0, r1, mat in (("upper_arm", "lower_arm", 0.058, 0.048, cloth), ("lower_arm", "hand", 0.047, 0.036, cloth), ("upper_leg", "lower_leg", 0.082, 0.062, "sleeve"), ("lower_leg", "foot", 0.062, 0.052, "leather")):
            fat(f"{a}_{t}", j[f"{a}_{t}"][1], j[f"{c}_{t}"][1], r0, r1, mat)
        with k.at(matrix=at[f"hand_{t}"]):
            f.pebble(k, (s * 0.214, 0.005, 0.80), ((0.020, 0, 0), (0, 0.040, 0), (0, 0, 0.085)), "skin_dead", 0.5, 7, 4)
        with k.at(matrix=at[f"foot_{t}"]):
            f.pebble(k, (s * 0.098, 0.05, 0.045), ((0.048, 0, 0), (0, 0.135, 0), (0, 0, 0.048)), "leather", 0.3, 8, 4)


# --- 4. the feast hall ---------------------------------------------------------------------------------------
TABLE = (1.45, 76.5, 98.0)  # half-width, near end, far end
SEATS = [(s, 77.3 + 1.17 * i) for s in (-1, 1) for i in range(18)]
# These seats are kept by the ones who will get up. tomb.tscn puts them there, chairs and all.
RISERS = {(-1, 1), (-1, 5), (-1, 9), (-1, 13), (-1, 16), (1, 2), (1, 6), (1, 10), (1, 14), (1, 17)}
HIGH_TABLE = 104.3
HIGH_SEATS = {"crown": 0.0, "rose": -2.3, "sword": 2.3, "sun": 4.4, "wren": -4.4}


def feast_hall():
    r = Room("feast_hall", 300)
    k = r.shell
    outer, room = 14.0, (-14, 14, 70, 110)
    aisle, spring, apex = LOW + 8.0, LOW + 10.6, LOW + 17.0
    four_walls(k, room, LOW, aisle, doors=[("s", 0, 3.4, 3.0, 4.4, 0), ("e", 90, 3.0, 2.6, 4.2, 4.0), ("w", 90, 3.0, 2.6, 4.2, 4.0), ("n", 0, 4.4, 4.6, 7.2, 1.2), ("w", 78, 3.4, 1.9, 2.8, 0)])
    # Nave walls: tall arches, with a plain wall above them up to the vault.
    piers = (70, 78, 86, 94, 102, 110)
    for s in (-1, 1):
        for x, turn in ((s * 7.0, EAST if s > 0 else WEST), (s * 8.2, WEST if s > 0 else EAST)):
            facing = turn == EAST
            with k.at(x, 0, 0, turn):
                a, c = (-110, -70) if facing else (70, 110)
                arches = [Opening((-(p + 4) if facing else p + 4), 6.2, LOW + 4.8, LOW + 7.6, LOW, 6) for p in piers[:-1]]
                wall(k, a, c, LOW, spring if abs(x) < 7.5 else aisle, STONE, arches, 2.6)
                if abs(x) < 7.5:
                    for o in arches:
                        lining(k, o.outline(), 1.2, STONE, 2.4, 0.5)
                        moulding(k, o.outline(), [(0, 0), (0, 0.12), (0.34, 0.12), (0.34, 0)], TRIM, 0.7)
        # Aisle ceilings, with a beam over every pier.
        a, c = (7.6, 14) if s > 0 else (-14, -7.6)
        flat_ceiling(k, a, c, 70, 110, aisle, STONE, 2.6)
        for y in piers[1:-1]:
            k.box((a + c) / 2, y, aisle - 0.55, c - a, 0.6, 0.55, TRIM, skip="t", cell=2.6)
    vault(k, 70, 110, 7.0, spring, apex, STONE, 2.6, 7)
    for y in piers:
        y = min(max(y, 70.45), 109.55)
        rib(k, y, 7.0, spring, apex, 0.9, 0.55, TRIM, 7, LOW)
    with k.at(0, 110, 0):
        wall(k, -7, 7, aisle, apex, STONE, (), 2.6)
    with k.at(0, 70, 0, SOUTH):
        wall(k, -7, 7, aisle, apex, STONE, (), 2.6)
    for s in (-1, 1):
        with k.at(0, 110 if s > 0 else 70, 0, NORTH if s > 0 else SOUTH):
            cornice(k, -7, 7, aisle - 0.2, [(0, 0), (0.1, 0.25), (0.5, 0.25), (0.6, 0)], TRIM)
    flat_floor(k, -14, 14, 70, 101, LOW, FLOOR, 2.6)
    # The dais, three steps up.
    for i in range(3):
        k.box(0, 101 + i * 0.4 + (9 - i * 0.4) / 2, LOW + 0.2 * i, 13.4 - i * 0.6, 9 - i * 0.4, 0.2, TRIM, skip="bn", cell=2.6, tone=0.5 + 0.1 * i, top=FLOOR)
    flat_floor(k, -14, -6.7, 101, 110, LOW, FLOOR, 2.6)
    flat_floor(k, 6.7, 14, 101, 110, LOW, FLOOR, 2.6)
    up = LOW + 0.6
    # The hearth: a cold heap of ash you could stand up in.
    with k.at(-14, 78, LOW, WEST):
        o = Opening(0, 3.4, 1.9, 2.8, 0.0)
        lining(k, o.outline(), 1.6, ROCK, 1.6, 0.3)
        wall(k, o.left, o.right, 0, 2.8, "charcoal", (), 2, 0.2, 1.6)
        flat_floor(k, o.left, o.right, 0, 1.6, 0, "charcoal")
        k.box(0, -0.35, 2.75, 5.0, 0.7, 0.5, TRIM, cell=2)
        with k.at(0, -0.02, 4.6):
            f.smile(k, 0.9)
    d = r.dress
    with d.at(-13.2, 78, LOW, WEST):
        for i in range(9):
            boulder(d, (hash01(i, 1) - 0.5) * 2.4, 0.3 + hash01(i, 2) * 0.8, 0.08, 0.3, 0.2, 0.14, "charcoal", i, 0.2, 2)
        for x in (-0.6, 0.3):
            d.beam((x, 0.0, 0.2), (x + 0.4, 1.0, 0.28), 0.22, 0.22, "charcoal")

    # The long table, still laid.
    half, ya, yb = TABLE
    with k.at(0, (ya + yb) / 2, LOW):
        f.table(k, half * 2, yb - ya, 0.82, "old_oak", "linen", 7)
    top = LOW + 0.826
    for n, (s, y) in enumerate(SEATS):
        i = n % 18
        riser = (s, i) in RISERS
        with d.at(s * (half + 0.34), y, LOW, EAST if s < 0 else WEST):
            if not riser:
                with d.at(0, 0, 0, 180):
                    f.chair(d)
                guest(d, n)
        x = s * (half - 0.36)
        f.plate(d, x, y, top, n)
        tilt = hash01(n, 3)
        f.cup(d, x - s * 0.22, y + 0.24, top, "spilt" if tilt < 0.45 else "empty", "pewter", 1.0, 360 * hash01(n, 4))
        if tilt < 0.25:
            f.spill(d, x - s * 0.40, y + 0.2, top + 0.002, 0.14 + 0.1 * tilt, n)
    for i in range(6):
        y = ya + 1.9 + i * 3.6
        with d.at(0, y, top, 25 * i):
            f.candelabrum(d, 0.62, 2, COLD if i % 2 == 0 else None)
        f.jug(d, 0.25, y + 1.2, top, i)
        with d.at(-0.2, y + 1.9, top):  # fruit gone to leather
            d.lathe(0, 0, [(0.10, 0), (0.06, 0.04), (0.22, 0.11), (0.24, 0.13), (0.0, 0.09)], 10, "pewter")
            for j in range(6):
                boulder(d, 0.10 * math.cos(j), 0.10 * math.sin(j * 1.3), 0.13 + 0.03 * (j % 2), 0.045, 0.045, 0.04, "crust", j + i, 0.3, 2)

    # The high table, and the five who sat there.
    with k.at(0, HIGH_TABLE, up, 90):
        f.table(k, 1.15, 11.4, 0.84, "old_oak", "robe_red", 4)
    htop = up + 0.846
    for name, x in HIGH_SEATS.items():
        turned = 0
        if name == "wren":  # she got up in a hurry
            with d.at(x - 0.5, HIGH_TABLE + 1.75, up + 0.26, 40, Matrix.Rotation(math.radians(86), 4, "Y")):
                d.lathe(0, 0, [(0, -0.2)], 3, "old_oak")
                f.stool(d)
            with d.at(x, HIGH_TABLE + 1.02, up + 0.01):  # her place is marked on the floor cloth instead of a chair
                f.badge(d, "wren", 0.001)
        else:
            with d.at(x, HIGH_TABLE + 1.05 + (0.28 if name in ("crown", "sun") else 0), up, turned):
                f.chair(d, name, 1.55 if name == "crown" else 1.12, "old_oak", name == "crown")
        with d.at(x, HIGH_TABLE - 0.60, up + 0.44):  # every place is marked on the front of the table
            f.badge(d, name, 0.24)
        if name not in ("sun", "rose"):
            state = {"crown": "full", "wren": "full", "sword": "spilt"}[name]
            f.cup(d, x + 0.22, HIGH_TABLE - 0.12, htop, state, "gold" if name == "crown" else "pewter", 1.35 if name == "crown" else 1.1, 75)
            if state == "spilt":
                f.spill(d, x + 0.05, HIGH_TABLE - 0.18, htop + 0.002, 0.17, 5)
        else:  # a ring in the dust where a cup used to stand
            d.lathe(x + 0.22, HIGH_TABLE - 0.12, [(0.060, htop + 0.003), (0.045, htop + 0.004)], 12, "stain", tone=0.6)
        f.plate(d, x - 0.12, HIGH_TABLE + 0.12, htop, 40 + len(name))
    with d.at(HIGH_SEATS["rose"], HIGH_TABLE + 1.02, up, 180):  # the queen, reaching for his hand
        b.lay_dead(d, {**b.HOLDING, "at": (0, -0.05, -0.42), "head": (-16, 0, 40), "upper_arm_l": (34, 52, 0), "lower_arm_l": (26, 0, 0), "upper_arm_r": (40, -8, 0), "lower_arm_r": (52, 0, 20)},
                   [("chest", lambda q: b.collar(q, "robe_red")), ("chest", b.necklace), ("head", lambda q: b.circlet(q, "gold", 5)), ("hips", lambda q: b.waist_cloth(q, "robe_red", 0.5, 0.5, 0.1, 2))])
    for x in (-3.4, 3.4):
        with d.at(x, HIGH_TABLE, htop, 90):
            f.candelabrum(d, 0.7, 2, COLD)
    f.jug(d, -3.9, HIGH_TABLE + 0.1, htop, 3)  # the jug she poured from

    # Five plinths before the sealed door.
    for name, x in zip(f.EMBLEMS, (0.0, -2.6, 2.6, 5.2, -5.2)):
        with k.at(x, 107.6, up):
            k.box(0, 0, 0, 0.95, 0.95, 0.20, TRIM, skip="b", cell=9, tone=0.7)
            k.box(0, 0, 0.20, 0.72, 0.72, 0.72, STONE, skip="b", cell=9, tone=0.6)
            k.box(0, 0, 0.92, 0.90, 0.90, 0.12, TRIM, cell=9, tone=0.85)
            with k.at(0, -0.36, 0.55):
                f.badge(k, name, 0.24)
    for y, z in ((82, 0.3), (94, 0.3)):
        with d.at(0, y, LOW + 7.6 + z):
            f.chandelier(d, 1.9, 8.2, COLD)
    for s in (-1, 1):
        for i, y in enumerate(piers[1:-1]):
            with d.at(s * 6.4, y, LOW + 9.8, EAST if s > 0 else WEST):
                f.banner(d, 1.25, 4.0 + 0.8 * hash01(i, s), i + s)
        for y in (74, 82, 98, 106):
            if (s, y) == (-1, 74) or (s < 0 and y == 82):
                continue
            with d.at(s * 13.55, y, LOW):
                f.standing_candles(d, 1.5, COLD if hash01(y, s) > 0.45 else None, y)
    # Colliders for what you would walk into, simpler than what you see.
    w = r.walk
    w.box(0, (ya + yb) / 2, LOW, half * 2, yb - ya, 0.84, "stone", skip="b", cell=99)
    w.box(0, HIGH_TABLE, up, 11.4, 1.15, 0.86, "stone", skip="b", cell=99)
    slope(w, -7, 7, 100.0, LOW, 101.8, up)
    for s in (-1, 1):
        w.face([(s * 6.7, 101.0, LOW), (s * 6.7, 110, LOW), (s * 7.3, 110, LOW + 0.0), (s * 7.3, 101, LOW)][::1 if s < 0 else -1], "stone")
    r.finish(5.0)


def guest(k, n):
    """One of the forty-two who drank, as they fell. No two quite alike."""
    pose = (b.SLUMPED, b.SLUMPED_LEFT, b.FACE_DOWN, b.LEANING_BACK, b.SLUMPED, b.HOLDING)[int(hash01(n, 11) * 5.99)]
    pose = dict(pose)
    turn = pose["head"]
    pose["head"] = (turn[0], turn[1], turn[2] * (1 if hash01(n, 12) > 0.5 else -1))
    dye = ("robe_red", "robe_blue", "robe_ochre", "linen")[int(hash01(n, 13) * 3.99)]
    wear = [("hips", lambda q: b.waist_cloth(q, dye, 0.5, 0.42, 0.2, n))]
    if hash01(n, 14) > 0.35:
        wear.append(("chest", lambda q: b.collar(q, dye)))
    if hash01(n, 15) > 0.7:
        wear.append(("chest", b.necklace))
    skip = ("jaw",) if hash01(n, 16) > 0.8 else ()
    b.lay_dead(k, pose, wear, skip)


# --- 5. the kitchen, 6. the larder, 7. what moved in ------------------------------------------------------------------
def kitchen():
    r = Room("kitchen", 400)
    k, d, room = r.shell, r.dress, (-34, -18, 82, 98)
    spring, apex = LOW + 3.0, LOW + 7.4
    four_walls(k, room, LOW, apex, doors=[("e", 90, 3.0, 2.6, 4.2, 0), ("w", 94.5, 2.6, 2.3, 3.3, 1.0)])
    with k.at(-26, 0, 0):
        vault(k, 82, 98, 8, spring, apex, STONE, 2.2, 6)
        for y in (82.4, 87.3, 92.7, 97.6):
            rib(k, y, 8, spring, apex, 0.6, 0.35, TRIM, 6, LOW)
    flat_floor(k, -34, -18, 82, 98, LOW, FLOOR, 2.2)
    for y in (85.0, 89.8):
        with k.at(-33.98, y, LOW, WEST):
            f.oven(k)
    with k.at(-26.2, 90, LOW):
        f.cauldron(k, 0.85)
        f.spill(d, -25.0, 91.3, LOW + 0.01, 0.7, 3)
    # The long bench under the south wall: hemlock being stripped, and too much of it.
    with k.at(-25.5, 83.3, LOW, 90):
        f.table(k, 1.1, 7.5, 0.92, "old_oak", None, 3)
    top = LOW + 0.925
    for i in range(6):
        with d.at(-28.6 + i * 1.15, 83.3, top):
            for j in range(5):
                a = hash01(i, j) * 3
                d.beam((0.3 * hash01(j, i), 0.2 * hash01(i, j, 3) - 0.1, 0.02), (0.3 * hash01(j, i) + 0.25 * math.cos(a), 0.25 * math.sin(a), 0.02), 0.014, 0.014, "dried_leaf")
                d.lathe(0.3 * hash01(j, i) + 0.25 * math.cos(a), 0.25 * math.sin(a), [(0.0, 0.0), (0.035, 0.015), (0.0, 0.03)], 5, "bone", tone=0.8)
    with d.at(-22.7, 83.3, top):
        d.lathe(0, 0, [(0.09, 0), (0.07, 0.04), (0.14, 0.18), (0.15, 0.20), (0.12, 0.20), (0.0, 0.08)], 10, "tomb_stone", tone=0.8)
        d.beam((0.02, 0, 0.10), (0.14, 0.03, 0.34), 0.05, 0.05, "tomb_stone")
    for i in range(9):
        with d.at(-32.0 + i * 1.45, 84.4 + 0.5 * (i % 2), LOW + 4.6):
            f.hanging_herbs(d, i, i != 3 and i != 6, 0.75)
    d.beam((-33, 84.6, LOW + 4.65), (-19, 84.6, LOW + 4.65), 0.09, 0.09, "timber")
    # Pans in a row by size; the gap is where the big one hung.
    d.beam((-18.35, 84.0, LOW + 2.35), (-18.35, 87.6, LOW + 2.35), 0.05, 0.05, "iron")
    for i in range(5):
        with d.at(-18.33, 84.3 + i * 0.7, LOW + 2.3, EAST):
            if i != 3:
                s = 0.30 - 0.035 * i
                d.beam((0, -0.03, 0), (0, -0.03, -0.42), 0.035, 0.025, "iron")
                with d.at(0, -0.05, -0.42 - s, 0, Matrix.Rotation(math.radians(90), 4, "X")):
                    d.lathe(0, 0, [(0.0, 0.05), (s * 0.9, 0.05), (s, -0.02), (s * 0.95, -0.02), (0.0, 0.0)], 12, "iron", tone=0.6)
    for x, y, turn, kind in ((-19.2, 96.6, 0, "barrel"), (-20.1, 97.0, 0, "barrel"), (-19.4, 95.6, 0, "barrel"), (-23.6, 97.2, 0, "sack"), (-24.4, 97.0, 40, "sack"), (-22.9, 96.6, 80, "sack"), (-32.9, 97.0, 10, "crate"), (-32.6, 82.9, 0, "sack")):
        with k.at(x, y, LOW, turn):
            f.barrel(k) if kind == "barrel" else f.crate(k) if kind == "crate" else f.sack(k, x)
    with k.at(-28.6, 97.7, LOW):
        f.shelf(k, 3.2, 5)
    with d.at(-20.3, 88.0, LOW, 0):  # a small table by the door, one tray, forty-four rings on it
        f.table(d, 1.0, 1.4, 0.9, "old_oak", None, 2)
        for i in range(44):
            x, y = -0.42 + 0.084 * (i % 11), -0.24 + 0.15 * (i // 11)
            d.lathe(x, y, [(0.034, 0.912), (0.026, 0.914)], 7, "stain", tone=0.7)
    for i, (x, y) in enumerate(((-18.5, 92.6), (-18.6, 97.4), (-33.4, 92.3))):
        with d.at(x, y, LOW):
            f.standing_candles(d, 1.3, COLD if i < 2 else None, i)
    r.walk.box(-26.2, 90, LOW, 1.9, 1.9, 2.0, "stone", skip="b", cell=99)
    r.finish(4.0)


def larder():
    r = Room("larder", 430)
    k, d = r.shell, r.dress
    y0, y1, deep = 92.2, 96.8, -14.0
    # A cellar running down and west, its far end broken through into something older.
    with k.at(-35, 94.5, 0, 90):  # along the new +y, which is west
        sloped_vault(k, 0, LOW, 2, LOW, 2.3, 2.4, 4.0, STONE)
        sloped_vault(k, 2, LOW, 13, deep, 2.3, 2.4, 4.0, STONE)
        flat_floor(k, -2.3, 2.3, 0, 2, LOW, FLOOR)
        k.panel((-2.3, 2, LOW), (2.3, 2, LOW), (2.3, 13, deep), (-2.3, 13, deep), FLOOR, 2.0, 0.4)
        for y, z in ((2.0, LOW), (7.5, LOW - 2.0), (12.6, deep + 0.1)):
            with k.at(0, 0, z):
                rib(k, y, 2.3, 2.4, 4.0, 0.4, 0.22, TRIM, 5, 0.0)
        with k.at(0, 0, 0, 180):  # closes the wall round the kitchen door
            wall(k, -2.3, 2.3, LOW, LOW + 4.0, STONE, [Opening(0, 2.6, LOW + 2.3, LOW + 3.3, LOW)], 2)
        for i in range(5):
            y = 2.8 + 2.0 * i
            z = LOW + (deep - LOW) * (y - 2) / 11
            with k.at(1.85, y, z - 0.12, 20 * i):
                f.barrel(k, 0.95, 0.34)
            if i not in (1, 3):
                with k.at(-1.85, y + 0.4, z - 0.1, 90):
                    f.crate(k, 0.7, 0.6, 0.5) if i % 2 else f.sack(k, i)
            with d.at(-0.9 + 0.5 * (i % 3), y + 0.6, z + 3.15):
                f.meat_hook(d, 0.75, i != 2, i)
        for i in range(6):  # webs thicken as you go down
            y = 5.5 + 1.35 * i
            z = LOW + (deep - LOW) * (y - 2) / 11
            s = 1 if i % 2 else -1
            f.web(d, [(s * 2.25, y - 0.8, z + 1.4 + 0.2 * i), (s * 2.25, y + 0.9, z + 1.0), (s * 0.4, y + 0.3, z + 3.6), (s * 1.6, y - 0.6, z + 3.0)], 0.15)
    r.finish(3.4)


NEST = (-61.0, 94.5, -14.0)


def nest():
    r = Room("nest", 460)
    k, d = r.shell, r.dress
    x, y, z = NEST
    cavern(k, x, y, z, 13.5, 12.5, 11.0, ROCK, ROCK, 30, 9, 0.22, 0.13, 2.0, [(0, 16, 4.2)])
    # Rock closing the seam between the cellar and the cave: a face round the cellar's mouth, a
    # floor under both, and boulders over the join.
    mouth = Opening(0, 4.6, z + 2.4, z + 4.0, z, 6)
    with k.at(-35 - 13.3, y, 0, -90):
        wall(k, -5.2, 5.2, z - 0.6, z + 7.5, ROCK, [mouth], 3.0, 0.35)
        lining(k, mouth.outline(), 0.4, ROCK, 2.0, 0.35)
        for s in (-1, 1):
            side = [(s * 5.2, 0, z - 0.6), (s * 5.2, -0.8, z - 0.6), (s * 5.2, -0.8, z + 7.5), (s * 5.2, 0, z + 7.5)]
            k.face(side if s > 0 else side[::-1], ROCK, tone=0.35)
    k.panel((-50.6, y - 5.2, z - 0.03), (-47.8, y - 5.2, z - 0.03), (-47.8, y + 5.2, z - 0.03), (-50.6, y + 5.2, z - 0.03), ROCK, 3.0, 0.35)
    for i in range(16):
        a = math.pi * i / 15
        boulder(k, x + 13.2 + 0.7 * hash01(i, 1), y - math.cos(a) * 3.5, z + 0.3 + math.sin(a) * 4.9, 1.5, 1.3, 1.3, ROCK, i * 1.3, 0.3, 4)
    for i in range(11):  # stones and stumps of columns
        a, q = math.radians(35 + 290 * hash01(i, 2)), 6.5 + 5 * hash01(i, 3)
        s = 0.5 + 0.9 * hash01(i, 4)
        boulder(k, x + math.cos(a) * q, y + math.sin(a) * q, z + s * 0.2, s, s * 0.9, s * (0.6 + 1.2 * hash01(i, 5)), ROCK, i + 30, 0.35, 4)
    for i in range(9):  # stalactites
        a, q = TAU * hash01(i, 6), 2 + 7 * hash01(i, 7)
        px, py = x + math.cos(a) * q, y + math.sin(a) * q
        long = 1.6 + 2.6 * hash01(i, 8)
        k.lathe(px, py, [(0.0, z + 9.6 - q * 0.28 - long), (0.16, z + 9.6 - q * 0.28 - long * 0.6), (0.5, z + 11.2 - q * 0.28)], 7, ROCK)
    for i in range(12):
        a, q = math.radians(40 + 280 * i / 11), 9.2 + 2.0 * hash01(i, 9)
        with d.at(x + math.cos(a) * q, y + math.sin(a) * q, z + 0.05, 60 * i):
            f.egg_sac(d, 0.30 + 0.28 * hash01(i, 10), i)
    for i in range(16):
        a = math.radians(30 + 300 * i / 15)
        c, s = math.cos(a), math.sin(a)
        q, lift = 10.6, 1.5 + 3.5 * hash01(i, 12)
        t = Vector((-s, c, 0)) * (1.6 + 1.2 * hash01(i, 13))
        m = Vector((x + c * q, y + s * q, z + lift))
        f.web(d, [m - t + Vector((0, 0, -1.6)), m + t + Vector((0, 0, -1.3)), m + t * 0.8 + Vector((-c * 1.6, -s * 1.6, 2.2)), m - t * 0.8 + Vector((-c * 1.2, -s * 1.2, 2.6))], 0.25)
    for i, (a, q, up, tall) in enumerate(((150, 8.0, 0.9, 1.6), (205, 9.0, 0.0, 1.75), (250, 7.6, 1.6, 1.1), (118, 9.5, 0.2, 1.5), (285, 9.3, 2.2, 1.3))):
        a = math.radians(a)
        px, py = x + math.cos(a) * q, y + math.sin(a) * q
        with d.at(px, py, z + up, 40 * i):
            f.cocoon(d, tall, 0.30, i)
        d.beam((px, py, z + up + tall * 1.25), (px + 0.2, py, z + 9.4 - q * 0.3), 0.03, 0.03, "silk")
    # The second of the three got as far as the back wall. The queen's cup was in the bag.
    with d.at(x - 9.4, y + 3.2, z + 0.02, -80):
        with d.at(0, 0, 0):
            body_of_a_thief(d, {**b.SAT_AGAINST_WALL, "head": (24, 14, -20)}, 2)
        f.web(d, [(-0.5, 0.75, 0.05), (0.5, 0.80, 0.05), (0.45, 0.15, 0.95), (-0.45, 0.15, 0.95)], -0.12)
    with d.at(x + 2.0, y - 6.5, z):
        f.bone_heap(d, 26, 1.1, 5)
    with d.at(x - 5.5, y - 6.8, z):
        f.bone_heap(d, 18, 0.9, 9)
    r.finish(5.0)


# --- 8. the crypt, 9. the mason's room -------------------------------------------------------------------------------------
def coffin_niche(k, d, wide=1.15, tall=2.25, seed=0, dead=False, small=False):
    """An upright niche in a wall facing -y at the frame's origin, with its plaque."""
    tall = tall * (0.62 if small else 1)
    wide = wide * (0.72 if small else 1)
    o = Opening(0, wide, tall * 0.78, tall, 0.12, 4)
    lining(k, o.outline(), 0.75, STONE, 9, 0.35)
    wall(k, o.left, o.right, 0.12, tall, DARK, (), 9, 0.3, 0.75)
    flat_floor(k, o.left, o.right, 0, 0.75, 0.12, STONE)
    moulding(k, o.outline(), [(0, 0), (0, 0.09), (0.13, 0.09), (0.13, 0)], TRIM, 0.75)
    with d.at(0, 0, tall + 0.24):
        f.plaque(d, wide * 0.86, seed)
    if dead:
        with d.at(0, 0.42, 0.13, 180):
            b.lay_dead(d, {"head": (-14, 0, 10 * (hash01(seed) - 0.5)), "jaw": (-8, 0, 0), "upper_arm_r": (26, -4, 0), "lower_arm_r": (104, 0, 52), "upper_arm_l": (26, 4, 0), "lower_arm_l": (104, 0, -52)},
                       [("hips", lambda q: b.waist_cloth(q, "linen", 0.4, 0.4, 0.2, seed))])
    return o


CRYPT = (18, 46, 79, 101)
# Niches whose sleepers step out, as (wall, position). The rest are scenery, and most are empty.
WAKING = {("n", 23.0), ("n", 35.8), ("s", 26.2), ("s", 32.6), ("A", 29.4), ("B", 26.2)}


def crypt():
    r = Room("crypt", 500)
    k, d = r.shell, r.dress
    x0, x1, y0, y1 = CRYPT
    high = LOW + 5.6
    walls = {"n": [], "s": []}
    for which in "ns":
        gap = 32.0 if which == "n" else 40.0
        for i in range(8):
            x = 19.8 + 3.2 * i
            if abs(x - gap) > 2.4 and x < 44:
                walls[which].append(round(x, 1))
    for which in "nesw":
        frame, sign = side(CRYPT, which)
        with k.at(*frame):
            holes = []
            if which in walls:
                for x in walls[which]:
                    small = which == "s" and x < 24
                    with k.at(sign * x, 0, LOW), d.at(*frame), d.at(sign * x, 0, LOW):
                        o = coffin_niche(k, d, seed=int(x * 10), dead=hash01(x, 3) > 0.5 and (which, x) not in WAKING, small=small)
                    holes.append(Opening(sign * x, o.right - o.left, LOW + o.curve[0][1], LOW + o.apex, LOW + 0.12, 4))
                gap = 32.0 if which == "n" else 40.0
                door = Opening(sign * gap, 2.8, LOW + 2.6, LOW + 3.8, LOW, 6)
                lining(k, door.outline(), 4.6 if which == "n" else 2.0, STONE, 2.2)
                flat_floor(k, door.left, door.right, 0, 4.6 if which == "n" else 2.0, LOW, FLOOR)
                moulding(k, door.outline(), [(0, 0), (0, 0.16), (0.32, 0.16), (0.32, 0)], TRIM, 0.7)
                holes.append(door)
            if which == "w":
                door = Opening(90, 3.0, LOW + 2.6, LOW + 4.2, LOW, 6)
                moulding(k, door.outline(), [(0, 0), (0, 0.16), (0.32, 0.16), (0.32, 0)], TRIM, 0.7)
                holes.append(door)
            a, c = (x0, x1) if which in "ns" else (y0, y1)
            a, c = (a, c) if sign > 0 else (-c, -a)
            wall(k, a, c, LOW, high, STONE, holes, 2.4)
    flat_floor(k, x0, x1, y0, y1, LOW, FLOOR, 2.4)
    flat_ceiling(k, x0, x1, y0, y1, high, STONE, 2.4)
    for x in (24.6, 31.0, 37.4, 42.9):
        k.box(x, 90, high - 0.5, 0.5, 22, 0.5, TRIM, skip="tns", cell=2.4)
    # Two islands of niches, so the room is three aisles.
    for name, ya, yb in (("A", 84.2, 87.4), ("B", 92.6, 95.8)):
        for y, turn in ((ya, 0), (yb, 180)):
            holes = []
            sign = 1 if turn == 0 else -1
            with k.at(0, y, 0, turn):
                for i in range(5):
                    x = round(23.0 + 3.2 * i, 1)
                    with k.at(sign * x, 0, LOW), d.at(0, y, 0, turn), d.at(sign * x, 0, LOW):
                        o = coffin_niche(k, d, seed=int(x * 7 + y), dead=hash01(x, y) > 0.55 and not (turn == (0 if name == "B" else 180) and (name, x) in WAKING))
                    holes.append(Opening(sign * x, o.right - o.left, LOW + o.curve[0][1], LOW + o.apex, LOW + 0.12, 4))
                a, c = (21.2, 37.6) if sign > 0 else (-37.6, -21.2)
                wall(k, a, c, LOW, high, STONE, holes, 2.4)
        for x, turn in ((21.2, EAST), (37.6, WEST)):
            with k.at(x, 0, 0, turn):
                a, c = (-yb, -ya) if turn == EAST else (ya, yb)
                wall(k, a, c, LOW, high, STONE, (), 2.4)
                with k.at((a + c) / 2, -0.02, LOW + 2.4):
                    f.smile(k, 0.75)
    # A gallery across the far end, with steps at both sides.
    up = LOW + 1.7
    k.box(44.6, 90, LOW, 2.8, 13.0, 1.7, STONE, skip="be", cell=2.4, top=FLOOR)
    for y in (83.9, 96.1):
        k.box(43.4, y + (0.6 if y < 90 else -0.6), up, 0.34, 0.34, 1.05, TRIM, skip="b", cell=9)
    k.box(43.4, 90, up, 0.30, 11.0, 0.55, TRIM, skip="b", cell=2.4)
    for i in range(5):
        k.box(43.4, 85.6 + 2.2 * i, up + 0.55, 0.34, 0.9, 0.5, TRIM, skip="b", cell=9)
    with d.at(0, 0, 0):
        stairs(d, 43.4, 46, 79.0, LOW, 83.5, up, "tomb_step", 0.19, 1, sides="w")
        with d.at(0, 180, 0, 180):
            stairs(d, -46, -43.4, 79.0, LOW, 83.5, up, "tomb_step", 0.19, 1, sides="e")
    slope(r.walk, 43.4, 46, 79.0, LOW, 83.5, up, drop=0.05)
    r.walk.face([(43.4, 83.5, LOW), (43.4, 79.0, LOW), (43.4, 83.5, up)], "stone")
    with r.walk.at(0, 180, 0, 180):
        slope(r.walk, -46, -43.4, 79.0, LOW, 83.5, up, drop=0.05)
        r.walk.face([(-43.4, 79.0, LOW), (-43.4, 83.5, LOW), (-43.4, 83.5, up)], "stone")
    for i in range(9):
        x, y = 19.5 + 26 * hash01(i, 51), (81.5, 90, 98.4)[i % 3] + 1.2 * (hash01(i, 52) - 0.5)
        if x > 42:
            continue
        with d.at(x, y, LOW):
            f.urn(d, 0.6 + 0.3 * hash01(i, 53), i) if i % 2 else f.rubble(d, 7, 0.6, 0.18, seed=i)
    for i, (x, y) in enumerate(((20.2, 84.0), (20.2, 96.0), (38.6, 85.8), (38.6, 94.2), (42.6, 90))):
        with d.at(x, y, LOW):
            f.standing_candles(d, 1.35, COLD if i in (0, 3, 4) else None, i)
    r.finish(3.6)


def workshop():
    r = Room("workshop", 540)
    k, d, room = r.shell, r.dress, (34, 47, 65, 77)
    four_walls(k, room, LOW, LOW + 5.4, doors=[("n", 40, 2.8, 2.6, 3.8, 0), ("s", 42, 2.0, 2.0, 2.7, 0.6)])
    flat_floor(k, 34, 47, 65, 77, LOW, FLOOR, 2.2)
    flat_ceiling(k, 34, 47, 65, 77, LOW + 5.4, ROCK, 2.2)
    for x in (37.2, 43.8):
        k.box(x, 71, LOW + 4.9, 0.4, 12, 0.5, "timber", skip="tns", cell=9)
    # The king again, twice life size. Somebody has taken a chisel to the face.
    with k.at(36.4, 71.2, LOW, 60):
        k.box(0, 0, 0, 1.9, 1.6, 0.7, STONE, skip="b", cell=2)
        with k.at(0, 0, 0.7, 180, Matrix.Scale(1.9, 4)):
            f.lay_flesh(k, f.fused([((0, 0, 0.05), 0.30, (0, 0, 0.75), 0.22), ((-0.22, 0, 0.95), 0.13, (0.22, 0, 0.95), 0.13), ((0, 0, 0.80), 0.24, (0, 0, 1.0), 0.20),
                                    ((0, 0.01, 1.05), 0.09, (0, 0.02, 1.25), 0.13), ((0, 0.02, 1.25), 0.135, (0, 0.03, 1.33), 0.125), ((-0.30, 0.02, 0.92), 0.10, (-0.20, 0.20, 0.55), 0.08), ((0.30, 0.02, 0.92), 0.10, (0.20, 0.20, 0.55), 0.08)],
                                   voxel=0.035, smooth=2, faces=1100, press=lambda p, n: p + n * (0.018 * __import__("numpy").sin(__import__("numpy").arctan2(p[:, 1], p[:, 0]) * 11) * (p[:, 2] < 0.75))[:, None]), "statue_stone", 0.5)
            for i in range(12):
                boulder(k, 0.12 * (hash01(i, 1) - 0.5), 0.135, 1.27 + 0.16 * (hash01(i, 2) - 0.5), 0.035, 0.02, 0.03, DARK, i, 0.4, 2)
    with k.at(36.8, 71.4, LOW, 62):
        f.scaffold(k, 2.8, 2.5)
    with d.at(37.8, 71.0, LOW):
        f.rubble(d, 16, 1.4, 0.16, "statue_stone", 4)
    with k.at(44.6, 74.6, LOW, 90):
        f.table(k, 1.1, 2.6, 0.9, "old_oak", None, 2)
        with d.at(44.6, 74.6, LOW + 0.905):
            f.tools(d)
            with d.at(-0.5, 0.1, 0):
                f.candle_cluster(d, 7, 0.12, 3, WARM, 0.0)
    for i, (x, y, w, h, t) in enumerate(((45.6, 67.0, 1.2, 0.8, 8), (45.4, 68.4, 1.1, 0.7, -5), (45.7, 67.4, 1.0, 0.65, 20), (35.2, 66.2, 1.2, 0.7, 14), (35.4, 67.6, 0.9, 0.7, 40))):
        with k.at(x, y, LOW + (0.8 if i == 2 else 0), t):
            k.box(0, 0, 0, w, 0.9, h, STONE, skip="b", cell=9, tone=0.8)
    # His own niche, cut last and cut best. He sat down in it to wait.
    with k.at(47, 71.2, LOW, EAST), d.at(47, 71.2, LOW, EAST):
        coffin_niche(k, d, 1.5, 2.5, 77)
        with d.at(0, -0.30, 0.0, 180):
            b.lay_dead(d, b.SAT_AGAINST_WALL, [("chest", lambda q: b.collar(q, "leather")), ("hips", lambda q: b.waist_cloth(q, "leather", 0.5, 0.3, 0.05, 4))])
    with d.at(40.6, 66.6, LOW):  # small bare footprints of wax and dust lead to the wall
        for i in range(6):
            with d.at(0.24 * i + 0.1, -0.16 * i + 0.14 * (i % 2), 0.006, -52):
                d.face([(-0.030, -0.09, 0), (0.030, -0.09, 0), (0.038, 0.05, 0), (0, 0.10, 0), (-0.038, 0.05, 0)], "wax", tone=0.4)
    r.finish(3.4)


# --- 10. the chapel --------------------------------------------------------------------------------------------------------------
CHAPEL = (32.0, 115.4, 9.8)


def chapel():
    r = Room("chapel", 580)
    k, d = r.shell, r.dress
    cx, cy, a = CHAPEL
    n = 8
    half = a * math.tan(math.pi / n)
    high = LOW + 7.0
    for i in range(n):
        bearing = 360.0 * i / n  # outward direction, 0 = north
        t = math.radians(bearing)
        x, y = cx + math.sin(t) * a, cy + math.cos(t) * a
        with k.at(x, y, 0, -bearing):
            holes = []
            if i == 4:
                door = Opening(0, 2.8, LOW + 2.6, LOW + 3.8, LOW, 6)
                moulding(k, door.outline(), [(0, 0), (0, 0.16), (0.32, 0.16), (0.32, 0)], TRIM, 0.7)
                holes = [door]
            else:  # tall blind windows, glazed with something that is not daylight
                w = Opening(0, 1.7, LOW + 4.4, LOW + 6.0, LOW + 1.9, 5)
                lining(k, w.outline(), 0.6, STONE, 9)
                wall(k, w.left, w.right, w.sill, w.apex, "ghost_glass" if i in (0, 1, 7) else DARK, (), 1.0, 0.5, 0.6)
                moulding(k, w.outline(), [(0, 0), (0, 0.14), (0.24, 0.14), (0.24, 0)], TRIM, 0.75)
                k.box(0, 0.3, LOW + 1.9, 0.10, 0.12, 3.9, TRIM, cell=9)
                for z in (0.9, 1.9, 2.8):
                    k.box(0, 0.3, LOW + 1.9 + z, 1.7, 0.12, 0.09, TRIM, cell=9)
                holes = [w]
            wall(k, -half, half, LOW, high, STONE, holes, 2.2)
            cornice(k, -half, half, high - 0.4, [(0, 0), (0.1, 0.3), (0.4, 0.3), (0.5, 0.0)], TRIM)
            # One web of the dome.
            rows = 5
            for j in range(rows):
                f0, f1 = j / rows, (j + 1) / rows
                q0, q1 = math.cos(f0 * math.pi / 2) ** 0.8, math.cos(f1 * math.pi / 2) ** 0.8 if j < rows - 1 else 0.0
                z0, z1 = high + 7.5 * math.sin(f0 * math.pi / 2), high + 7.5 * math.sin(f1 * math.pi / 2)
                quad = [(-half * q0, a * (1 - q0) * -1, z0), (half * q0, a * (1 - q0) * -1, z0), (half * q1, a * (1 - q1) * -1, z1), (-half * q1, a * (1 - q1) * -1, z1)]
                k.face(quad if q1 > 0 else quad[:3], STONE, tone=0.45)
        t += math.pi / n
        px, py = cx + math.sin(t) * (a / math.cos(math.pi / n) - 0.45), cy + math.cos(t) * (a / math.cos(math.pi / n) - 0.45)
        pillar(k, px, py, LOW, high, 0.34, STONE, TRIM, 8, 0.7, 0.8)
    ring = [(cx + math.sin(TAU * i / 8 + math.pi / 8) * a / math.cos(math.pi / 8), cy + math.cos(TAU * i / 8 + math.pi / 8) * a / math.cos(math.pi / 8)) for i in range(8)]
    for i in range(8):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % 8]
        for j in range(4):
            g, h = j / 4, (j + 1) / 4
            q = [(cx + (ax - cx) * g, cy + (ay - cy) * g, LOW), (cx + (bx - cx) * g, cy + (by - cy) * g, LOW), (cx + (bx - cx) * h, cy + (by - cy) * h, LOW), (cx + (ax - cx) * h, cy + (ay - cy) * h, LOW)]
            k.face(q[1:] if j == 0 else q, FLOOR, [(p[0], p[1]) for p in (q[1:] if j == 0 else q)], 0.5)
    # The altar, three steps up, and a stain down the front of it.
    ay = cy + 6.4
    for i in range(3):
        k.box(cx, ay + 0.3, LOW + 0.18 * i, 6.0 - i * 0.7, 4.2 - i * 0.6, 0.18, TRIM, skip="b", cell=2.2, tone=0.5 + 0.1 * i)
    k.box(cx, ay + 0.6, LOW + 0.54, 2.6, 1.0, 1.0, STONE, skip="b", cell=1.2, tone=0.6)
    k.box(cx, ay + 0.6, LOW + 1.54, 2.9, 1.2, 0.14, TRIM, cell=1.5, tone=0.85)
    with k.at(cx, ay + 0.10, LOW + 1.05):
        f.badge(k, "sun", 0.36)
    f.spill(d, cx + 0.5, ay + 0.35, LOW + 1.685, 0.26, 8)
    for s in (-1, 1):
        with d.at(cx + s * 1.1, ay + 0.8, LOW + 1.68):
            f.candelabrum(d, 0.7, 2, COLD)
    for i in range(6):  # pews, shoved aside
        x, y = cx + (-1 if i % 2 else 1) * (3.6 + 1.6 * hash01(i, 2)), cy - 4.6 + 2.6 * (i // 2)
        with k.at(x, y, LOW, 90 * hash01(i, 3) - 45):
            k.box(0, 0, 0.40, 2.2, 0.42, 0.07, "old_oak", cell=9)
            k.box(0, 0.20, 0.40, 2.2, 0.06, 0.62, "old_oak", cell=9)
            for q in (-0.95, 0.95):
                k.box(q, 0, 0, 0.08, 0.42, 0.42, "old_oak", cell=9)
    slope(r.walk, cx - 3.4, cx + 3.4, ay - 2.4, LOW, ay - 1.2, LOW + 0.54)
    r.finish(5.0)


# --- 11. the way she nearly got out ----------------------------------------------------------------------------------------------------
WREN_PATH = [(42, 64.6, -10, 1.05, 2.5), (42.4, 62.5, -10, 1.08, 2.5), (43, 59.5, -9.6, 1.05, 2.5), (41, 54.5, -9.0, 1.02, 2.5), (38, 50.5, -8.5, 1.08, 2.5), (36.6, 47.6, -8.3, 1.8, 2.5),
             (36, 45, -8.2, 2.5, 2.8), (36.2, 42.4, -8.1, 1.8, 2.5), (37.4, 39.0, -7.5, 1.08, 2.5), (39, 34.5, -6.5, 1.02, 2.5), (37.2, 28, -4.9, 1.02, 2.5), (33.4, 21.5, -3.2, 1.02, 2.5),
             (31.2, 14, -1.3, 1.05, 2.5), (30.2, 8.6, -0.1, 1.08, 2.5), (30, 6.2, 0.0, 1.2, 2.5), (30, 4.0, 0.0, 1.15, 2.5), (30, 1.0, 0.0, 1.08, 2.5)]


def wrens_tunnel():
    r = Room("wrens_tunnel", 620)
    k, d = r.shell, r.dress
    tunnel(k, WREN_PATH, ROCK, ROCK, 14, 0.16, 0.6, 1.3, 3.0, 0.42)
    for i in range(14):  # props she made from table legs
        if i in (2, 8, 11):
            j = {2: 2, 8: 8, 11: 10}[i]
            x, y, z, half, tall = WREN_PATH[j]
            for s in (-1, 1):
                d.beam((x + s * half * 0.72, y, z - 0.05), (x + s * half * 0.66, y, z + tall * 0.86), 0.10, 0.10, "old_oak")
            d.beam((x - half * 0.8, y, z + tall * 0.88), (x + half * 0.8, y, z + tall * 0.86), 0.12, 0.11, "old_oak", up=(0, 1, 0))
    # Her room: a bed of other people's cloaks, and the days counted on the wall.
    cx, cy, cz = 36, 45, -8.2
    with d.at(cx - 1.35, cy + 0.2, cz + 0.05, 8):
        d.box(0, 0, 0, 0.95, 1.7, 0.10, "robe_blue", cell=0.6, tone=0.4)
        d.box(0.03, 0.05, 0.09, 0.85, 1.5, 0.07, "linen", cell=0.6, tone=0.5)
        d.box(0, 0.62, 0.15, 0.5, 0.32, 0.13, "robe_ochre", cell=9, tone=0.6)
        with d.at(0.12, 0.42, 0.20, 25):  # a doll knotted out of a napkin
            f.pebble(d, (0, 0.10, 0.03), ((0.035, 0, 0), (0, 0.04, 0), (0, 0, 0.035)), "linen", 0.8, 7, 4)
            d.lathe(0, 0, [(0.05, 0.0), (0.03, 0.03), (0.0, 0.05)], 6, "robe_red", tone=0.5)
            d.beam((-0.07, 0.03, 0.03), (0.07, 0.03, 0.03), 0.022, 0.022, "linen")
    with d.at(cx + 1.3, cy - 0.5, cz + 0.05):
        d.box(0, 0, 0, 0.6, 0.45, 0.32, "crate", cell=9)
        with d.at(0, 0, 0.33):
            f.candle_cluster(d, 11, 0.20, 6, WARM, 0.0)
        f.cup(d, 0.22, 0.12, 0.33, "empty", "pewter")
    for side_, turn, count in ((1, EAST, 15), (-1, WEST, 11)):  # each a week
        with d.at(cx + side_ * 2.02, cy + 0.2, cz + 1.0, turn):
            for i in range(count):
                x, z = -0.9 + 0.34 * (i % 5), 0.62 - 0.26 * (i // 5)
                for j in range(6):
                    d.beam((x + 0.036 * j, -0.05, z), (x + 0.036 * j + 0.008, -0.05, z + 0.17), 0.012, 0.03, "bone", up=(0, 1, 0), tone=0.8)
                d.beam((x - 0.025, -0.05, z + 0.03), (x + 0.215, -0.05, z + 0.14), 0.012, 0.03, "bone", up=(0, 1, 0), tone=0.8)
    # And here. One arm's length from the outside, in her shoes.
    x, y, z = 30.0, 5.4, 0.02
    with d.at(x + 0.28, y + 0.35, z, 200):
        b.lay_dead(d, {**b.CURLED, "head": (-6, 0, 16)}, [("hips", lambda q: b.waist_cloth(q, "robe_ochre", 0.6, 0.42, 0.08, 6)), ("chest", lambda q: b.collar(q, "robe_ochre", 0.6))], ("foot_r", "foot_l"))
    with d.at(x + 0.10, y - 0.30, z, 200):
        f.shoes(d, 1, 0.92, 3)
    with d.at(x - 0.5, y + 0.6, z):
        f.candle_cluster(d, 5, 0.10, 4, WARM, 0.0)
    r.finish(2.2)


# --- 12. the bell shaft ----------------------------------------------------------------------------------------------------------------------
SHAFT = (0.0, 126.0, 12.0, 8.3)  # centre, wall radius, inner edge of the stair
TURNS = 2.0


def shaft_height(turned):
    """Height of the stair after turning this many degrees from the way in. Each half turn ends in a landing."""
    share = max(0.0, min(turned / (360 * TURNS), 1.0)) * 4
    whole, part = int(share), share - int(share)
    return LOW + (HIGH - LOW) * (whole + min(part / 0.80, 1.0)) / 4 if whole < 4 else HIGH


def bell_shaft():
    r = Room("bell_shaft", 660)
    k, d, w = r.shell, r.dress, r.walk
    cx, cy, big, small = SHAFT
    sides, top = 40, HIGH + 17
    # The way in from the feast hall, and out again at the top.
    for z, half, high, y0 in ((LOW, 2.2, (4.6, 7.2), 111.2), (HIGH, 1.7, (3.2, 5.0), 110.0)):
        o = Opening(0, half * 2, z + high[0], z + high[1], z, 6)
        face = cy - big + 0.24  # a flat surround, set just proud of the round wall
        lining(k, o.outline(), face - y0, STONE, 2.0, 0.4, y0)
        flat_floor(k, -half, half, y0, face, z, FLOOR)
        with k.at(0, face, 0, 180):
            wall(k, -2.5, 2.5, z, z + 8.2 if z == LOW else z + 6.0, STONE, [o], 2.0, 0.4)
            arch_orders(k, o, [(0.32, 0.12), (0.42, 0.16)], TRIM)
    # The hall's dais is three steps higher than the shaft, so the way through slopes down.
    k.panel((-2.2, 109.9, LOW + 0.6), (2.2, 109.9, LOW + 0.6), (2.2, 113.6, LOW), (-2.2, 113.6, LOW), FLOOR, 2.0, 0.5)
    for i in range(sides):
        a0, a1 = -90 + 360 * i / sides, -90 + 360 * (i + 1) / sides
        p0, p1 = [(cx + math.cos(math.radians(a)) * big, cy + math.sin(math.radians(a)) * big) for a in (a0, a1)]
        u0, u1 = math.radians(a0) * big, math.radians(a1) * big
        middle = (a0 + a1) / 2
        doors = []
        aside = min(abs(middle + 90), abs(middle - 270))  # degrees round from the doorways
        off = big * math.sin(math.radians(aside))
        if aside < 30:
            if off < 2.4:
                doors.append((LOW, LOW + 7.0 - 0.5 * off))
            if off < 1.9:
                doors.append((HIGH, HIGH + 4.6 - 0.4 * off))
        z = LOW
        for lo, hi in doors + [(top, top)]:
            n = max(1, round((lo - z) / 2.8))
            for j in range(n):
                za, zb = z + (lo - z) * j / n, z + (lo - z) * (j + 1) / n
                if zb - za > 0.01:
                    k.face([(*p1, za), (*p0, za), (*p0, zb), (*p1, zb)], STONE, [(u1, za), (u0, za), (u0, zb), (u1, zb)], 0.45)
            z = hi
    # A dome of raw rock, and a ledge of ice where the sky gets in.
    for i in range(sides // 2):
        a0, a1 = TAU * i / (sides // 2), TAU * (i + 1) / (sides // 2)
        for j in range(4):
            g = [math.cos(v / 4 * math.pi / 2 * 0.86) for v in (j, j + 1)]
            h = [top + 7 * math.sin(v / 4 * math.pi / 2 * 0.86) for v in (j, j + 1)]
            q = [(cx + math.cos(a) * big * gg, cy + math.sin(a) * big * gg, hh) for a, gg, hh in ((a1, g[0], h[0]), (a0, g[0], h[0]), (a0, g[1], h[1]), (a1, g[1], h[1]))]
            k.face(q, ROCK if j < 3 else "snow", tone=0.4 + 0.3 * hash01(i, j))
    # The bottom: black water, and what has fallen into it.
    for i in range(sides):
        a0, a1 = math.radians(360 * i / sides), math.radians(360 * (i + 1) / sides)
        ring = lambda q, z: [(cx + math.cos(a) * q, cy + math.sin(a) * q, z) for a in (a0, a1)]
        (p0, p1), (q0, q1) = ring(small, LOW), ring(big, LOW)
        k.face([p0, q0, q1, p1], FLOOR, [(p[0], p[1]) for p in (p0, q0, q1, p1)], 0.5)
        (s0, s1) = ring(small, LOW - 0.9)
        k.face([p0, p1, s1, s0], TRIM, tone=0.5)
        k.face([(cx, cy, LOW - 0.9), s0, s1], ROCK, tone=0.3)
    # A few steps back up out of it, for whoever falls in.
    rim = cy - small * math.cos(math.radians(9))
    w.face([(-1.35, rim - 0.12, LOW), (1.35, rim - 0.12, LOW), (1.35, rim + 1.8, LOW - 0.9), (-1.35, rim + 1.8, LOW - 0.9)], "stone")
    for i in range(4):
        d.box(0, rim + 0.22 + 0.44 * i, LOW - 0.95, 2.7, 0.44, 0.95 - 0.12 - 0.21 * i, "tomb_step", skip="b", cell=2.0, tone=0.5)
    # The stair itself: a ribbon of slabs, with a kerb that has lost some of its stones.
    step = 4.0
    count = int(360 * TURNS / step) + 4  # the last landing carries on right across the doorway
    for i in range(count):
        t0, t1 = i * step, (i + 1) * step
        a0, a1 = math.radians(-90 + t0), math.radians(-90 + t1)
        z0, z1 = shaft_height(t0), shaft_height(t1)
        pt = lambda a, q, z: (cx + math.cos(a) * q, cy + math.sin(a) * q, z)
        if t0 >= 12 or True:
            slab = [pt(a0, small, z0), pt(a0, big + 0.1, z0), pt(a1, big + 0.1, z1), pt(a1, small, z1)]
            w.face(slab, "stone")
            if abs(z1 - z0) > 0.02:  # steps, two to a slab
                for j in range(3):
                    b0, b1 = a0 + (a1 - a0) * j / 3, a0 + (a1 - a0) * (j + 1) / 3
                    h0, h1 = z0 + (z1 - z0) * j / 3, z0 + (z1 - z0) * (j + 1) / 3
                    d.face([pt(b0, small, h0), pt(b0, big, h0), pt(b0, big, h1), pt(b0, small, h1)], "tomb_step", tone=0.25)
                    d.face([pt(b0, small, h1), pt(b0, big, h1), pt(b1, big, h1), pt(b1, small, h1)], "tomb_step", [(p[0], p[1]) for p in (pt(b0, small, h1), pt(b0, big, h1), pt(b1, big, h1), pt(b1, small, h1))], 0.55 + 0.1 * (j % 2))
            else:
                d.face(slab, FLOOR, [(p[0], p[1]) for p in slab], 0.6)
            if t0 <= 40 and z1 > LOW:  # solid down to the floor at first
                k.face([(*slab[0][:2], LOW), (*slab[3][:2], LOW), slab[3], slab[0]][::-1], TRIM, tone=0.5)
                if t1 > 40:  # and closed off behind, where there is room to walk underneath
                    k.face([(*slab[3][:2], LOW), (*slab[2][:2], LOW), slab[2], slab[3]][::-1], TRIM, tone=0.4)
            if i == count - 1:  # the far end of the last landing has a kerb of its own
                for q, turn in ((0.0, False), (0.022, True)):
                    e0, e1 = pt(a1 - q, small, z1 - 0.05), pt(a1 - q, big, z1 - 0.05)
                    end = [e0, e1, (*e1[:2], z1 + 0.42), (*e0[:2], z1 + 0.42)]
                    k.face(end if turn else end[::-1], TRIM, tone=0.6)
                lid = [pt(a1 - 0.022, small, z1 + 0.42), pt(a1 - 0.022, big, z1 + 0.42), pt(a1, big, z1 + 0.42), pt(a1, small, z1 + 0.42)]
                k.face(lid, TRIM, tone=0.8)
                k.face([(*slab[3][:2], z1 - 0.75), (*slab[2][:2], z1 - 0.75), slab[2], slab[3]][::-1], TRIM, tone=0.4)
            if t0 > 40:
                under = [(p[0], p[1], p[2] - 0.75) for p in slab]
                k.face(under[::-1], STONE, tone=0.3)
                k.face([(*slab[0][:2], z0 - 0.75), (*slab[3][:2], z1 - 0.75), slab[3], slab[0]][::-1], TRIM, tone=0.5)
            if hash01(i, 77) > 0.13 and t0 > 20:
                kerb = [pt(a0, small, z0 - 0.05), pt(a1, small, z1 - 0.05), pt(a1, small, z1 + 0.42), pt(a0, small, z0 + 0.42)]
                inner = [pt(a0, small + 0.28, z0 - 0.05), pt(a1, small + 0.28, z1 - 0.05), pt(a1, small + 0.28, z1 + 0.42), pt(a0, small + 0.28, z0 + 0.42)]
                k.face(kerb[::-1], TRIM, tone=0.6)
                k.face(inner, TRIM, tone=0.6)
                k.face([kerb[3], kerb[2], inner[2], inner[3]][::-1], TRIM, tone=0.8)
                k.face([kerb[0], kerb[3], inner[3], inner[0]][::-1], TRIM, tone=0.4)
                k.face([kerb[1], kerb[2], inner[2], inner[1]], TRIM, tone=0.4)
    for i in range(16):  # corbels holding it up, candles beside it
        t = 24 + 43.5 * i
        if t > 360 * TURNS - 10:
            break
        a, z = math.radians(-90 + t), shaft_height(t)
        with d.at(cx + math.cos(a) * (big - 0.35), cy + math.sin(a) * (big - 0.35), z + 1.25, math.degrees(a) + 90):
            d.box(0, 0.05, -0.12, 0.5, 0.4, 0.12, TRIM, cell=9)
            f.candle_cluster(d, 5, 0.12, i, COLD, 0.5)
    # The beam the bell hangs from, and the chain down to it. The bell itself is in tomb.tscn.
    k.box(cx, cy, HIGH + 10.5, big * 2 + 1, 1.1, 1.1, "old_oak", cell=2.4)
    f.chain(d, (cx, cy, HIGH + 10.5), (cx, cy, 2.6), 0.42)
    for s in (-1, 1):
        k.beam((cx + s * 7.5, cy, HIGH + 7.2), (cx + s * 3.0, cy, HIGH + 10.6), 0.7, 0.7, "old_oak")
    for i in range(16):
        a, q = TAU * hash01(i, 31), 6.8 * math.sqrt(hash01(i, 32))
        boulder(d, cx + math.cos(a) * q, cy + math.sin(a) * q, LOW - 0.75, 0.5 + 0.7 * hash01(i, 33), 0.6, 0.45, ROCK, i, 0.3, 3)
    with d.at(cx + 3.2, cy + 3.0, LOW - 0.50, 40):
        b.lay_dead(d, b.SPRAWLED, [("hips", lambda q: b.waist_cloth(q, "robe_blue", 0.4, 0.4, 0.2, 1))])
    r.finish(6.0)


# --- 13. the court of strings, 14. the gifts -----------------------------------------------------------------------------------------------------
# The courtiers he hung up to keep him company, as x, y, facing, pose. The live ones are in tomb.tscn.
COURT = [(-4.6, 107.0, "bow"), (4.6, 105.6, "bow"), (-4.6, 103.0, "dance"), (4.6, 101.4, "bow"), (-4.6, 98.8, "bow"), (4.6, 97.0, "dance"), (-4.6, 94.4, "bow"), (4.6, 92.6, "bow")]
LIVE_COURT = {1, 2, 4, 7}
LATEST = 6  # somebody he has only just hung up


def court():
    r = Room("court", 700)
    k, d, room = r.shell, r.dress, (-9, 9, 89, 110)
    spring, apex = HIGH + 5.6, HIGH + 10.5
    four_walls(k, room, HIGH, apex, doors=[("n", 0, 3.4, 3.2, 5.0, 0), ("s", 0, 3.6, 3.4, 5.2, 1.0)])
    vault(k, 89, 110, 9, spring, apex, STONE, 2.4, 6)
    for y in (89.5, 95.5, 102.5, 109.5):
        rib(k, y, 9, spring, apex, 0.7, 0.45, TRIM, 6, HIGH)
    flat_floor(k, -9, 9, 89, 110, HIGH, FLOOR, 2.4)
    d.panel((-1.6, 90, HIGH + 0.012), (1.6, 90, HIGH + 0.012), (1.6, 109, HIGH + 0.012), (-1.6, 109, HIGH + 0.012), "robe_red", 1.6, 0.6)
    # Every night he lived here is a scratch on these walls.
    for s in (-1, 1):
        with d.at(s * 8.97, 0, HIGH, EAST if s > 0 else WEST):
            for ya, yb in ((90.2, 94.9), (96.1, 101.9), (103.1, 108.9)):
                a, c = (-yb, -ya) if s > 0 else (ya, yb)
                long = (c - a) / 2.3
                d.face([(a, -0.012, 0.6), (c, -0.012, 0.6), (c, -0.012, 2.9), (a, -0.012, 2.9)], "tally", [(0, 0), (long, 0), (long, 1), (0, 1)], 0.7)
    # A lattice of poles overhead, and strings down to every wrist and crown.
    grid = HIGH + 5.0
    for x in (-5.6, -3.6, 3.6, 5.6):
        d.beam((x, 89.4, grid), (x, 109.6, grid), 0.09, 0.09, "timber")
    for y in (92.6, 94.4, 97.0, 98.8, 101.4, 103.0, 105.6, 107.0):
        d.beam((-8.8, y, grid + 0.1), (8.8, y, grid + 0.1), 0.08, 0.08, "timber")
    for i, (x, y, kind) in enumerate(COURT):
        pose = b.BOWING if kind == "bow" else b.DANCING
        turn = -90 if x < 0 else 90
        if i not in LIVE_COURT:
            dye = ("robe_red", "robe_blue", "robe_ochre", "linen")[i % 4]
            with d.at(x, y, HIGH, turn):
                if i == LATEST:  # the third of the three, still in her boots
                    body_of_a_thief(d, pose, 3)
                    at = b.frames(pose)
                else:
                    at = b.lay_dead(d, pose, [("hips", lambda q: b.waist_cloth(q, dye, 0.5, 0.46, 0.1, i)), ("chest", lambda q: b.collar(q, dye)), ("chest", b.necklace), ("head", lambda q: b.circlet(q, "gold", 0))])
                for joint, spot in (("head", (0, -0.02, 1.75)), ("hand_r", b.JOINTS["hand_r"][1]), ("hand_l", b.JOINTS["hand_l"][1]), ("hips", (0, -0.07, 1.0)), ("lower_leg_r", b.JOINTS["lower_leg_r"][1])):
                    p = at[joint] @ Vector(spot)
                    d.beam(tuple(p), (p.x * 1.05, p.y * 1.05, 5.0), 0.012, 0.012, "linen", tone=0.8)
    # Where he actually lived: a narrow bed, a desk, a table for two with a game on it.
    with k.at(-7.6, 91.4, HIGH, 90), d.at(-7.6, 91.4, HIGH, 90):
        f.bed(k)
    with k.at(7.5, 108.0, HIGH):
        f.table(k, 1.9, 1.0, 0.8, "old_oak", None, 1)
    with d.at(7.5, 108.0, HIGH + 0.81):
        f.candle_cluster(d, 14, 0.30, 12, COLD, 0.3)
    with d.at(7.5, 107.0, HIGH, 0):
        with d.at(0, 0, 0, 180):
            f.chair(d, "crown", 1.05)
    with k.at(-7.0, 99.0, HIGH):
        f.table(k, 0.95, 0.95, 0.76, "old_oak", None, 1)
        with d.at(-7.0, 99.0, HIGH + 0.765):
            f.chess(d)
            f.cup(d, 0.36, -0.34, 0, "full", "gold", 1.1)
            f.cup(d, -0.36, 0.34, 0, "empty", "pewter")
    with d.at(-7.0, 100.0, HIGH, 180):  # his opponent, propped up with a broom
        with d.at(0, 0, 0, 180):
            f.chair(d)
        b.lay_dead(d, {**b.LEANING_BACK, "head": (-14, 0, 0), "upper_arm_r": (58, 0, 0), "lower_arm_r": (24, 0, 20)}, [("hips", lambda q: b.waist_cloth(q, "linen", 0.5, 0.42, 0.1, 8)), ("head", b.cook_cap)])
        d.beam((0, -0.22, 0.02), (0, -0.10, 1.55), 0.03, 0.03, "timber")
    with d.at(-7.0, 97.9, HIGH, 0):
        with d.at(0, 0, 0, 180):
            f.chair(d, "crown", 1.05)
    for s, y in ((-1, 105.4), (1, 95.2)):
        with k.at(s * 8.7, y, HIGH, EAST if s > 0 else WEST):
            f.bookcase(k, 2.0, 3.0, y)
    for i in range(16):
        s = -1 if i % 2 else 1
        with d.at(s * (7.3 + 1.2 * hash01(i, 1)), 90.4 + 18.4 * hash01(i, 2), HIGH):
            f.candle_cluster(d, 9, 0.28, i, COLD, 0.12)
    w = r.walk
    for i, (x, y, _) in enumerate(COURT):
        if i not in LIVE_COURT:
            w.box(x, y, HIGH, 0.5, 0.5, 1.6, "stone", skip="b", cell=99)
    r.finish(4.4)


def gifts():
    r = Room("gifts", 740)
    k, d = r.shell, r.dress
    half, y0, y1 = 3.6, 62.0, 88.0
    path = [(-half, HIGH), (-half, HIGH + 4.6)] + pointed(half, HIGH + 4.6, HIGH + 7.8, 6)[1:-1] + [(half, HIGH + 4.6), (half, HIGH)]
    lining(k, path, y1 - y0, STONE, 2.2, 0.45, y0)
    flat_floor(k, -half, half, y0, y1, HIGH, FLOOR, 2.2)
    for y, turn in ((y1, 0), (y0, 180)):
        with k.at(0, y, 0, turn):
            o = Opening(0, 3.6 if turn == 0 else 4.4, HIGH + (3.4 if turn == 0 else 3.8), HIGH + (5.2 if turn == 0 else 6.2), HIGH)
            wall(k, -half, half, HIGH, HIGH + 7.8, STONE, [o], 2.2)
            moulding(k, o.outline(), [(0, 0), (0, 0.16), (0.32, 0.16), (0.32, 0)], TRIM, 0.7)
    for y in (62.4, 68.7, 75, 81.3, 87.6):
        rib(k, y, half, HIGH + 4.6, HIGH + 7.8, 0.5, 0.26, TRIM, 6, HIGH)
    d.panel((-1.1, 62.5, HIGH + 0.012), (1.1, 62.5, HIGH + 0.012), (1.1, 87.5, HIGH + 0.012), (-1.1, 87.5, HIGH + 0.012), "robe_red", 1.6, 0.6)
    # Forty-three people brought him something. He liked having them. He never looked inside.
    for i in range(62):
        s = -1 if i % 2 else 1
        y = 63.3 + 23.6 * ((i * 0.382) % 1)
        big = hash01(i, 1)
        w, q, h = 0.30 + 0.5 * big, 0.28 + 0.4 * hash01(i, 2), 0.22 + 0.45 * hash01(i, 3)
        x = s * (half - 0.55 - 0.65 * hash01(i, 4) - w * 0.2)
        if abs(y - 74) < 1.2 and s > 0:
            continue
        lift = 0.55 if i > 40 else 0.0
        with d.at(x, y, HIGH + lift, 40 * (hash01(i, 5) - 0.5)):
            if lift:
                w, q, h = w * 0.6, q * 0.6, h * 0.6
            f.gift(d, w, q, h, i)
    for i, (x, y) in enumerate(((-2.0, 70.2), (2.0, 66.0), (-1.9, 82.6))):
        with d.at(x, y, HIGH, 60 * i):
            f.toy_horse(d)
    for i in range(6):
        s = -1 if i % 2 else 1
        with d.at(s * (half - 0.01), 65.6 + 6.3 * (i // 2) + 0.0, HIGH + 2.7, EAST if s > 0 else WEST):
            f.portrait(d, 1.1, 1.5, i, i == 3)
    for s, a, c in ((-1, y0, y1), (1, y0, 72.8), (1, 75.2, y1)):  # leaving room for the one that opens
        r.walk.box(s * (half - 0.55), (a + c) / 2, HIGH, 1.1, c - a - 0.6, 0.9, "stone", skip="b", cell=99)
    r.finish(3.4)


# --- 15. the throne ----------------------------------------------------------------------------------------------------------------------------------
LIFT = (13.4, DOOR_TO_LIFT, 1.55)  # x, y, half its width


def throne_hall():
    r = Room("throne_hall", 800)
    k, d = r.shell, r.dress
    room = (-17, 17, 12, 62)
    spring, apex = HIGH + 10.5, HIGH + 22.0
    with k.at(0, 0, 0):
        four_walls(k, room, HIGH, apex, doors=[("n", 0, 4.4, 3.8, 6.2, 0)], skip="s")
    window = Opening(0, 12.4, 35.2, 44.4, HIGH, 9)
    with k.at(0, 12, 0, SOUTH):
        wall(k, -17, 17, HIGH, apex, STONE, [window], 2.8)
        arch_orders(k, window, [(0.6, 0.3), (0.8, 0.35)], TRIM)
        lining(k, window.outline(), 12 - 1.6, STONE, 2.6, 0.5)
        flat_floor(k, -6.2, 6.2, 0, 12.3, HIGH, FLOOR, 2.6)  # right out to the balcony
    vault(k, 12, 62, 17, spring, apex, STONE, 3.0, 9)
    bays = (12.6, 21, 29, 37, 45, 53, 61.4)
    for y in bays:
        rib(k, y, 17, spring, apex, 1.0, 0.75, TRIM, 9, HIGH)
    for y in bays[1:-1]:
        for s in (-1, 1):
            pillar(k, s * 11.6, y, HIGH, HIGH + 13.4, 0.85, STONE, TRIM, 8, 1.2, 1.5, (HIGH + 5,))
            k.box(s * 14.4, y, HIGH + 12.6, 5.6, 0.8, 0.8, TRIM, skip="", cell=2.6)
    # The floor, with a square hole in it for the king's lift.
    lx, ly, lh = LIFT
    for a, c, e, g in ((-17, lx - lh, 12, 62), (lx + lh, 17, 12, 62), (lx - lh, lx + lh, 12, ly - lh), (lx - lh, lx + lh, ly + lh, 62)):
        flat_floor(k, a, c, e, g, HIGH, FLOOR, 2.6)
    for turn, x, y, a, c in ((NORTH, 0, ly + lh, lx - lh, lx + lh), (SOUTH, 0, ly - lh, -lx - lh, -lx + lh), (EAST, lx + lh, 0, -ly - lh, -ly + lh), (WEST, lx - lh, 0, ly - lh, ly + lh)):
        with k.at(x, y, 0, turn):
            holes = [Opening(ly, 2.4, 2.4, 3.7, 0, 6)] if turn == WEST else []
            wall(k, a, c, 0, HIGH, STONE, holes, 2.8)
            if holes:  # through to the vestibule
                lining(k, holes[0].outline(), lx - lh - 7.0, STONE, 2.0, 0.4)
                flat_floor(k, holes[0].left, holes[0].right, 0, lx - lh - 7.0, 0, FLOOR)
    flat_floor(k, lx - lh, lx + lh, ly - lh, ly + lh, -0.25, FLOOR)
    for s in (-1, 1):  # a rail round three sides of it
        k.box(lx + s * (lh + 0.15), ly, HIGH, 0.24, lh * 2 + 0.52, 0.82, TRIM, skip="b", cell=1.2, tone=0.5)
        k.box(lx + s * (lh + 0.15), ly, HIGH + 0.82, 0.34, lh * 2 + 0.62, 0.12, TRIM, cell=1.2, tone=0.85)
    k.box(lx, ly - lh - 0.15, HIGH, lh * 2 + 0.52, 0.24, 0.82, TRIM, skip="b", cell=1.2, tone=0.5)
    k.box(lx, ly - lh - 0.15, HIGH + 0.82, lh * 2 + 0.62, 0.34, 0.12, TRIM, cell=1.2, tone=0.85)
    # The throne looks out of the window, its back to the door.
    for i in range(4):
        k.lathe(0, 22, [(6.0 - i * 0.55, HIGH + 0.2 * i), (6.0 - i * 0.55, HIGH + 0.2 * (i + 1)), (5.4 - i * 0.55, HIGH + 0.2 * (i + 1))], 24, TRIM, tone=0.5 + 0.08 * i)
    k.lathe(0, 22, [(4.0, HIGH + 0.8), (0.0, HIGH + 0.801)], 24, FLOOR, tone=0.6)
    with k.at(0, 22.6, HIGH + 0.8):
        f.throne(k)
    d.panel((-1.8, 28, HIGH + 0.012), (1.8, 28, HIGH + 0.012), (1.8, 61, HIGH + 0.012), (-1.8, 61, HIGH + 0.012), "robe_red", 1.8, 0.6)
    # Tracery in the head of the window, glazed with ghost light.
    for x in (-3.1, 0, 3.1):
        k.box(x, 4.0, HIGH + 7.6, 0.34, 0.4, 13.0 if x == 0 else 10.6, TRIM, cell=3)
    k.box(0, 4.0, HIGH + 7.2, 12.4, 0.5, 0.6, TRIM, cell=3)
    for i in range(3):
        k.box(0, 4.0, HIGH + 9.6 + 2.6 * i, 12.4 - 1.2 * i, 0.3, 0.26, TRIM, cell=3)
    pane = Kit("Glass", 830)
    for y, turn in ((4.0, 0), (4.02, 180)):
        with pane.at(0, y, 0, turn):
            o = Opening(0, 12.4, 35.2, 44.4, HIGH + 7.6, 9)
            for (ax, az), (bx, bz) in zip(o.curve[:-1], o.curve[1:]):
                pane.face([(ax, 0, HIGH + 7.6), (bx, 0, HIGH + 7.6), (bx, 0, bz), (ax, 0, az)], "ghost_glass", tone=0.5)
            pane.face([(-6.2, 0, HIGH + 7.6), (6.2, 0, HIGH + 7.6), (6.2, 0, 35.2), (-6.2, 0, 35.2)], "ghost_glass", tone=0.5)
    # He kept a place laid beside him, on the side where she used to stand.
    with k.at(-4.9, 19.6, HIGH + 0.0):
        f.table(k, 0.9, 0.9, 0.95, "old_oak", "linen", 1)
        with d.at(-4.9, 19.6, HIGH + 0.96):
            f.cup(d, 0.1, 0, 0, "full", "gold", 1.2)
            f.plate(d, -0.15, 0.12, 0, 1)
    for i in range(10):
        s = -1 if i % 2 else 1
        with d.at(s * 16.5, 17 + 8 * (i // 2), HIGH):
            f.standing_candles(d, 1.7, COLD, i)
        with d.at(s * 16.3, 25 + 8 * (i // 2) if i < 8 else 57, HIGH + 9.6, EAST if s > 0 else WEST):
            f.banner(d, 1.7, 5.4, i, "robe_red" if i % 4 < 2 else "robe_blue")
    for x, y in ((-14.6, 58.6), (14.6, 58.6), (-14.8, 15.0)):
        with d.at(x, y, HIGH):
            f.rubble(d, 9, 1.3, 0.34, "tomb_stone", x)
    w = r.walk
    for i in range(24):
        a0, a1 = TAU * i / 24, TAU * (i + 1) / 24
        w.face([(math.cos(a0) * 6.1, 22 + math.sin(a0) * 6.1, HIGH), (math.cos(a1) * 6.1, 22 + math.sin(a1) * 6.1, HIGH), (math.cos(a1) * 4.0, 22 + math.sin(a1) * 4.0, HIGH + 0.8), (math.cos(a0) * 4.0, 22 + math.sin(a0) * 4.0, HIGH + 0.8)], "stone")
    r.finish(7.0, [pane.build(shade=False)])


# --- things the game picks up, opens and breaks ----------------------------------------------------------------------------------------------------------
def props():
    def single(name, draw, solid=False, reach=0.8, **extra):
        fresh_scene()
        k = Kit("Model", 900)
        draw(k)
        thing = k.build(reach=reach, rays=16, ground=False, floor=0.3)
        export(name, [thing], solid=[thing] if solid else [])

    single("brazier", lambda k: f.fire_bowl(k), True)
    single("chair", lambda k: f.chair(k))
    single("bell", lambda k: f.bell(k), False, 3.0)
    single("web_curtain", lambda k: [f.web(k, [(-2.3 + 1.15 * i, 0.10 * (i % 2), 0.0), (-1.15 + 1.15 * i, 0.10 * ((i + 1) % 2), 0.0), (-1.15 + 1.15 * i, 0.1, 3.6 - 0.35 * abs(i - 1.5)), (-2.3 + 1.15 * i, 0.0, 3.6 - 0.35 * abs(i - 2.5))], 0.1) for i in range(4)]
           + [f.web(k, [(-2.3, 0.3, 0.4), (0.4, 0.25, 0.0), (1.6, 0.3, 3.0), (-1.4, 0.35, 3.4)], 0.2), f.web(k, [(2.3, -0.3, 0.2), (0.0, -0.25, 0.1), (-1.2, -0.3, 3.2), (1.8, -0.3, 2.9)][::-1], 0.2)])

    def slab(k):
        k.box(0, 0, -0.10, 1.5, 1.2, 0.17, TRIM, skip="b", cell=9, tone=0.75)
        with k.at(0, 0, 0.066, 0, Matrix.Rotation(math.radians(-90), 4, "X")):
            f.badge(k, "crown", 0.30, "tomb_dark")
    single("pressure_slab", slab)

    def pendulum(k):  # hangs from the origin
        k.beam((0, 0, 0), (0, 0, -2.6), 0.09, 0.09, "iron", up=(0, 1, 0))
        arc = [(math.sin(math.radians(a)) * 0.95, -2.35 - math.cos(math.radians(a)) * 0.95 + 0.25) for a in range(-75, 76, 25)]
        inner = [(x * 0.80, z * 0.5 + (-2.45) * 0.5 + 0.20) for x, z in arc]
        for (ax, az), (bx, bz), (cx, cz), (dx, dz) in zip(arc[:-1], arc[1:], inner[1:], inner[:-1]):
            for y, flip in ((-0.03, False), (0.03, True)):
                q = [(ax, 0, az), (bx, 0, bz), (cx, y, cz), (dx, y, dz)]
                k.face(q[::-1] if flip else q, "rusted_iron", tone=0.75)
        k.box(0, 0, -2.6, 0.5, 0.14, 0.3, "iron", cell=9)
    single("pendulum", pendulum)

    def royal_door(k):  # two leaves in one: it sinks into the floor
        o = Opening(0, 4.4, 4.6, 7.2, 0.0, 6)
        pts = o.outline()
        for y, flip in ((-0.35, False), (0.35, True)):
            for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
                q = [(0, y, 3.0), (bx, y, bz), (ax, y, az)]
                k.face(q[::-1] if flip else q, TRIM, tone=0.55)
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            k.face([(ax, -0.35, az), (bx, -0.35, bz), (bx, 0.35, bz), (ax, 0.35, az)][::-1], TRIM, tone=0.3)
        with k.at(0, -0.35, 0):
            with k.at(0, 0, 3.4):
                f.smile(k, 1.5, False, 0, "statue_stone")
            for i, name in enumerate(f.EMBLEMS):
                a = math.radians(-60 + 30 * i)
                with k.at(math.sin(a) * 1.75, 0, 1.15 + 0.0 * i):
                    f.badge(k, name, 0.20)
    single("royal_door", royal_door, True)

    def cracked(k, wide=2.2, tall=2.8):
        """A patch of loose blocks. Hit it with something heavy."""
        rows = 6
        for j in range(rows):
            x, z, h = -wide / 2, tall * j / rows, tall / rows
            while x < wide / 2 - 0.05:
                w = min(0.35 + 0.45 * hash01(j, x), wide / 2 - x)
                out = 0.10 * hash01(j, x, 2)
                k.box(x + w / 2, -out, z, w - 0.035, 0.42, h - 0.03, STONE, cell=9, tone=0.35 + 0.5 * hash01(x, j, 3))
                x += w
        crack = [(-0.55, 0.15), (-0.25, 0.7), (-0.42, 1.15), (0.05, 1.55), (-0.08, 2.05), (0.35, 2.6)]
        for (ax, az), (bx, bz) in zip(crack[:-1], crack[1:]):
            k.beam((ax, -0.32, az), (bx, -0.32, bz), 0.07, 0.03, DARK, up=(0, 1, 0))
        for ax, az, bx, bz in ((-0.25, 0.7, 0.35, 0.9), (0.05, 1.55, 0.6, 1.4), (-0.42, 1.15, -0.85, 1.35)):
            k.beam((ax, -0.32, az), (bx, -0.32, bz), 0.045, 0.03, DARK, up=(0, 1, 0))
    single("cracked_wall", cracked)
    single("chest_box", f.chest_box, True)
    single("chest_lid", f.chest_lid)

    def lift(k):
        k.box(0, 0, -0.22, 2.95, 2.95, 0.20, "bronze_door", cell=1.5, tone=0.6)
        k.box(0, 0, -0.02, 2.5, 2.5, 0.03, TRIM, skip="b", cell=1.5, tone=0.7)
        k.box(1.1, 1.1, 0, 0.16, 0.16, 1.05, "bronze", cell=9)
        k.beam((1.1, 1.1, 1.0), (0.85, 0.95, 1.35), 0.07, 0.07, "iron")
        for x in (-1.42, 1.42):
            for y in (-1.42, 1.42):
                k.box(x, y, -0.02, 0.10, 0.10, 0.5, "bronze", cell=9)
    single("lift", lift)

    def grille(k):
        for i in range(7):
            k.beam((-1.08 + 0.36 * i, 0, 0), (-1.08 + 0.36 * i, 0, 3.75), 0.075, 0.075, "bronze")
        for i in range(5):
            k.beam((-1.2, 0, 0.45 + 0.75 * i), (1.2, 0, 0.45 + 0.75 * i), 0.06, 0.09, "bronze", up=(0, 1, 0))
    single("grille", grille, True)

    def lever(k):
        k.box(0, 0.0, -0.32, 0.30, 0.10, 0.64, TRIM, skip="n", cell=9)
        k.box(0, -0.055, -0.20, 0.07, 0.02, 0.40, DARK, skip="n", cell=9)
    single("lever_plate", lever)
    single("lever_arm", lambda k: [k.beam((0, 0, 0), (0, -0.42, 0.16), 0.045, 0.045, "iron"), f.pebble(k, (0, -0.45, 0.17), ((0.05, 0, 0), (0, 0.05, 0), (0, 0, 0.05)), "bronze", 0.8, 8, 5)])
    for name, state, mat in (("stone_cup", "empty", "statue_stone"), ("cup_queen", "empty", "gold"), ("cup_priest", "empty", "pewter")):
        single(name, lambda k, state=state, mat=mat: f.cup(k, 0, 0, 0, state, mat, 2.6 if name == "stone_cup" else 1.6, sides=16), False, 0.4)

    def potion(k):
        k.lathe(0, 0, [(0.0, 0.0), (0.05, 0.004), (0.062, 0.05), (0.05, 0.10), (0.02, 0.135), (0.02, 0.17), (0.028, 0.175), (0.0, 0.18)], 9, "potion", tone=0.7)
        k.lathe(0, 0, [(0.018, 0.175), (0.02, 0.21), (0.0, 0.21)], 6, "timber")
    single("potion", potion, False, 0.3)

    def note(k):
        k.face([(-0.10, -0.14, 0.012), (0.10, -0.14, 0.008), (0.11, 0.14, 0.014), (-0.09, 0.14, 0.008)], "parchment", tone=0.8)
        for i in range(6):
            k.box(-0.01 + 0.012 * (i % 2), 0.095 - 0.036 * i, 0.014, 0.14 - 0.02 * (i % 3), 0.008, 0.002, "charcoal", skip="b", cell=9)
    single("note", note, False, 0.3)

    def book(k):
        for s in (-1, 1):
            k.box(s * 0.115, 0, 0, 0.22, 0.31, 0.012, "leather", cell=9)
            k.box(s * 0.108, 0, 0.012, 0.205, 0.285, 0.025, "parchment", cell=9, tone=0.8)
            for i in range(7):
                k.box(s * 0.108, 0.105 - 0.034 * i, 0.038, 0.15 - 0.03 * (i % 3), 0.008, 0.002, "charcoal", skip="b", cell=9)
    single("book", book, False, 0.3)

    def locket(k):
        f.pebble(k, (0, 0, 0.03), ((0.035, 0, 0), (0, 0.03, 0), (0, 0, 0.045)), "gold", 0.8, 9, 6)
        k.lathe(0, 0, [(0.012, 0.07), (0.018, 0.08), (0.012, 0.09)], 6, "gold")
    single("locket", locket, False, 0.2)

    fresh_scene()  # the darts and arrows
    k = Kit("Model", 950)
    k.beam((0, -0.32, 0), (0, 0.30, 0), 0.016, 0.016, "timber")
    k.lathe(0, 0, [(0.0, 0)], 3, "iron")
    with k.at(0, 0.30, 0, 0, Matrix.Rotation(math.radians(-90), 4, "X")):
        k.lathe(0, 0, [(0.028, 0.0), (0.0, 0.09)], 4, "rusted_iron", tone=0.8)
    for a in (0, 90):
        with k.at(0, -0.25, 0, 0, Matrix.Rotation(math.radians(a), 4, "Y")):
            for q in ([(0, -0.07, 0), (0.045, -0.09, 0), (0.035, 0.05, 0), (0, 0.08, 0)], [(0, 0.08, 0), (-0.035, 0.05, 0), (-0.045, -0.09, 0), (0, -0.07, 0)]):
                k.face(q, "linen", tone=0.8)
                k.face(q[::-1], "linen", tone=0.6)
    export("arrow", [k.build(reach=0.2, rays=8, ground=False, floor=0.5)])


ROOMS = {"vestibule": vestibule, "descent": descent, "narrow_way": narrow_way, "feast_hall": feast_hall, "kitchen": kitchen, "larder": larder, "nest": nest, "crypt": crypt,
         "workshop": workshop, "chapel": chapel, "wrens_tunnel": wrens_tunnel, "bell_shaft": bell_shaft, "court": court, "gifts": gifts, "throne_hall": throne_hall, "props": props}

if __name__ == "__main__":
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in wanted or ROOMS:
        fresh_scene()
        ROOMS[name]()
