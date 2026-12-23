"""The household of the tomb: one human skeleton, the clothes and armour it may wear, and ways to
pose it. monsters.py rigs it for fighting; tomb.py lays it out as the dead who never got up.

Metres, feet at the origin, facing +y (forward in Godot), +x the figure's own right hand side.
Every joint turns about the same three axes, so a pose is just degrees: x swings limbs forward,
y tips sideways, z twists.
"""
import math

from kit import TAU
from mathutils import Euler, Matrix, Vector
from sculpt import aim, fused, pebble, tube

JOINTS = {  # name: (parent, where it turns)
    "hips": (None, (0, 0, 0.97)),
    "spine": ("hips", (0, -0.01, 1.05)),
    "chest": ("spine", (0, -0.015, 1.18)),
    "head": ("chest", (0, 0.0, 1.50)),
    "jaw": ("head", (0, 0.015, 1.565)),
    "upper_arm_r": ("chest", (0.185, -0.01, 1.42)),
    "lower_arm_r": ("upper_arm_r", (0.205, -0.015, 1.125)),
    "hand_r": ("lower_arm_r", (0.212, 0.0, 0.872)),
    "upper_arm_l": ("chest", (-0.185, -0.01, 1.42)),
    "lower_arm_l": ("upper_arm_l", (-0.205, -0.015, 1.125)),
    "hand_l": ("lower_arm_l", (-0.212, 0.0, 0.872)),
    "upper_leg_r": ("hips", (0.092, 0.0, 0.925)),
    "lower_leg_r": ("upper_leg_r", (0.098, 0.006, 0.500)),
    "foot_r": ("lower_leg_r", (0.098, -0.012, 0.085)),
    "upper_leg_l": ("hips", (-0.092, 0.0, 0.925)),
    "lower_leg_l": ("upper_leg_l", (-0.098, 0.006, 0.500)),
    "foot_l": ("lower_leg_l", (-0.098, -0.012, 0.085)),
}
BONE = "bone"


def limb(k, a, b, thin, knob_a, knob_b, tone=0.5, sides=6):
    """A long bone: slender in the middle with a knuckle at each end."""
    a, b = Vector(a), Vector(b)
    long = (b - a).length
    with k.at(*a, matrix=aim(b - a, (1, 0, 0))):
        tube(k, [(-knob_a * 0.6, 0.0), (0, knob_a), (long * 0.09, knob_a * 0.85), (long * 0.17, thin * 1.1), (long * 0.5, thin * 0.92),
                 (long * 0.84, thin * 1.1), (long * 0.92, knob_b * 0.9), (long, knob_b), (long + knob_b * 0.6, 0.0)], sides, BONE, tone)


def strip(k, points, wide, thick, mat, tone=0.5, up=(0, 0, 1)):
    """A thin flat band through some points: a rib, a strap, a rope."""
    pts = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        r = (Vector(up) - d * d.dot(Vector(up))).normalized() * wide / 2
        s = d.cross(r).normalized() * thick / 2
        rings.append([p - r - s, p + r - s, p + r + s, p - r + s])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            k.face([a[i], b[i], b[j], a[j]], mat, tone=tone)


def cloth(k, points, mat, tone=0.5, sway=None):
    """A flap seen from both sides: rows of points from top to bottom."""
    for r in range(len(points) - 1):
        for c in range(len(points[r]) - 1):
            q = [points[r + 1][c], points[r + 1][c + 1], points[r][c + 1], points[r][c]]
            t = tone + 0.18 * (((r * 3 + c * 5) % 4) / 3 - 0.5)
            k.face(q, mat, tone=t)
            k.face(q[::-1], mat, tone=t * 0.6)


# --- the parts, each drawn standing at rest ------------------------------------------------------
_skull_faces = []  # sculpting it takes a moment, so every head shares one


