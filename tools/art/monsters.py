"""Rig and animate the things that move in the tomb: the household, the larder's spiders and the
priest who will not lie down.

    blender --background --python tools/art/monsters.py -- skeleton spider wraith

Every part belongs wholly to one joint. Clothes, armour and weapons are separate meshes on the
same rig, so one file dresses everybody from the kitchen boy to the king: the game shows the
ones it wants. A clip is a list of (seconds, pose) with an optional way of easing in.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bones as b  # noqa: E402
from kit import MODELS, BLENDS, TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from sculpt import aim, fused, lay_flesh, pebble, tube  # noqa: E402

FPS = 30


# --- rigging --------------------------------------------------------------------------------------
class Layer:
    """One mesh of a rig. Remembers which vertices belong to which joint."""

    def __init__(self, name, seed=1):
        self.kit, self.name, self.runs = Kit(name, seed), name, []

    def put(self, joint, draw):
        start = len(self.kit.verts)
        draw(self.kit)
        self.runs.append((joint, start, len(self.kit.verts)))

    def build(self, rig, reach=0.22, shade=True, smooth=None):
        thing = self.kit.build(reach=reach, rays=18, ground=False, shade=shade, floor=0.25)
        for joint, start, end in self.runs:
            group = thing.vertex_groups.get(joint) or thing.vertex_groups.new(name=joint)
            group.add(range(start, end), 1.0, "REPLACE")
        thing.parent = rig
        thing.modifiers.new("Rig", "ARMATURE").object = rig
        return thing


def make_rig(name, joints):
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for joint, (parent, at) in joints.items():
        bone = data.edit_bones.new(joint)
        # All pointing the same way, so each joint turns about the same three axes.
        bone.head, bone.tail, bone.roll = at, Vector(at) + Vector((0, 0.08, 0)), 0.0
        if parent:
            bone.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="POSE")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


EASE = {
    "smooth": lambda t: t * t * (3 - 2 * t),
    "hard": lambda t: t * t,  # gathers speed: for the strike itself
    "soft": lambda t: 1 - (1 - t) ** 2,  # arrives gently
    "even": lambda t: t,
}


def mix(p, q, t):
    out = {}
    for joint in {*p, *q}:
        a, c = p.get(joint, (0, 0, 0)), q.get(joint, (0, 0, 0))
        out[joint] = tuple(x + (y - x) * t for x, y in zip(a, c))
    return out


def sample(keys, t):
    for (t0, p0, *_), (t1, p1, *how) in zip(keys[:-1], keys[1:]):
        if t <= t1:
            return mix(p0, p1, EASE[how[0] if how else "smooth"](max(0.0, min(1.0, (t - t0) / (t1 - t0)))))
    return keys[-1][1]


def add_clips(rig, clips):
    """`clips` maps names to key lists, or to (length, function of 0..1) for cycles."""
    rig.animation_data_create()
    for name, clip in clips.items():
        action = bpy.data.actions.new(name)
        rig.animation_data.action = action
        if isinstance(clip, tuple):
            length, pose_at = clip[0], clip[1]
        else:
            length, pose_at = clip[-1][0], None
        count = max(1, round(length * FPS))
        for f in range(count + 1):
            pose = pose_at(f / count) if pose_at else sample(clip, length * f / count)
            for bone in rig.pose.bones:
                turn = b.bend(*pose.get(bone.name, (0, 0, 0))).to_quaternion()
                if f and bone.rotation_quaternion.dot(turn) < 0:
                    turn.negate()
                bone.rotation_quaternion = turn
                bone.keyframe_insert("rotation_quaternion", frame=f)
                if bone.parent is None:
                    bone.location = pose.get("at", (0, 0, 0))
                    bone.keyframe_insert("location", frame=f)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.rotation_quaternion, bone.location = (1, 0, 0, 0), (0, 0, 0)


def export_rig(name, rig, meshes):
    os.makedirs(BLENDS, exist_ok=True)
    bpy.context.scene.render.fps = FPS
    bpy.data.libraries.write(os.path.join(BLENDS, name + ".blend"), {bpy.context.scene}, compress=True)
    bpy.ops.object.select_all(action="DESELECT")
    for thing in [rig, *meshes]:
        thing.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, name + ".glb"), export_format="GLB", use_selection=True, export_apply=False, export_yup=True,
        export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_tangents=False, export_image_format="NONE", export_skins=True,
        export_def_bones=False)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    print(f"built {name}: {tris} triangles, {len(rig.animation_data.nla_tracks)} clips")


# --- arms and tableware, drawn where the hand holds them at rest: along +y from the fist ------------------
R, L = Vector((0.186, 0.0, 0.765)), Vector((-0.186, 0.0, 0.765))


def blade(k, at, long, wide, thick, mat="rusted_iron", start=0.09, tip=0.16, tone=0.6, single=False):
    """A sword blade running out along +y with its edge downward."""
    ys = [start, start + (long - start) * 0.5, long - tip * long * 0.6, long]
    ws = [wide, wide * 0.92, wide * 0.80, 0.0]
    for (y0, w0), (y1, w1) in zip(zip(ys[:-1], ws[:-1]), zip(ys[1:], ws[1:])):
        for s in (-1, 1):
            up0, up1 = (w0, w1) if not single else (w0 * 0.3, w1 * 0.3)
            for z0, z1, zz0, zz1, tn in ((-w0, 0.0, -w1, 0.0, tone + 0.25), (0.0, up0, 0.0, up1, tone - 0.15)):
                f = lambda z, w: 0.0 if abs(z) >= w * 0.99 and w > 0 else thick
                q = [at + Vector((s * f(z0, w0), y0, z0)), at + Vector((s * f(zz0, w1), y1, zz0)), at + Vector((s * f(zz1, w1), y1, zz1)), at + Vector((s * f(z1, up0), y0, z1))]
                k.face(q if s > 0 else q[::-1], mat, tone=tn)


def grip(k, at, back=0.07, front=0.09, r=0.014, mat="leather"):
    with k.at(*(at + Vector((0, -back, 0))), matrix=aim((0, 1, 0), (1, 0, 0))):
        tube(k, [(0, r), (back + front, r)], 7, mat, 0.4)


def guard_sword(k):
    grip(k, R)
    k.box(R.x, 0.095, R.z - 0.085, 0.022, 0.024, 0.17, "bronze", cell=9, tone=0.6)
    pebble(k, R + Vector((0, -0.085, 0)), ((0.022, 0, 0), (0, 0.02, 0), (0, 0, 0.022)), "bronze", 0.7, 7, 4)
    blade(k, R, 0.88, 0.030, 0.008)


def carving_knife(k):
    grip(k, R, 0.05, 0.06, 0.013, "timber")
    blade(k, R, 0.42, 0.026, 0.005, single=True, start=0.06, tip=0.3, tone=0.7)


def candlestick(k):
    with k.at(*(R + Vector((0, -0.10, 0))), matrix=aim((0, 1, 0), (1, 0, 0))):
        tube(k, [(-0.02, 0.0), (0, 0.065), (0.02, 0.060), (0.035, 0.018), (0.20, 0.014), (0.24, 0.026), (0.28, 0.013), (0.50, 0.016), (0.54, 0.045), (0.56, 0.048), (0.57, 0.0)], 9, "bronze", 0.6)
        tube(k, [(0.57, 0.018), (0.64, 0.017), (0.645, 0.0)], 7, "wax", 0.7)


def cleaver(k):
    grip(k, R, 0.08, 0.10, 0.016, "timber")
    for s in (-1, 1):
        q = [R + Vector((s * 0.006, 0.10, 0.030)), R + Vector((s * 0.006, 0.46, 0.036)), R + Vector((s * 0.006, 0.47, -0.10)), R + Vector((s * 0.002, 0.44, -0.150)), R + Vector((s * 0.002, 0.12, -0.140))]
        k.face(q[::-1] if s > 0 else q, "rusted_iron", tone=0.7)
    k.box(R.x, 0.28, R.z + 0.028, 0.014, 0.37, 0.012, "rusted_iron", cell=9, tone=0.4)


def war_axe(k):
    grip(k, R, 0.16, 0.80, 0.015, "timber")
    y = 0.70
    for s in (-1, 1):
        q = [R + Vector((s * 0.018, y - 0.045, -0.01)), R + Vector((s * 0.018, y + 0.045, -0.01)), R + Vector((s * 0.003, y + 0.17, -0.20)), R + Vector((0, y + 0.02, -0.255)), R + Vector((s * 0.003, y - 0.15, -0.19))]
        k.face(q[::-1] if s > 0 else q, "frost_steel", tone=0.7)
        q = [R + Vector((s * 0.018, y - 0.045, 0.0)), R + Vector((s * 0.018, y + 0.045, 0.0)), R + Vector((0, y, 0.13))]
        k.face(q if s > 0 else q[::-1], "frost_steel", tone=0.5)
    k.box(R.x, y, R.z - 0.03, 0.05, 0.10, 0.06, "rusted_iron", cell=9, tone=0.6)


def bow(k):
    # Lies fore and aft while the arm hangs, so it stands upright when the arm is raised to shoot.
    pts = [L + Vector((0, t * 0.62, -0.02 + 0.20 * abs(t) ** 1.7 - (0.07 if abs(t) > 0.95 else 0))) for t in (-1, -0.8, -0.5, -0.18, 0, 0.18, 0.5, 0.8, 1)]
    b.strip(k, pts, 0.026, 0.020, "timber", 0.6, up=(1, 0, 0))
    b.strip(k, [L + Vector((0, 0.05, -0.02)), L + Vector((0, -0.05, -0.02))], 0.036, 0.034, "leather", 0.5, up=(1, 0, 0))
    b.strip(k, [pts[0], pts[-1]], 0.006, 0.006, "linen", 0.8, up=(1, 0, 0))


def round_shield(k):
    centre = L + Vector((-0.045, 0.02, 0.10))
    with k.at(*centre, matrix=aim((-1, 0.0, 0.0), (0, 1, 0))):
        tube(k, [(-0.01, 0.31), (0.012, 0.315), (0.030, 0.25), (0.040, 0.10)], 16, "timber", 0.55)
        tube(k, [(0.036, 0.105), (0.060, 0.085), (0.085, 0.0)], 10, "rusted_iron", 0.7)
        tube(k, [(0.014, 0.285), (0.026, 0.300), (0.020, 0.325), (-0.004, 0.325), (-0.010, 0.300)], 16, "rusted_iron", 0.6)
        for i in range(16):
            a0, a1 = TAU * i / 16, TAU * (i + 1) / 16
            k.face([(0, 0, -0.012), (math.cos(a1) * 0.31, math.sin(a1) * 0.31, -0.010), (math.cos(a0) * 0.31, math.sin(a0) * 0.31, -0.010)], "timber", tone=0.2)


def kings_sword(k):
    grip(k, R, 0.13, 0.12, 0.013, "leather")
    k.box(R.x, 0.13, R.z - 0.14, 0.028, 0.035, 0.28, "gold", cell=9, tone=0.6)
    pebble(k, R + Vector((0, -0.15, 0)), ((0.026, 0, 0), (0, 0.026, 0), (0, 0, 0.026)), "gold", 0.8, 8, 5)
    blade(k, R, 1.26, 0.043, 0.011, "ghost_steel", 0.13, 0.12, 0.6)


def goblet(k):
    """The cup he has never put down."""
    with k.at(*(L + Vector((0, -0.06, 0))), matrix=aim((0, 1, -0.2), (1, 0, 0))):
        tube(k, [(-0.055, 0.0), (-0.050, 0.040), (-0.038, 0.034), (-0.022, 0.011), (0.060, 0.010), (0.076, 0.022), (0.100, 0.046), (0.150, 0.056), (0.190, 0.054)], 12, "gold", 0.7)
        tube(k, [(0.180, 0.0), (0.181, 0.052)], 12, "wine", 0.7)


def kings_robe(k):
    """A mantle of moth-eaten fur over a long robe that hides the legs' upper half."""
    ring = lambda r, z, d, n=14, wave=0.0: [(math.cos(TAU * i / n) * r * (1 + wave * math.sin(i * 2.3)), math.sin(TAU * i / n) * r * d - 0.006, z) for i in range(n + 1)]
    b.cloth(k, [ring(0.128, 1.06, 0.72), ring(0.165, 0.90, 0.80), ring(0.205, 0.72, 0.85, wave=0.03), ring(0.240, 0.50, 0.88, wave=0.06)], "robe_red", 0.5)
    b.strip(k, ring(0.150, 1.055, 0.78), 0.050, 0.014, "gold", 0.6)