def skull(k):
    if not _skull_faces:
        skin = fused([
            ((0, -0.028, 1.662), 0.080, (0, 0.014, 1.668), 0.076), ((0, 0.045, 1.612), 0.044, (0, 0.050, 1.640), 0.046),
            ((-0.050, 0.044, 1.610), 0.017, (-0.030, 0.070, 1.598), 0.014), ((0.050, 0.044, 1.610), 0.017, (0.030, 0.070, 1.598), 0.014),
            ((-0.042, 0.066, 1.655), 0.015, (0.042, 0.066, 1.655), 0.015), ((-0.018, 0.072, 1.580), 0.016, (0.018, 0.072, 1.580), 0.016),
            ((0, -0.03, 1.60), 0.045, (0, -0.01, 1.56), 0.028)], voxel=0.0085, smooth=2, faces=420)
        for poly in skin.polygons:
            corners = [skin.vertices[i] for i in poly.vertices]
            _skull_faces.append(([v.co.copy() for v in corners], [v.normal.copy() for v in corners]))
    for points, normals in _skull_faces:
        k.face(points, BONE, [(p.x + p.y, p.z) for p in points], 0.62, normals=normals)
    for s in (-1, 1):
        pebble(k, (s * 0.030, 0.083, 1.632), ((0.0185, 0, 0), (0, 0.011, 0), (0, 0, 0.0165)), "tomb_dark", 0.1, 8, 4)
    k.face([(-0.010, 0.099, 1.592), (0.010, 0.099, 1.592), (0, 0.097, 1.612)][::-1], "tomb_dark", tone=0.1)
    for i in range(6):
        k.box(-0.021 + i * 0.0084, 0.088, 1.562, 0.0070, 0.010, 0.013, BONE, tone=0.95 if i != 1 else 0.3, cell=9)


def jaw(k):
    for s in (-1, 1):
        strip(k, [(s * 0.050, 0.005, 1.590), (s * 0.047, 0.018, 1.553), (s * 0.026, 0.074, 1.534)], 0.024, 0.012, BONE, 0.5)
    strip(k, [(-0.028, 0.073, 1.534), (0, 0.086, 1.533), (0.028, 0.073, 1.534)], 0.026, 0.013, BONE, 0.6)
    for i in range(5):
        k.box(-0.016 + i * 0.008, 0.079, 1.546, 0.0066, 0.009, 0.010, BONE, tone=0.9, cell=9)


def ribs(k):
    for i, (z, w, d) in enumerate(((1.437, 0.082, 0.070), (1.395, 0.112, 0.088), (1.350, 0.130, 0.098), (1.303, 0.138, 0.100), (1.257, 0.134, 0.096), (1.213, 0.118, 0.086))):
        for s in (-1, 1):
            pts = []
            for j in range(6):
                a = math.radians(-84 + j * (166 if i < 5 else 122) / 5)
                pts.append((s * math.cos(a) * w, math.sin(a) * d - 0.004, z + 0.026 - 0.062 * (j / 5) ** 1.2))
            strip(k, pts if s > 0 else pts, 0.0185, 0.0085, BONE, 0.45 + 0.12 * (i % 2))
    k.box(0, 0.088, 1.232, 0.032, 0.014, 0.200, BONE, cell=9, tone=0.6)
    for i in range(6):
        k.box(0, -0.080, 1.185 + i * 0.049, 0.034, 0.036, 0.034, BONE, cell=9, tone=0.4 + 0.1 * (i % 2))
    for s in (-1, 1):
        strip(k, [(s * 0.016, 0.082, 1.436), (s * 0.090, 0.060, 1.452), (s * 0.180, -0.006, 1.446)], 0.017, 0.015, BONE, 0.65)
        q = [(s * 0.060, -0.094, 1.430), (s * 0.170, -0.056, 1.438), (s * 0.085, -0.102, 1.290)]
        k.face(q if s < 0 else q[::-1], BONE, tone=0.55)
        k.face(q[::-1] if s < 0 else q, BONE, tone=0.3)
    for i in range(3):
        k.box(0, -0.028 + i * 0.004, 1.470 + i * 0.030, 0.030, 0.030, 0.022, BONE, cell=9, tone=0.45)


def lumbar(k):
    for i in range(3):
        k.box(0, -0.050 - 0.012 * i, 1.052 + i * 0.047, 0.046, 0.042, 0.034, BONE, cell=9, tone=0.4 + 0.1 * (i % 2))