def kings_mantle(k):
    ring = lambda r, z, d: [(math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r * d - 0.004, z) for a in range(-155, 156, 31)]
    b.cloth(k, [ring(0.075, 1.50, 0.9), ring(0.180, 1.475, 0.78), ring(0.265, 1.40, 0.70), ring(0.282, 1.28, 0.72)], "fur", 0.6)
    for a in range(-150, 151, 25):  # tufts round the hem
        x, y = math.sin(math.radians(a)) * 0.280, -math.cos(math.radians(a)) * 0.202
        pebble(k, (x, y, 1.275), ((0.045, 0, 0), (0, 0.032, 0), (0, 0, 0.045)), "fur", 0.4 + 0.3 * (a % 2), 6, 4)


def kings_beard(k):
    lay_flesh(k, fused([((0, 0.072, 1.555), 0.040, (0, 0.110, 1.420), 0.052), ((0, 0.110, 1.42), 0.050, (0, 0.150, 1.215), 0.012),
                        ((-0.045, 0.045, 1.575), 0.024, (-0.030, 0.095, 1.46), 0.030), ((0.045, 0.045, 1.575), 0.024, (0.030, 0.095, 1.46), 0.030)],
                       voxel=0.009, smooth=2, faces=420), "white_hair", 0.6)
    for s in (-1, 1):
        b.strip(k, [(s * 0.072, 0.0, 1.690), (s * 0.092, -0.010, 1.60), (s * 0.098, 0.0, 1.50), (s * 0.090, 0.03, 1.42)], 0.05, 0.022, "white_hair", 0.5, up=(0, 1, 0))
    b.strip(k, [(-0.05, -0.075, 1.72), (-0.05, -0.108, 1.62), (-0.055, -0.13, 1.46), (-0.05, -0.15, 1.33)], 0.10, 0.02, "white_hair", 0.45, up=(1, 0, 0))
    b.strip(k, [(0.05, -0.075, 1.72), (0.05, -0.108, 1.62), (0.055, -0.13, 1.46), (0.05, -0.15, 1.33)], 0.10, 0.02, "white_hair", 0.55, up=(1, 0, 0))


# --- how the household moves ---------------------------------------------------------------------------------
def pose(base, **changes):
    out = dict(base)
    for joint, value in changes.items():
        out[joint] = value
    return out


STAND = {"at": (0, 0, -0.030), "hips": (-5, 0, 0), "spine": (-7, 0, 0), "chest": (-7, 0, 0), "head": (13, 0, 0), "jaw": (-6, 0, 0),
         "upper_arm_r": (22, -12, 0), "lower_arm_r": (58, 0, 0), "hand_r": (-12, 0, 0), "upper_arm_l": (20, 12, 0), "lower_arm_l": (42, 0, 0),
         "upper_leg_r": (4, -3, 0), "lower_leg_r": (-12, 0, 0), "foot_r": (12, 0, 0), "upper_leg_l": (22, 3, 0), "lower_leg_l": (-24, 0, 0), "foot_l": (6, 0, 0)}
WIND_SLASH = pose(STAND, at=(0, -0.06, -0.05), spine=(-2, 0, -14), chest=(-2, 0, -30), head=(8, 0, 38), upper_arm_r=(96, 0, -74), lower_arm_r=(64, 0, 0), hand_r=(-40, 0, 0),
                  upper_arm_l=(44, 6, 0), lower_arm_l=(48, 0, -10), upper_leg_r=(-6, -3, 0), lower_leg_r=(-22, 0, 0))
SLASHED = pose(STAND, at=(0, 0.16, -0.08), hips=(-8, 0, 6), spine=(-12, 0, 14), chest=(-10, 0, 30), head=(16, 0, -32), upper_arm_r=(84, 0, 46), lower_arm_r=(12, 0, 0), hand_r=(-84, 0, 0),
               upper_arm_l=(-12, 22, 0), lower_arm_l=(36, 0, 0), upper_leg_r=(-14, -3, 0), lower_leg_r=(-22, 0, 0), upper_leg_l=(40, 3, 0), lower_leg_l=(-42, 0, 0))
SLASH_END = pose(SLASHED, chest=(-14, 0, 42), upper_arm_r=(64, 0, 68), lower_arm_r=(30, 0, 0), hand_r=(-70, 0, 0))
WIND_CHOP = pose(STAND, at=(0, -0.05, -0.02), spine=(4, 0, 0), chest=(12, 0, -8), head=(-2, 0, 6), upper_arm_r=(164, -8, 0), lower_arm_r=(58, 0, 0), hand_r=(-16, 0, 0),
                 upper_arm_l=(70, 4, 0), lower_arm_l=(40, 0, 0))
CHOPPED = pose(STAND, at=(0, 0.18, -0.14), hips=(-16, 0, 0), spine=(-20, 0, 6), chest=(-20, 0, 10), head=(38, 0, -8), upper_arm_r=(64, 0, 8), lower_arm_r=(10, 0, 0), hand_r=(-64, 0, 0),
               upper_arm_l=(-20, 16, 0), upper_leg_r=(2, -3, 0), lower_leg_r=(-34, 0, 0), upper_leg_l=(54, 3, 0), lower_leg_l=(-56, 0, 0), foot_l=(10, 0, 0))
REELING = pose(STAND, at=(0, -0.10, -0.04), spine=(10, 0, 8), chest=(18, 0, 16), head=(22, 10, -10), jaw=(-26, 0, 0), upper_arm_r=(30, -46, 0), lower_arm_r=(40, 0, 0), upper_arm_l=(26, 50, 0), lower_arm_l=(36, 0, 0))
STAGGERED = pose(REELING, at=(0, -0.22, -0.12), hips=(8, 0, 0), spine=(-14, 0, -8), chest=(-24, 0, -10), head=(-20, 0, 14), upper_leg_r=(-22, -6, 0), lower_leg_r=(-20, 0, 0), upper_leg_l=(26, 6, 0), lower_leg_l=(-44, 0, 0))
GUARD = pose(STAND, at=(0, 0, -0.09), chest=(-12, 0, -16), head=(18, 0, 16), upper_arm_l=(74, 0, -22), lower_arm_l=(62, 0, -34), upper_arm_r=(6, -16, 0), lower_arm_r=(74, 0, 0),
             upper_leg_r=(-4, -3, 0), lower_leg_r=(-26, 0, 0), upper_leg_l=(36, 3, 0), lower_leg_l=(-46, 0, 0), foot_l=(12, 0, 0))
LAID_OUT = {"at": (0, 0, 0), "jaw": (-4, 0, 0), "upper_arm_r": (26, -4, 0), "lower_arm_r": (104, 0, 52), "hand_r": (-40, 0, 0), "upper_arm_l": (26, 4, 0), "lower_arm_l": (104, 0, -52), "head": (-10, 0, 0)}
CROUCH = pose(STAND, at=(0, 0.04, -0.46), hips=(-26, 0, 0), spine=(-22, 0, 0), chest=(-18, 0, 0), head=(44, 0, 0), upper_leg_r=(104, -6, 0), lower_leg_r=(-124, 0, 0), foot_r=(24, 0, 0),
              upper_leg_l=(74, 6, 0), lower_leg_l=(-104, 0, 0), foot_l=(34, 0, 0), upper_arm_r=(48, -16, 0), lower_arm_r=(30, 0, 0), upper_arm_l=(66, 10, 0), lower_arm_l=(12, 0, 0))
FALLEN = pose(b.SPRAWLED)
DRAWN = pose(STAND, at=(0, -0.03, -0.03), hips=(0, 0, -40), spine=(-2, 0, -16), chest=(0, 0, -20), head=(6, 0, 74), upper_arm_l=(88, 0, 66), lower_arm_l=(4, 0, 0), hand_l=(-6, 0, 0),
             upper_arm_r=(84, -6, 52), lower_arm_r=(24, 0, 118), hand_r=(0, 0, 0), upper_leg_r=(0, -8, 0), upper_leg_l=(12, 8, 0))
NOCKING = pose(DRAWN, upper_arm_l=(62, 0, 50), lower_arm_l=(28, 0, 0), upper_arm_r=(60, 0, 40), lower_arm_r=(40, 0, 60))
LOOSED = pose(DRAWN, upper_arm_r=(80, -30, 20), lower_arm_r=(56, 0, 90), chest=(4, 0, -26))
SIT_UP = pose(b.SLUMPED, spine=(-6, 0, 0), chest=(-4, 0, 0), head=(2, 0, 0), jaw=(-20, 0, 0), upper_arm_r=(58, 0, -4), lower_arm_r=(48, 0, 24), upper_arm_l=(58, 0, 4), lower_arm_l=(48, 0, -24))
PUSH_UP = pose(STAND, at=(0, 0.06, -0.24), hips=(-24, 0, 0), spine=(-18, 0, 0), chest=(-12, 0, 0), head=(36, 0, 0), upper_leg_r=(66, 0, 0), lower_leg_r=(-62, 0, 0), upper_leg_l=(68, 0, 0), lower_leg_l=(-60, 0, 0),
               upper_arm_r=(44, 0, 0), lower_arm_r=(20, 0, 0), upper_arm_l=(44, 0, 0), lower_arm_l=(20, 0, 0))