def pelvis(k):
    for s in (-1, 1):
        rim = [(s * 0.020, -0.062, 1.045), (s * 0.088, -0.050, 1.060), (s * 0.128, 0.006, 1.032), (s * 0.112, 0.050, 0.985), (s * 0.052, 0.070, 0.925)]
        low = [(s * 0.018, -0.052, 0.960), (s * 0.060, -0.040, 0.955), (s * 0.088, 0.000, 0.940), (s * 0.076, 0.034, 0.925), (s * 0.018, 0.066, 0.912)]
        for i in range(4):
            q = [low[i], low[i + 1], rim[i + 1], rim[i]]
            k.face(q if s > 0 else q[::-1], BONE, tone=0.6)
            k.face(q[::-1] if s > 0 else q, BONE, tone=0.3)
        strip(k, rim, 0.018, 0.016, BONE, 0.8)
        strip(k, [(s * 0.076, 0.020, 0.925), (s * 0.050, 0.010, 0.870), (s * 0.020, 0.058, 0.905)], 0.02, 0.016, BONE, 0.5)
    k.box(0, -0.058, 0.945, 0.060, 0.030, 0.105, BONE, cell=9, tone=0.45)


def hand(k, s, grip=True):
    x = s * 0.214
    k.box(x, 0.004, 0.795, 0.024, 0.052, 0.070, BONE, cell=9, tone=0.55)
    for i in range(4):  # curled as if round a handle
        y = -0.019 + i * 0.0155
        strip(k, [(x, y, 0.800), (x - s * 0.004, y, 0.762), (x - s * 0.030, y, 0.744), (x - s * 0.044, y, 0.766)] if grip else
              [(x, y, 0.800), (x, y, 0.755), (x - s * 0.006, y + 0.004, 0.722)], 0.0115, 0.0115, BONE, 0.62, up=(0, 1, 0))
    strip(k, [(x, 0.028, 0.846), (x - s * 0.018, 0.047, 0.812), (x - s * 0.034, 0.045, 0.788)], 0.013, 0.013, BONE, 0.6, up=(0, 1, 0))


def foot(k, s):
    x = s * 0.098
    k.box(x, -0.030, 0.012, 0.042, 0.062, 0.060, BONE, cell=9, tone=0.5)
    for i in range(4):
        strip(k, [(x + (i - 1.5) * 0.010, 0.0, 0.052), (x + (i - 1.5) * 0.019 * 1.0, 0.085, 0.030), (x + (i - 1.5) * 0.022, 0.150, 0.010)], 0.0135, 0.013, BONE, 0.55, up=(1, 0, 0))


def body(put):
    """Draw every bone. `put(joint, draw)` is handed each joint's name and a function that draws
    its part into a Kit."""
    put("head", skull)
    put("jaw", jaw)
    put("chest", ribs)
    put("spine", lumbar)
    put("hips", pelvis)
    for side, s in (("r", 1), ("l", -1)):
        at = {name: Vector(JOINTS[f"{name}_{side}"][1]) for name in ("upper_arm", "lower_arm", "hand", "upper_leg", "lower_leg", "foot")}

        def forearm(k):
            a, b = at["lower_arm"], at["hand"]
            limb(k, a + Vector((0, -0.012, 0)), b + Vector((-s * 0.010, -0.006, 0)), 0.0092, 0.016, 0.013, 0.6, 5)
            limb(k, a + Vector((0, 0.014, 0)), b + Vector((s * 0.010, 0.010, 0)), 0.0085, 0.014, 0.014, 0.45, 5)

        def shin(k):
            a, b = at["lower_leg"], at["foot"]
            limb(k, a, b, 0.0155, 0.027, 0.020, 0.55)
            limb(k, a + Vector((s * 0.026, -0.012, -0.03)), b + Vector((s * 0.018, -0.006, 0.02)), 0.0065, 0.010, 0.011, 0.45, 5)
            pebble(k, a + Vector((0, 0.028, 0.004)), ((0.017, 0, 0), (0, 0.009, 0), (0, 0, 0.019)), BONE, 0.8, 6, 4)

        put(f"upper_arm_{side}", lambda k: limb(k, at["upper_arm"], at["lower_arm"], 0.0135, 0.026, 0.021, 0.55))
        put(f"lower_arm_{side}", forearm)
        put(f"hand_{side}", lambda k: hand(k, s))
        put(f"upper_leg_{side}", lambda k: limb(k, at["upper_leg"], at["lower_leg"], 0.0185, 0.032, 0.029, 0.5))
        put(f"lower_leg_{side}", shin)
        put(f"foot_{side}", lambda k: foot(k, s))


def eyes(k):
    """Two cold sparks, lit only while the dead are awake."""
    for s in (-1, 1):
        pebble(k, (s * 0.030, 0.0925, 1.632), ((0.0105, 0, 0), (0, 0.006, 0), (0, 0, 0.0105)), "ghost_light", 0.9, 6, 4)