def gait(reach, knee, lean, bob, arms, guard=False):
    def at(t):
        a = TAU * t
        s, c = math.sin(a), math.cos(a)
        out = pose(STAND, at=(0, 0, -0.045 + bob * abs(c)), hips=(-lean * 0.4, 3 * s, 5 * s), spine=(-lean * 0.35, -2 * s, -4 * s), chest=(-lean * 0.35, 0, -7 * s), head=(lean * 0.95, 2 * s, 5 * s),
                   jaw=(-6 - 6 * abs(s), 0, 0),
                   upper_leg_r=(6 + lean * 0.4 + reach * s, -3, 0), lower_leg_r=(-10 - knee * max(0, c), 0, 0), foot_r=(8 + 8 * s, 0, 0),
                   upper_leg_l=(6 + lean * 0.4 - reach * s, 3, 0), lower_leg_l=(-10 - knee * max(0, -c), 0, 0), foot_l=(8 - 8 * s, 0, 0),
                   upper_arm_r=(20 - arms * s, -12, 0), lower_arm_r=(56 - arms * 0.4 * s, 0, 0), upper_arm_l=(14 + arms * s, 12, 0), lower_arm_l=(36 + arms * 0.5 * s, 0, 0))
        if guard:
            out.update({j: GUARD[j] for j in ("upper_arm_l", "lower_arm_l", "upper_arm_r", "lower_arm_r")})
            out["chest"] = (GUARD["chest"][0], 0, GUARD["chest"][2] - 4 * s)
        return out
    return at


def breathe(base, sway=1.0):
    def at(t):
        a = TAU * t
        return pose(base, at=tuple(Vector(base.get("at", (0, 0, 0))) + Vector((0.008 * sway * math.sin(a), 0, 0.006 * math.sin(2 * a)))),
                    chest=tuple(Vector(base.get("chest", (0, 0, 0))) + Vector((2.2 * math.sin(2 * a), 1.6 * sway * math.sin(a), 0))),
                    head=tuple(Vector(base.get("head", (0, 0, 0))) + Vector((2.0 * math.sin(2 * a + 1), 3.0 * sway * math.sin(a + 0.6), 3.0 * sway * math.sin(a)))),
                    jaw=tuple(Vector(base.get("jaw", (0, 0, 0))) + Vector((-4 - 4 * math.sin(3 * a), 0, 0))))
    return at


HOUSEHOLD = {
    "idle-loop": (2.6, breathe(STAND)),
    "walk-loop": (1.05, gait(23, 36, 10, 0.022, 12)),
    "run-loop": (0.72, gait(38, 66, 22, 0.040, 26)),
    "guard-loop": (2.4, breathe(GUARD, 0.6)),
    "guard_walk-loop": (1.15, gait(18, 30, 14, 0.018, 0, True)),
    "slash": [(0, STAND), (0.46, WIND_SLASH, "soft"), (0.58, WIND_SLASH), (0.72, SLASHED, "hard"), (0.84, SLASH_END, "soft"), (1.30, STAND)],
    "chop": [(0, STAND), (0.52, WIND_CHOP, "soft"), (0.70, WIND_CHOP), (0.84, CHOPPED, "hard"), (1.04, CHOPPED), (1.55, STAND)],
    "quick": [(0, STAND), (0.26, WIND_SLASH, "soft"), (0.34, WIND_SLASH), (0.45, SLASHED, "hard"), (0.55, SLASH_END, "soft"), (0.90, STAND)],
    "hit": [(0, STAND), (0.07, REELING, "soft"), (0.42, STAND)],
    "stagger": [(0, STAND), (0.12, REELING, "soft"), (0.42, STAGGERED), (0.95, STAGGERED), (1.35, STAND)],
    "block_hit": [(0, GUARD), (0.06, pose(GUARD, at=(0, -0.10, -0.12), upper_arm_l=(64, 0, -10), lower_arm_l=(84, 0, -44), chest=(-2, 0, -26)), "soft"), (0.34, GUARD)],
    "laid_out-loop": (1.0, lambda t: LAID_OUT),
    "step_out": [(0, LAID_OUT), (0.45, pose(LAID_OUT, head=(4, 0, 0), jaw=(-24, 0, 0)), "soft"), (0.8, pose(LAID_OUT, head=(4, 0, 0))),
                 (1.25, pose(STAND, at=(0, 0.05, -0.05), upper_leg_l=(40, 3, 0), lower_leg_l=(-40, 0, 0), upper_arm_r=(40, -30, 0), upper_arm_l=(50, 20, 0), jaw=(-26, 0, 0))), (1.6, STAND)],
    "fallen-loop": (1.0, lambda t: FALLEN),
    "rise": [(0, FALLEN), (0.35, pose(FALLEN, head=(40, 0, 0), chest=(16, 0, 0), jaw=(-20, 0, 0)), "soft"), (1.05, CROUCH), (1.35, CROUCH), (2.0, STAND)],
    "sit-loop": (3.0, lambda t: b.SLUMPED),
    "sit_left-loop": (3.0, lambda t: b.SLUMPED_LEFT),
    "sit_back-loop": (3.0, lambda t: b.LEANING_BACK),
    "sit_rise": [(0, b.SLUMPED), (0.35, pose(b.SLUMPED, head=(-10, 0, 0), jaw=(-6, 0, 0))), (0.85, SIT_UP), (1.15, SIT_UP), (1.55, PUSH_UP), (2.0, STAND)],
    "aim": [(0, STAND), (0.40, NOCKING, "soft"), (0.95, DRAWN)],
    "aim_hold-loop": (1.6, breathe(DRAWN, 0.4)),
    "loose": [(0, DRAWN), (0.07, LOOSED, "soft"), (0.35, LOOSED), (0.8, STAND)],
    "bow-loop": (3.4, breathe(b.BOWING, 0.7)),
    "dance-loop": (4.2, breathe(b.DANCING, 1.6)),
    "drop": [(0, b.BOWING), (0.18, pose(CROUCH, at=(0, 0, -0.50)), "hard"), (0.75, CROUCH), (1.3, STAND)],
}

# The king carries his cup level through everything; only the last clips let it go.
CUP = {"upper_arm_l": (34, 16, 0), "lower_arm_l": (66, 0, -6), "hand_l": (0, 0, 0)}


def level(p, extra=0.0):
    """Turn the wrist so the cup stays upright whatever the arm does."""
    tilt = sum(p.get(j, (0, 0, 0))[0] for j in ("hips", "spine", "chest", "upper_arm_l", "lower_arm_l"))
    return pose(p, hand_l=(100 - tilt + extra, 0, 0))