# --- clothes -----------------------------------------------------------------------------------
def waist_cloth(k, mat, tone=0.5, long=0.40, ragged=0.16, seed=0):
    """What is left of a skirt or tunic: hanging strips in front and behind."""
    from stonework import hash01
    for face, y, bulge in ((1, 0.072, 0.030), (-1, -0.082, -0.036)):
        for i in range(4):
            x0, x1 = -0.125 + i * 0.0625, -0.125 + (i + 1) * 0.0625
            drop = long - ragged * hash01(seed, i, face)
            rows = []
            for j in range(4):
                f = j / 3
                wide = 1 + 0.35 * f
                point = 0.4 * (x1 - x0) if j == 3 else 0
                z = 1.02 - drop * f
                yy = y + bulge * math.sin(f * 2.2) * (1 + 0.4 * hash01(seed, i, j))
                left, right = (x0 * wide + point * hash01(i, seed), yy * (1 - 0.35 * abs(x0) / 0.125), z), (x1 * wide - point * hash01(seed, i + 9), yy * (1 - 0.35 * abs(x1) / 0.125), z)
                rows.append([left, right])
            cloth(k, rows, mat, tone + 0.15 * (i % 2))
    tube_at = [(math.cos(TAU * i / 12) * 0.128, math.sin(TAU * i / 12) * 0.080 - 0.004, 1.02) for i in range(13)]
    strip(k, tube_at, 0.034, 0.012, "leather", 0.5)


def collar(k, mat, tone=0.6):
    """A mantle over the shoulders with the front hanging open."""
    ring = lambda r, z, d: [(math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r * d - 0.004, z + 0.012 * math.cos(math.radians(a * 5))) for a in range(-140, 141, 35)]
    cloth(k, [ring(0.070, 1.485, 0.9), ring(0.150, 1.462, 0.72), ring(0.212, 1.400, 0.62), ring(0.222, 1.300, 0.66)], mat, tone)


def cape(k, mat, tone=0.5, long=1.05, wide=0.24):
    rows = []
    for j in range(6):
        f = j / 5
        rows.append([((i / 5 - 0.5) * 2 * (wide * 0.72 + wide * 0.62 * f), -0.10 - 0.10 * f - 0.030 * math.sin(i * 2.4 + f), 1.46 - long * f + (0.05 * math.sin(i * 3.1) if j == 5 else 0)) for i in range(6)])
    cloth(k, rows, mat, tone)


def necklace(k):
    strip(k, [(-0.075, 0.030, 1.455), (-0.050, 0.092, 1.405), (0, 0.112, 1.370), (0.050, 0.092, 1.405), (0.075, 0.030, 1.455)], 0.020, 0.008, "gold", 0.7)
    pebble(k, (0, 0.116, 1.350), ((0.018, 0, 0), (0, 0.009, 0), (0, 0, 0.022)), "gold", 0.95, 6, 4)


def circlet(k, mat="gold", points=5, tall=0.045, z=1.705, r=0.084):
    ring = [(math.cos(TAU * i / 14) * r, math.sin(TAU * i / 14) * r * 1.13 - 0.008, z) for i in range(15)]
    strip(k, ring, 0.022, 0.008, mat, 0.6)
    for i in range(points):
        a = TAU * (i + 0.5) / points
        p = Vector((math.cos(a) * r, math.sin(a) * r * 1.13 - 0.008, z + 0.008))
        t = Vector((-math.sin(a), math.cos(a) * 1.13, 0)).normalized() * 0.016
        for q in ([p - t, p + t, p + Vector((0, 0, tall))], [p + t, p - t, p + Vector((0, 0, tall))]):
            k.face(q, mat, tone=0.85)