K_STAND = level(pose(STAND, at=(0, 0, -0.02), hips=(-3, 0, 0), spine=(-4, 0, 0), chest=(-3, 0, -8), head=(6, 0, 8), upper_arm_r=(8, -16, 0), lower_arm_r=(16, 0, 0), hand_r=(-50, 0, 0), **CUP))
K_SEATED = level(pose(b.LEANING_BACK, at=(0, 0, -0.46), hips=(4, 0, 0), spine=(-2, 0, 0), chest=(-6, 0, 0), head=(-16, 0, 4), jaw=(-4, 0, 0), upper_arm_r=(34, -18, 0), lower_arm_r=(52, 0, 0), hand_r=(-90, 0, 0), **CUP))
K_LIFT = level(pose(K_SEATED, head=(6, 0, -30), chest=(-2, 0, -10)))
K_WIND = level(pose(WIND_SLASH, at=(0, -0.10, -0.06), **CUP))
K_CUT = level(pose(SLASHED, at=(0, 0.26, -0.10), **CUP))
K_CUT_END = level(pose(SLASH_END, at=(0, 0.26, -0.10), **CUP))
K_HIGH = level(pose(WIND_CHOP, at=(0, -0.10, 0.0), upper_arm_r=(172, -4, 0), lower_arm_r=(46, 0, 0), **CUP))
K_DOWN = level(pose(CHOPPED, at=(0, 0.26, -0.20), **CUP))
K_BACK = level(pose(STAND, at=(0, 0.05, -0.08), spine=(-6, 0, 20), chest=(-4, 0, 38), head=(10, 0, -46), upper_arm_r=(86, 0, 74), lower_arm_r=(34, 0, 0), hand_r=(-80, 0, 0), **CUP))
K_WIDE = level(pose(STAND, at=(0, 0.20, -0.12), spine=(-10, 0, -20), chest=(-6, 0, -46), head=(12, 0, 40), upper_arm_r=(86, 0, -60), lower_arm_r=(6, 0, 0), hand_r=(-86, 0, 0), upper_leg_l=(36, 3, 0), lower_leg_l=(-38, 0, 0), **CUP))
K_TOAST = level(pose(K_STAND, chest=(8, 0, 10), head=(20, 0, -10), jaw=(-28, 0, 0), upper_arm_l=(128, 14, 0), lower_arm_l=(30, 0, 0)))
K_REACH = level(pose(K_STAND, chest=(4, 0, -12), head=(16, 0, -10), upper_arm_r=(168, -10, 0), lower_arm_r=(8, 0, 0), hand_r=(-10, 0, 0)))
K_PULL = level(pose(K_STAND, at=(0, 0, -0.16), spine=(-12, 0, 0), chest=(-14, 0, -10), upper_arm_r=(70, -10, 0), lower_arm_r=(92, 0, 0), hand_r=(-20, 0, 0), upper_leg_r=(28, -3, 0), lower_leg_r=(-46, 0, 0), upper_leg_l=(34, 3, 0), lower_leg_l=(-46, 0, 0)))
K_KNEEL = level(pose(b.KNEELING, at=(0, 0, -0.44), spine=(-10, 0, 0), chest=(-12, 0, 0), head=(-10, 0, 8), upper_arm_r=(40, -14, 0), lower_arm_r=(40, 0, 0), hand_r=(-90, 0, 0), **CUP))
K_LOOK = level(pose(K_KNEEL, head=(-22, 0, 24), upper_arm_l=(62, 4, 0), lower_arm_l=(66, 0, -18), upper_arm_r=(10, -10, 0), lower_arm_r=(10, 0, 0)))
K_SPILL = pose(K_LOOK, hand_l=(-30, 0, 60), head=(-30, 0, 20), chest=(-20, 0, 0), jaw=(-24, 0, 0), upper_arm_l=(40, 4, 0), lower_arm_l=(30, 0, -10))


def kings_walk(t):
    a = TAU * t
    s = math.sin(a)
    p = gait(20, 32, 5, 0.016, 6)(t)
    return level(pose(p, chest=(-3, 0, -8 - 5 * s), head=(6, 0, 8), upper_arm_r=(8 - 6 * s, -16, 0), lower_arm_r=(16, 0, 0), hand_r=(-50, 0, 0), **CUP))


KINGLY = {
    "throne-loop": (4.0, breathe(K_SEATED, 0.3)),
    "throne_rise": [(0, K_SEATED), (0.9, K_LIFT), (1.6, K_LIFT), (2.6, level(pose(PUSH_UP, **CUP))), (3.4, K_STAND)],
    "king_idle-loop": (3.0, lambda t: level(breathe(K_STAND, 0.5)(t))),
    "king_walk-loop": (1.35, kings_walk),
    "king_slash": [(0, K_STAND), (0.55, K_WIND, "soft"), (0.72, K_WIND), (0.88, K_CUT, "hard"), (1.0, K_CUT_END, "soft"), (1.6, K_STAND)],
    "king_slam": [(0, K_STAND), (0.75, K_HIGH, "soft"), (1.05, K_HIGH), (1.20, K_DOWN, "hard"), (1.75, K_DOWN), (2.4, K_STAND)],
    "king_sweep": [(0, K_STAND), (0.60, K_BACK, "soft"), (0.80, K_BACK), (1.02, K_WIDE, "hard"), (1.2, K_WIDE), (1.8, K_STAND)],
    "king_toast": [(0, K_STAND), (0.6, K_TOAST, "soft"), (1.6, K_TOAST), (2.1, K_STAND)],
    "king_ring": [(0, K_STAND), (0.6, K_REACH, "soft"), (0.85, K_PULL, "hard"), (1.15, K_PULL), (1.6, K_REACH), (1.85, K_PULL, "hard"), (2.1, K_PULL), (2.8, K_STAND)],
    "king_stagger": [(0, K_STAND), (0.18, level(pose(REELING, **CUP)), "soft"), (0.7, K_KNEEL), (2.3, K_KNEEL), (3.0, K_STAND)],
    "king_die": [(0, K_STAND), (0.25, level(pose(REELING, **CUP)), "soft"), (1.1, K_KNEEL), (2.0, K_LOOK), (3.4, K_LOOK), (4.1, K_SPILL), (4.8, K_SPILL)],
}


def skeleton():
    fresh_scene()
    rig = make_rig("Household", b.JOINTS)
    layers = {}

    def layer(name, *pieces):
        layers[name] = Layer(name, len(layers) + 1)
        for joint, draw in pieces:
            layers[name].put(joint, draw)

    layers["Body"] = Layer("Body", 1)
    b.body(layers["Body"].put)
    layer("Eyes", ("head", b.eyes))
    layer("RagsRed", ("hips", lambda k: b.waist_cloth(k, "robe_red", 0.5, 0.44, 0.2, 3)), ("chest", lambda k: b.collar(k, "robe_red", 0.55)))
    layer("RagsBlue", ("hips", lambda k: b.waist_cloth(k, "robe_blue", 0.5, 0.40, 0.16, 5)), ("chest", lambda k: b.collar(k, "robe_blue", 0.55)))
    layer("RagsOchre", ("hips", lambda k: b.waist_cloth(k, "robe_ochre", 0.5, 0.36, 0.2, 7)))
    layer("RagsPlain", ("hips", lambda k: b.waist_cloth(k, "linen", 0.35, 0.34, 0.2, 9)))
    layer("Finery", ("chest", b.necklace), ("head", lambda k: b.circlet(k, "gold", 0)))
    layer("Tabard", ("chest", lambda k: b.tabard(k, "robe_blue")))
    layer("Helmet", ("head", b.helmet))
    layer("HornedHelmet", ("head", lambda k: b.helmet(k, True)))
    layer("Mail", ("chest", b.breastplate), ("upper_arm_r", lambda k: b.pauldron(k, 1)), ("upper_arm_l", lambda k: b.pauldron(k, -1)),
          ("lower_leg_r", lambda k: b.greave(k, 1)), ("lower_leg_l", lambda k: b.greave(k, -1)))
    layer("Cape", ("chest", lambda k: b.cape(k, "robe_blue")))
    layer("Apron", ("chest", b.apron), ("head", b.cook_cap))
    layer("Sword", ("hand_r", guard_sword))
    layer("Knife", ("hand_r", carving_knife))
    layer("Candlestick", ("hand_r", candlestick))
    layer("Cleaver", ("hand_r", cleaver))
    layer("Axe", ("hand_r", war_axe))
    layer("Shield", ("hand_l", round_shield))
    layer("Bow", ("hand_l", bow))
    layer("Crown", ("head", lambda k: b.circlet(k, "gold", 8, 0.075, 1.712, 0.090)))
    layer("KingRobe", ("hips", kings_robe), ("chest", kings_mantle), ("chest", lambda k: b.cape(k, "robe_red", 0.5, 1.30, 0.27)), ("head", kings_beard),
          ("chest", b.breastplate), ("lower_leg_r", lambda k: b.greave(k, 1, "gold")), ("lower_leg_l", lambda k: b.greave(k, -1, "gold")))
    layer("KingSword", ("hand_r", kings_sword))
    layer("Goblet", ("hand_l", goblet))
    meshes = [each.build(rig) for each in layers.values()]
    add_clips(rig, {**HOUSEHOLD, **KINGLY})
    export_rig("household", rig, meshes)

    # The same bones apart, each standing at its own joint, for when somebody hits one hard enough.
    fresh_scene()
    pieces = {}

    def keep(joint, draw):
        pieces[joint] = k = Kit(joint, 1)
        with k.at(matrix=Matrix.Translation(-Vector(b.JOINTS[joint][1]))):
            draw(k)

    b.body(keep)
    export("loose_bones", [k.build(reach=0.2, rays=16, ground=False, floor=0.25) for k in pieces.values()])