def helmet(k, crest=False):
    tube_profile = [(1.640, 0.104), (1.652, 0.128), (1.662, 0.128), (1.672, 0.100), (1.715, 0.096), (1.752, 0.074), (1.772, 0.036), (1.778, 0.0)]
    with k.at(0, -0.006, 0):
        tube(k, tube_profile, 12, "rusted_iron", 0.5, squash=1.14)
        strip(k, [(0, 0.116, 1.672), (0, 0.112, 1.620), (0, 0.108, 1.590)], 0.020, 0.010, "rusted_iron", 0.8, up=(1, 0, 0))
        strip(k, [(0, 0.113, 1.676), (0, 0.082, 1.752), (0, 0.0, 1.787), (0, -0.082, 1.752), (0, -0.113, 1.676)], 0.018, 0.012, "rusted_iron", 0.85, up=(1, 0, 0))
    if crest:
        for s in (-1, 1):
            tube_pts = [(s * 0.098, 0.0, 1.690), (s * 0.150, 0.004, 1.712), (s * 0.186, 0.010, 1.765), (s * 0.190, 0.016, 1.830)]
            for (p, q), (r0, r1) in zip(zip(tube_pts[:-1], tube_pts[1:]), ((0.026, 0.020), (0.020, 0.012), (0.012, 0.001))):
                with k.at(*p, matrix=aim(Vector(q) - Vector(p), (0, 1, 0))):
                    tube(k, [(0, r0), ((Vector(q) - Vector(p)).length, r1)], 7, "horn", 0.6)


def breastplate(k, mat="rusted_iron"):
    rows = []
    for z, w, d in ((1.452, 0.092, 0.074), (1.420, 0.152, 0.104), (1.340, 0.163, 0.126), (1.255, 0.152, 0.118), (1.170, 0.128, 0.098), (1.120, 0.140, 0.108)):
        rows.append([(math.cos(math.radians(a)) * w, math.sin(math.radians(a)) * d - 0.004, z) for a in range(0, 361, 30)])
    for r in range(len(rows) - 1):
        for c in range(12):
            k.face([rows[r + 1][c], rows[r + 1][c + 1], rows[r][c + 1], rows[r][c]], mat, tone=0.45 + 0.25 * (c in (2, 3)) + 0.1 * (r % 2))
    for s in (-1, 1):
        k.box(s * 0.085, -0.002, 1.440, 0.05, 0.17, 0.018, "leather", cell=9)


def pauldron(k, s, mat="rusted_iron", big=1.0):
    for i, (r, z, out) in enumerate(((0.082, 1.462, 0.0), (0.078, 1.428, 0.012), (0.070, 1.392, 0.020))):
        with k.at(s * (0.196 + out), -0.008, z - 0.03, matrix=Matrix.Rotation(-s * 0.35, 4, "Y")):
            tube(k, [(0.0, r * big), (0.022, r * 0.93 * big), (0.045, r * 0.60 * big), (0.052, 0.0)], 9, mat, 0.5 + 0.12 * i, squash=0.92)


def greave(k, s, mat="rusted_iron"):
    a, b = Vector(JOINTS["lower_leg_r"][1]), Vector(JOINTS["foot_r"][1])
    a.x, b.x = s * a.x, s * b.x
    with k.at(*(b + Vector((0, 0.004, 0.02)))):
        tube(k, [(0.0, 0.040), (0.12, 0.044), (0.27, 0.056), (0.36, 0.048)], 8, mat, 0.5, squash=1.1)


def tabard(k, mat, tone=0.55):
    for y, out in ((0.130, 0.02), (-0.128, -0.02)):
        cloth(k, [[(-0.105, y * 0.9, 1.42), (0, y, 1.42), (0.105, y * 0.9, 1.42)], [(-0.115, y, 1.22), (0, y * 1.04, 1.22), (0.115, y, 1.22)],
                  [(-0.115, y, 1.02), (0, y * 1.02, 1.02), (0.115, y, 1.02)], [(-0.125, y + out, 0.78), (0, y + out * 1.6, 0.76), (0.125, y + out, 0.79)],
                  [(-0.120, y + out * 2, 0.60), (0, y + out * 2.4, 0.55), (0.13, y + out * 2, 0.62)]], mat, tone)
    strip(k, [(math.cos(TAU * i / 12) * 0.140, math.sin(TAU * i / 12) * 0.136, 1.045) for i in range(13)], 0.036, 0.012, "leather", 0.6)
    crown_at = 1.27  # the king's badge
    for x, h in ((-0.036, 0.040), (0, 0.055), (0.036, 0.040)):
        k.face([(x + 0.018, 0.1395, crown_at), (x - 0.018, 0.1395, crown_at), (x, 0.1395, crown_at + h)], "gold", tone=0.8)
    k.box(0, 0.1375, crown_at - 0.022, 0.108, 0.005, 0.022, "gold", cell=9, tone=0.7)