# --- spiders ---------------------------------------------------------------------------------------------------
LEG_BEARINGS = (38, 74, 108, 146)  # degrees from straight ahead
LEG_NAMES = [f"{part}_{i}{side}" for side in "rl" for i in range(4) for part in ("hip", "knee", "claw")]


def spider_joints():
    joints = {"body": (None, (0, 0, 0.42)), "head": ("body", (0, 0.16, 0.43)), "belly": ("body", (0, -0.16, 0.44)),
              "fang_r": ("head", (0.045, 0.36, 0.38)), "fang_l": ("head", (-0.045, 0.36, 0.38))}
    for side, s in (("r", 1), ("l", -1)):
        for i, bearing in enumerate(LEG_BEARINGS):
            a = math.radians(bearing)
            out = Vector((s * math.sin(a), math.cos(a), 0))
            hip = Vector((0, 0.02, 0.42)) + out * 0.17
            knee = hip + out * 0.34 + Vector((0, 0, 0.34))
            claw = hip + out * (0.80 if i in (1, 2) else 0.92) + Vector((0, 0, -0.10))
            joints[f"hip_{i}{side}"] = ("body", tuple(hip))
            joints[f"knee_{i}{side}"] = (f"hip_{i}{side}", tuple(knee))
            joints[f"claw_{i}{side}"] = (f"knee_{i}{side}", tuple(claw))
    return joints


def spider():
    fresh_scene()
    joints = spider_joints()
    rig = make_rig("Spider", joints)
    skin = Layer("Body", 3)

    def segment(a, z, r0, r1, tone):
        def draw(k):
            p, q = Vector(a), Vector(z)
            with k.at(*p, matrix=aim(q - p, (0, 0, 1))):
                long = (q - p).length
                tube(k, [(-r0 * 0.4, 0.0), (0, r0), (long * 0.35, r0 * 1.15), (long * 0.92, r1), (long, r1 * 1.05), (long + r1 * 0.5, 0.0)], 6, "chitin", tone)
                for j in range(4):  # bristles
                    f = 0.18 + 0.2 * j
                    with k.at(0, 0, long * f, 97.0 * j):
                        k.face([(0, 0, 0), (0, 0, 0.02), (r0 * 2.4, 0, 0.05)], "chitin", tone=0.9)
                        k.face([(0, 0, 0.02), (0, 0, 0), (r0 * 2.4, 0, 0.05)], "chitin", tone=0.9)
        return draw

    def thorax(k):
        lay_flesh(k, fused([((0, -0.08, 0.42), 0.13, (0, 0.12, 0.43), 0.145)], voxel=0.03, smooth=2, faces=260), "chitin", 0.4)

    def head(k):
        lay_flesh(k, fused([((0, 0.20, 0.43), 0.125, (0, 0.33, 0.42), 0.095), ((-0.05, 0.36, 0.40), 0.05, (0.05, 0.36, 0.40), 0.05)], voxel=0.022, smooth=2, faces=260), "chitin", 0.55)

    def belly(k):
        lay_flesh(k, fused([((0, -0.30, 0.50), 0.20, (0, -0.52, 0.56), 0.27), ((0, -0.52, 0.56), 0.26, (0, -0.80, 0.50), 0.12)], voxel=0.04, smooth=3, faces=420,
                           press=lambda p, n: p + n * (0.012 * __import__("numpy").sin(p[:, 1] * 38))[:, None]), "chitin", 0.35)
        for y, w in ((-0.36, 0.035), (-0.47, 0.055), (-0.58, 0.050), (-0.69, 0.030)):  # a pale crown marked down its back
            top = 0.50 + 0.31 * math.sqrt(max(0.0, 1 - ((y + 0.52) / 0.42) ** 2)) - 0.028
            for q in ([(-w, y, top - 0.006), (0, y - 0.055, top - 0.004), (w, y, top - 0.006), (0, y + 0.055, top + 0.006)],):
                k.face([(x, yy, z + 0.018) for x, yy, z in q], "bone", tone=0.8)

    def fang(s):
        def draw(k):
            pts = [Vector((s * 0.045, 0.37, 0.39)), Vector((s * 0.052, 0.45, 0.35)), Vector((s * 0.040, 0.46, 0.26)), Vector((s * 0.026, 0.43, 0.20))]
            for (p, q), (r0, r1) in zip(zip(pts[:-1], pts[1:]), ((0.036, 0.030), (0.030, 0.016), (0.016, 0.001))):
                with k.at(*p, matrix=aim(q - p, (1, 0, 0))):
                    tube(k, [(0, r0), ((q - p).length, r1)], 7, "horn", 0.4)
        return draw

    skin.put("body", thorax)
    skin.put("head", head)
    skin.put("belly", belly)
    skin.put("fang_r", fang(1))
    skin.put("fang_l", fang(-1))
    for side in "rl":
        for i in range(4):
            hip, knee, claw = (Vector(joints[f"{part}_{i}{side}"][1]) for part in ("hip", "knee", "claw"))
            tip = claw + (claw - knee) * 0.10
            tip.z = 0.0
            skin.put(f"hip_{i}{side}", segment(hip, knee, 0.042, 0.032, 0.5))
            skin.put(f"knee_{i}{side}", segment(knee, claw, 0.032, 0.020, 0.6))
            skin.put(f"claw_{i}{side}", segment(claw, tip, 0.020, 0.006, 0.8))
    glow = Layer("Eyes", 4)

    def many_eyes(k):
        for x, y, z, r in ((0.040, 0.418, 0.455, 0.022), (0.092, 0.372, 0.468, 0.016), (0.030, 0.400, 0.505, 0.014), (0.075, 0.345, 0.512, 0.012)):
            for s in (-1, 1):
                pebble(k, (s * x, y, z), ((r, 0, 0), (0, r * 0.7, 0), (0, 0, r)), "spider_eye", 0.8, 6, 4)

    glow.put("head", many_eyes)

    def leg_turn(i, side, lift, sweep):
        """Raise a leg by `lift` degrees and sweep it forward by `sweep`."""
        s = 1 if side == "r" else -1
        a = math.radians(LEG_BEARINGS[i])
        # Lifting turns about the level axis across the leg.
        ax = (math.cos(a) * lift, -s * math.sin(a) * lift)
        return (ax[0], ax[1], s * sweep)

    def stance(at=(0, 0, 0), body=(0, 0, 0), head=(0, 0, 0), belly=(0, 0, 0), fangs=0.0, legs=lambda i, side: (0, 0, 0)):
        p = {"at": at, "body": body, "head": head, "belly": belly, "fang_r": (fangs, 0, 0), "fang_l": (fangs, 0, 0)}
        for side in "rl":
            for i in range(4):
                lift, sweep, curl = legs(i, side)
                p[f"hip_{i}{side}"] = leg_turn(i, side, lift, sweep)
                p[f"knee_{i}{side}"] = leg_turn(i, side, curl, 0)
        return p

    def scuttle(stride, lift):
        def at(t):
            def legs(i, side):
                phase = TAU * (t + 0.5 * ((i + (side == "l")) % 2) + 0.06 * i)
                up = max(0.0, math.sin(phase))
                return lift * up, stride * math.cos(phase), -lift * 0.8 * up
            return stance((0, 0, 0.012 * math.sin(2 * TAU * t)), (1.5 * math.sin(2 * TAU * t), 0, 2 * math.sin(TAU * t)), belly=(3 * math.sin(2 * TAU * t + 1), 0, 4 * math.sin(TAU * t)), legs=legs)
        return at

    rest = stance()
    crouch = stance((0, -0.10, -0.14), (10, 0, 0), (12, 0, 0), (-10, 0, 0), 20, lambda i, side: (16, -8, -14))
    leap = stance((0, 0.22, 0.10), (-6, 0, 0), (-14, 0, 0), (14, 0, 0), -34, lambda i, side: (14, 26 if i < 2 else -18, -10))
    bite = stance((0, 0.26, -0.06), (-14, 0, 0), (-22, 0, 0), (18, 0, 0), 26, lambda i, side: (2, 14 if i < 2 else -10, 0))
    rear = stance((0, -0.06, 0.12), (40, 0, 0), (12, 0, 0), (-26, 0, 0), -36, lambda i, side: ((64, 26, -34) if i == 0 else (34, 14, -16) if i == 1 else (-26, -8, 10)))
    flinch = stance((0, -0.12, -0.06), (8, 0, 8), (14, 0, 12), (0, 0, -10), -20, lambda i, side: (18, -12, -8))
    curl = stance((0, 0, 0.16), (180, 0, 10), (-20, 0, 0), (-16, 0, 0), 30, lambda i, side: (62, 0, -118))
    hang = stance((0, 0, 0), (-84, 0, 0), (-10, 0, 0), (0, 0, 0), 0, lambda i, side: (44, 0, -84))
    clips = {
        "idle-loop": (2.2, lambda t: stance((0, 0, 0.01 * math.sin(TAU * t)), (math.sin(TAU * t), 0, 0), (2 * math.sin(TAU * t + 1), 0, 0), (3 * math.sin(TAU * t), 0, 0), 6 * math.sin(2 * TAU * t),
                                            lambda i, side: ((10 * max(0, math.sin(TAU * t * 2)), 6, 0) if (i, side) == (0, "r") else (0, 0, 0)))),
        "walk-loop": (0.52, scuttle(20, 24)),
        "run-loop": (0.34, scuttle(27, 28)),
        "bite": [(0, rest), (0.34, crouch, "soft"), (0.50, crouch), (0.62, leap, "hard"), (0.72, bite, "hard"), (0.88, bite), (1.20, rest)],
        "rear": [(0, rest), (0.35, rear, "soft"), (0.95, rear), (1.25, rest)],
        "spit": [(0, rest), (0.40, crouch, "soft"), (0.62, crouch), (0.74, stance((0, 0.08, 0.02), (16, 0, 0), (18, 0, 0), (-20, 0, 0), -40, lambda i, side: (0, 6, 0)), "hard"), (1.15, rest)],
        "hit": [(0, rest), (0.08, flinch, "soft"), (0.40, rest)],
        "stagger": [(0, rest), (0.10, flinch, "soft"), (0.9, flinch), (1.2, rest)],
        "die": [(0, rest), (0.12, flinch, "soft"), (0.55, stance((0, 0, 0.30), (110, 0, 6), legs=lambda i, side: (30, 0, -40)), "even"), (0.85, curl, "hard"), (1.05, pose(curl, at=(0, 0, 0.19))), (1.3, curl)],
        "hang-loop": (2.8, lambda t: pose(hang, body=(-84, 0, 14 * math.sin(TAU * t)))),
        "land": [(0, hang), (0.16, crouch, "hard"), (0.5, crouch), (0.8, rest)],
    }
    meshes = [skin.build(rig, 0.35), glow.build(rig, shade=False)]
    add_clips(rig, clips)
    export_rig("spider", rig, meshes)