def apron(k):
    cloth(k, [[(-0.085, 0.108, 1.38), (0, 0.118, 1.38), (0.085, 0.108, 1.38)], [(-0.130, 0.110, 1.10), (0, 0.130, 1.10), (0.130, 0.110, 1.10)],
              [(-0.150, 0.110, 0.86), (0, 0.140, 0.86), (0.150, 0.110, 0.86)], [(-0.155, 0.130, 0.58), (0.01, 0.165, 0.55), (0.150, 0.130, 0.59)]], "linen", 0.55)
    for x, z, r in ((-0.05, 0.98, 0.045), (0.045, 0.80, 0.060), (-0.02, 0.70, 0.035), (0.02, 1.20, 0.030)):
        pebble(k, (x, 0.136, z), ((r, 0, 0), (0, 0.006, 0), (0, 0, r * 1.2)), "stain", 0.3, 8, 4)
    strip(k, [(math.cos(TAU * i / 12) * 0.140, math.sin(TAU * i / 12) * 0.118, 1.07) for i in range(13)], 0.028, 0.010, "linen", 0.4)


def cook_cap(k):
    with k.at(0, -0.01, 0):
        tube(k, [(1.690, 0.088), (1.735, 0.092)], 12, "linen", 0.7, squash=1.12)
        tube(k, [(1.735, 0.094), (1.765, 0.140), (1.805, 0.146), (1.840, 0.105), (1.850, 0.0)], 12, "linen", 0.6, wobble=lambda a, z: 1 + 0.08 * math.sin(5 * a), squash=1.05)


# --- posing --------------------------------------------------------------------------------------
def bend(x=0.0, y=0.0, z=0.0):
    return Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_matrix().to_4x4()


def frames(pose, lift=(0, 0, 0)):
    """Where each joint's frame ends up: a matrix that carries points drawn at rest to their place.
    `pose` maps joint names to (x, y, z) degrees, plus "at" for how far the hips move."""
    out = {}
    for name, (parent, at) in JOINTS.items():
        turn = bend(*pose.get(name, (0, 0, 0)))
        here = Matrix.Translation(at) @ turn @ Matrix.Translation(-Vector(at))
        if parent is None:
            out[name] = Matrix.Translation(Vector(pose.get("at", (0, 0, 0))) + Vector(lift)) @ here
        else:
            out[name] = out[parent] @ here
    return out


def lay_dead(k, pose, wear=(), skip=()):
    """Draw a posed skeleton straight into a Kit. `wear` is a list of (joint, draw) pairs and
    `skip` names joints whose bones are missing."""
    at = frames(pose)

    def put(joint, draw):
        if joint not in skip:
            with k.at(matrix=at[joint]):
                draw(k)

    body(put)
    for joint, draw in wear:
        put(joint, draw)
    return at


# How the dead were found.
SLUMPED = {"at": (0, 0, -0.48), "hips": (-6, 0, 0), "spine": (-24, 0, 0), "chest": (-30, 0, 0), "head": (-28, 0, 18), "jaw": (-16, 0, 0),
           "upper_arm_r": (74, 0, -10), "lower_arm_r": (38, 0, 30), "upper_arm_l": (66, 0, 12), "lower_arm_l": (52, 0, -26),
           "upper_leg_r": (88, 0, 0), "lower_leg_r": (-86, 0, 0), "upper_leg_l": (90, 0, 0), "lower_leg_l": (-80, 0, 0)}
SLUMPED_LEFT = {**SLUMPED, "chest": (-34, 12, 10), "head": (-24, 10, -46), "upper_arm_l": (92, 0, 26), "lower_arm_l": (16, 0, -20)}
FACE_DOWN = {**SLUMPED, "spine": (-34, 0, 0), "chest": (-40, 0, 4), "head": (-14, 0, 62), "upper_arm_r": (112, 0, -22), "lower_arm_r": (8, 0, 14), "upper_arm_l": (40, 0, 8), "lower_arm_l": (10, 0, 0)}
LEANING_BACK = {"at": (0, -0.02, -0.48), "hips": (6, 0, 0), "spine": (6, 0, 0), "chest": (6, 4, 0), "head": (24, 14, 14), "jaw": (-26, 0, 0),
                "upper_arm_r": (22, -6, 0), "lower_arm_r": (58, 0, 12), "upper_arm_l": (14, 8, 0), "lower_arm_l": (20, 0, 0),
                "upper_leg_r": (84, 0, 0), "lower_leg_r": (-82, 0, 0), "upper_leg_l": (80, 0, 0), "lower_leg_l": (-66, 0, 0)}