# --- the priest --------------------------------------------------------------------------------------------------
WRAITH_JOINTS = {
    "root": (None, (0, 0, 1.10)), "chest": ("root", (0, 0, 1.42)), "head": ("chest", (0, 0.02, 1.80)), "trail": ("root", (0, -0.02, 0.86)), "wisp": ("trail", (0, -0.06, 0.46)),
    "upper_arm_r": ("chest", (0.24, 0, 1.68)), "lower_arm_r": ("upper_arm_r", (0.30, 0.02, 1.34)), "hand_r": ("lower_arm_r", (0.32, 0.06, 1.02)),
    "upper_arm_l": ("chest", (-0.24, 0, 1.68)), "lower_arm_l": ("upper_arm_l", (-0.30, 0.02, 1.34)), "hand_l": ("lower_arm_l", (-0.32, 0.06, 1.02)),
}


def wraith():
    fresh_scene()
    rig = make_rig("Priest", WRAITH_JOINTS)
    shroud, lit = Layer("Shroud", 5), Layer("Face", 6)

    def ring(r, z, d=0.8, y=0.0, n=16, wave=0.0, seed=0.0):
        return [(math.cos(TAU * i / n) * r * (1 + wave * math.sin(i * 2.1 + seed)), y + math.sin(TAU * i / n) * r * d * (1 + wave * math.cos(i * 1.7 + seed)), z + wave * 0.12 * math.sin(i * 2.9 + seed)) for i in range(n + 1)]

    def hood(k):
        """Open in front, with a peak that hangs forward over the brow."""
        def arc(r, z, gap, d=1.05, y=0.0):
            return [(math.sin(math.radians(a)) * r, y - math.cos(math.radians(a)) * r * d, z) for a in [gap / 2 + (360 - gap) * i / 14 - 180 for i in range(15)]]

        rows = [arc(0.03, 2.13, 20), arc(0.125, 2.08, 40), arc(0.180, 1.97, 74), arc(0.192, 1.84, 82), arc(0.200, 1.74, 78), arc(0.245, 1.655, 40, 0.9)]
        rows = [[(x, y + (0.05 if j < 2 else 0.0), z) for x, y, z in row] for j, row in enumerate(rows)]
        b.cloth(k, rows, "shroud", 0.5)

    shroud.put("head", hood)
    shroud.put("chest", lambda k: b.cloth(k, [ring(0.17, 1.74, 0.8), ring(0.29, 1.66, 0.62), ring(0.27, 1.48, 0.70), ring(0.22, 1.24, 0.80, wave=0.03)], "shroud", 0.55))
    shroud.put("root", lambda k: b.cloth(k, [ring(0.23, 1.28, 0.80, wave=0.03), ring(0.26, 1.06, 0.84, wave=0.05), ring(0.29, 0.82, 0.86, wave=0.07, seed=1)], "shroud", 0.45))
    shroud.put("trail", lambda k: b.cloth(k, [ring(0.28, 0.88, 0.86, -0.01, wave=0.07, seed=1), ring(0.30, 0.66, 0.86, -0.03, wave=0.10, seed=2), ring(0.27, 0.42, 0.84, -0.06, wave=0.16, seed=3)], "shroud", 0.35))
    shroud.put("wisp", lambda k: b.cloth(k, [ring(0.27, 0.48, 0.84, -0.05, wave=0.16, seed=3), ring(0.21, 0.26, 0.8, -0.10, wave=0.28, seed=4), ring(0.06, 0.02, 0.8, -0.18, wave=0.5, seed=5)], "shroud", 0.25))
    shroud.put("chest", lambda k: b.strip(k, [(-0.11, 0.17, 1.70), (-0.08, 0.215, 1.46), (-0.07, 0.20, 1.22)], 0.09, 0.012, "gold", 0.5, up=(1, 0, 0)))
    shroud.put("chest", lambda k: b.strip(k, [(0.11, 0.17, 1.70), (0.08, 0.215, 1.46), (0.07, 0.20, 1.22)], 0.09, 0.012, "gold", 0.5, up=(1, 0, 0)))
    for side, s in (("r", 1), ("l", -1)):
        up, mid, low = (Vector(WRAITH_JOINTS[f"{n}_{side}"][1]) for n in ("upper_arm", "lower_arm", "hand"))

        def sleeve(p, q, r0, r1, tone):
            def draw(k):
                with k.at(*p, matrix=aim(q - p, (0, 1, 0))):
                    tube(k, [(-0.03, r0 * 0.7), (0.02, r0), ((q - p).length + 0.03, r1)], 10, "shroud", tone, wobble=lambda a, z: 1 + 0.10 * math.sin(4 * a + 9 * z))
            return draw

        shroud.put(f"upper_arm_{side}", sleeve(up, mid, 0.095, 0.105, 0.5))
        shroud.put(f"lower_arm_{side}", sleeve(mid, low + Vector((0, 0, 0.06)), 0.10, 0.155, 0.45))

        def claw(k, s=s, low=low):
            k.box(low.x, low.y, low.z - 0.06, 0.03, 0.07, 0.08, "bone", cell=9, tone=0.6)
            for i in range(4):
                y = low.y - 0.03 + i * 0.021
                b.strip(k, [(low.x, y, low.z - 0.05), (low.x - s * 0.006, y + 0.015, low.z - 0.13), (low.x - s * 0.03, y + 0.045, low.z - 0.21)], 0.014, 0.014, "bone", 0.6, up=(0, 1, 0))
            b.strip(k, [(low.x, low.y + 0.03, low.z - 0.01), (low.x - s * 0.02, low.y + 0.075, low.z - 0.07), (low.x - s * 0.05, low.y + 0.09, low.z - 0.13)], 0.014, 0.014, "bone", 0.6, up=(0, 1, 0))

        shroud.put(f"hand_{side}", claw)

    def face(k):
        with k.at(0, 0.03, 0.235):
            b.skull(k)
            b.jaw(k)

    shroud.put("head", face)

    def stare(k):
        with k.at(0, 0.034, 0.235):
            b.eyes(k)

    lit.put("head", stare)

    def drift(base, big=1.0):
        def at(t):
            a = TAU * t
            return pose(base, at=(0.03 * big * math.sin(a), 0, 0.05 * big * math.sin(2 * a)), trail=(-6 + 8 * math.sin(a - 0.8), 4 * math.sin(a), 0), wisp=(-10 + 14 * math.sin(a - 1.6), 8 * math.sin(a - 0.8), 0),
                        head=tuple(Vector(base.get("head", (0, 0, 0))) + Vector((3 * math.sin(a), 4 * math.sin(a + 1), 0))))
        return at

    calm = {"chest": (-8, 0, 0), "head": (-10, 0, 0), "upper_arm_r": (24, -8, 0), "lower_arm_r": (58, 0, 26), "upper_arm_l": (24, 8, 0), "lower_arm_l": (58, 0, -26), "trail": (-10, 0, 0), "wisp": (-16, 0, 0)}
    seek = {"chest": (-20, 0, 0), "root": (-14, 0, 0), "head": (20, 0, 0), "upper_arm_r": (76, -16, 0), "lower_arm_r": (22, 0, 0), "upper_arm_l": (62, 20, 0), "lower_arm_l": (34, 0, 0), "hand_r": (20, 0, 0), "trail": (-26, 0, 0), "wisp": (-24, 0, 0)}
    wind = pose(seek, at=(0, -0.12, 0.10), chest=(6, 0, -34), upper_arm_r=(130, 0, -56), lower_arm_r=(46, 0, 0), hand_r=(40, 0, 0), head=(10, 0, 30))
    rake = pose(seek, at=(0, 0.34, -0.06), chest=(-34, 0, 36), upper_arm_r=(70, 0, 46), lower_arm_r=(6, 0, 0), hand_r=(-10, 0, 0), head=(34, 0, -26))
    lift = pose(calm, at=(0, 0, 0.18), chest=(10, 0, 0), head=(14, 0, 0), jaw=(0, 0, 0), upper_arm_r=(122, 0, -48), lower_arm_r=(34, 0, 0), upper_arm_l=(122, 0, 48), lower_arm_l=(34, 0, 0))
    fling = pose(seek, at=(0, 0.16, 0.0), chest=(-26, 0, 0), upper_arm_r=(82, 0, 10), upper_arm_l=(82, 0, -10), lower_arm_r=(4, 0, 0), lower_arm_l=(4, 0, 0))
    reel = pose(calm, at=(0, -0.24, 0.04), chest=(26, 0, 14), head=(26, 0, -20), upper_arm_r=(40, -50, 0), upper_arm_l=(40, 50, 0))
    pray = {"at": (0, 0, -0.10), "chest": (-22, 0, 0), "head": (-30, 0, 0), "upper_arm_r": (52, 4, 0), "lower_arm_r": (72, 0, 34), "upper_arm_l": (52, -4, 0), "lower_arm_l": (72, 0, -34), "trail": (-4, 0, 0), "wisp": (-6, 0, 0)}
    sink = pose(pray, at=(0, 0, -0.7), chest=(-50, 0, 0), head=(-40, 0, 0))
    clips = {
        "idle-loop": (3.2, drift(calm)), "pray-loop": (4.0, drift(pray, 0.4)), "walk-loop": (2.0, drift(seek)), "run-loop": (1.5, drift(seek, 1.4)),
        "slash": [(0, seek), (0.50, wind, "soft"), (0.66, wind), (0.82, rake, "hard"), (1.0, rake), (1.45, seek)],
        "cast": [(0, calm), (0.60, lift, "soft"), (0.95, lift), (1.08, fling, "hard"), (1.35, fling), (1.8, calm)],
        "hit": [(0, calm), (0.08, reel, "soft"), (0.45, calm)], "stagger": [(0, calm), (0.10, reel, "soft"), (1.1, reel), (1.5, calm)],
        "rise": [(0, pray), (0.8, pose(pray, head=(10, 0, 40))), (1.5, lift, "soft"), (2.2, lift), (2.7, calm)], "die": [(0, calm), (0.15, reel, "soft"), (0.8, lift), (2.2, sink)],
    }
    meshes = [shroud.build(rig, 0.4), lit.build(rig, shade=False)]
    add_clips(rig, clips)
    export_rig("priest", rig, meshes)


if __name__ == "__main__":
    makers = {"skeleton": skeleton, "spider": spider, "wraith": wraith}
    wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in wanted or makers:
        makers[name]()