# Sat upright holding a neighbour's hand.
HOLDING = {**LEANING_BACK, "head": (-12, 0, -34), "upper_arm_r": (30, -34, 0), "lower_arm_r": (34, 0, -8)}
LYING = {"at": (0, 0, -0.86), "hips": (90, 0, 0), "head": (-8, 0, 12), "jaw": (-14, 0, 0), "upper_arm_r": (18, -8, 0), "lower_arm_r": (62, 0, 34),
         "upper_arm_l": (18, 8, 0), "lower_arm_l": (62, 0, -34), "upper_leg_r": (2, -3, 0), "upper_leg_l": (2, 3, 0)}
SPRAWLED = {"at": (0, 0, -0.88), "hips": (-90, 0, 0), "chest": (6, 0, 8), "head": (24, 0, 40), "upper_arm_r": (160, -24, 0), "lower_arm_r": (22, 0, 0),
            "upper_arm_l": (20, 34, 0), "lower_arm_l": (38, 0, 0), "upper_leg_r": (28, -14, 0), "lower_leg_r": (-46, 0, 0), "upper_leg_l": (-4, 10, 0)}
# Back to a wall, knees up, head on them.
CURLED = {"at": (0, 0.05, -0.86), "hips": (14, 0, 0), "spine": (-18, 0, 0), "chest": (-26, 0, 0), "head": (-26, 0, 6), "upper_arm_r": (62, 8, 0), "lower_arm_r": (30, 0, 52),
          "upper_arm_l": (62, -8, 0), "lower_arm_l": (30, 0, -52), "upper_leg_r": (112, 0, 0), "lower_leg_r": (-128, 0, 0), "foot_r": (20, 0, 0),
          "upper_leg_l": (112, 0, 0), "lower_leg_l": (-128, 0, 0), "foot_l": (20, 0, 0)}
SAT_AGAINST_WALL = {"at": (0, 0.02, -0.88), "hips": (16, 0, 0), "spine": (-10, 0, 0), "chest": (-12, 0, 0), "head": (-30, 0, -16), "jaw": (-10, 0, 0),
                    "upper_arm_r": (14, -10, 0), "lower_arm_r": (44, 0, 16), "upper_arm_l": (12, 10, 0), "lower_arm_l": (30, 0, 0),
                    "upper_leg_r": (72, -6, 0), "lower_leg_r": (4, 0, 0), "upper_leg_l": (104, 8, 0), "lower_leg_l": (-96, 0, 0)}
KNEELING = {"at": (0, 0, -0.46), "hips": (-4, 0, 0), "spine": (-14, 0, 0), "chest": (-18, 0, 0), "head": (-26, 0, 0), "upper_arm_r": (52, 6, 0), "lower_arm_r": (74, 0, 22),
            "upper_arm_l": (52, -6, 0), "lower_arm_l": (74, 0, -22), "upper_leg_r": (2, 0, 0), "lower_leg_r": (-88, 0, 0), "foot_r": (-40, 0, 0),
            "upper_leg_l": (2, 0, 0), "lower_leg_l": (-88, 0, 0), "foot_l": (-40, 0, 0)}
# Held up by strings: a bow that never ends.
BOWING = {"at": (0, -0.10, -0.03), "hips": (-26, 0, 0), "spine": (-20, 0, 0), "chest": (-18, 0, 0), "head": (-16, 0, 0), "upper_arm_r": (34, -58, 0), "lower_arm_r": (34, 0, 0),
          "upper_arm_l": (92, 0, 16), "lower_arm_l": (56, 0, -40), "upper_leg_r": (40, 0, 0), "lower_leg_r": (-22, 0, 0), "upper_leg_l": (18, 0, 0), "lower_leg_l": (0, 0, 0)}
DANCING = {"at": (0, 0, 0.05), "hips": (0, 6, 0), "spine": (0, -6, 0), "chest": (4, -4, 14), "head": (4, 12, 20), "upper_arm_r": (96, -34, 0), "lower_arm_r": (38, 0, 0),
           "upper_arm_l": (40, 74, 0), "lower_arm_l": (52, 0, 0), "upper_leg_r": (30, -6, 0), "lower_leg_r": (-46, 0, 0), "foot_r": (-24, 0, 0), "upper_leg_l": (-6, 0, 0), "foot_l": (-16, 0, 0)}
