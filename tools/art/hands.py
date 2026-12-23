"""What the player holds: a torch in the left hand, a sword in the right.

Modelled in centimetres in the camera's own space (x right, y away, z up, eye at the origin)
and shrunk to metres on export, so each arm drops straight onto the camera in Godot.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import TAU, Kit, export, fresh_scene  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

GOLDEN = math.pi * (3 - math.sqrt(5))


# --- flesh ---------------------------------------------------------------------------------
def fused(parts, voxel=0.17, smooth=4, faces=2600):
    """Melt rounded cones (p0, r0, p1, r1) into a single smooth skin."""
    verts, polys = [], []
    for p0, r0, p1, r1 in parts:
        bm = bmesh.new()
        for p, r in ((p0, r0), (p1, r1)):
            for i in range(70):
                z = 1 - 2 * (i + 0.5) / 70
                q = math.sqrt(1 - z * z)
                bm.verts.new(Vector(p) + Vector((q * math.cos(GOLDEN * i), q * math.sin(GOLDEN * i), z)) * r)
        inside = bmesh.ops.convex_hull(bm, input=bm.verts[:])["geom_interior"]
        bmesh.ops.delete(bm, geom=[g for g in inside if isinstance(g, bmesh.types.BMVert)], context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.verts.index_update()
        base = len(verts)
        verts += [v.co.copy() for v in bm.verts]
        polys += [[base + v.index for v in f.verts] for f in bm.faces]
        bm.free()
    mesh = bpy.data.meshes.new("flesh")
    mesh.from_pydata(verts, [], polys)
    thing = bpy.data.objects.new("flesh", mesh)
    bpy.context.scene.collection.objects.link(thing)
    remesh = thing.modifiers.new("fuse", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", voxel
    soften = thing.modifiers.new("soften", "SMOOTH")
    soften.factor, soften.iterations = 0.5, smooth
    count = len(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    fewer = thing.modifiers.new("fewer", "DECIMATE")
    fewer.ratio = min(1.0, faces / max(count * 2, 1))
    done = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(thing)
    return done


def lay_flesh(k, mesh, mat="skin", tone=0.5):
    for poly in mesh.polygons:
        vs = [mesh.vertices[i] for i in poly.vertices]
        n = poly.normal
        flat = max(range(3), key=lambda a: abs(n[a]))
        u, v = [(1, 2), (0, 2), (0, 1)][flat]
        k.face([p.co for p in vs], mat, [(p.co[u], p.co[v]) for p in vs], tone, normals=[p.normal for p in vs])


def pebble(k, centre, axes, mat, tone, sides=8, rings=5):
    """A small ellipsoid; `axes` are its three half-axes as vectors."""
    a, b, c = map(Vector, axes)

    def at(i, j):
        phi, th = math.pi * j / rings, TAU * i / sides
        d = (math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi))
        n = a.normalized() * d[0] / a.length + b.normalized() * d[1] / b.length + c.normalized() * d[2] / c.length
        return Vector(centre) + a * d[0] + b * d[1] + c * d[2], n.normalized()

    flip = a.cross(b).dot(c) < 0
    for j in range(rings):
        for i in range(sides):
            q = [at(i, j + 1), at(i + 1, j + 1), at(i + 1, j), at(i, j)]
            q = q[:3] if j == 0 else (q[1:] if j == rings - 1 else q)
            q = q[::-1] if flip else q
            k.face([p for p, _ in q], mat, [(p.x, p.z) for p, _ in q], tone, normals=[n for _, n in q])


def tube(k, profile, sides, mat, tone=0.5, wobble=None, squash=1.0, arc=1.0):
    """Smooth skin around local +z through (height, radius) rings."""
    rows, run, runs = [], 0.0, [0.0]
    for j, (z, r) in enumerate(profile):
        rows.append([])
        for i in range(sides):
            a = TAU * i / sides
            q = r * (wobble(a, z) if wobble else 1.0)
            rows[-1].append(Vector((math.cos(a) * q, math.sin(a) * q * squash, z)))
        if j:
            run += math.hypot(z - profile[j - 1][0], r - profile[j - 1][1])
            runs.append(run)
    widest = max(r for _, r in profile)

    def normal(j, i):
        lo, hi = max(j - 1, 0), min(j + 1, len(rows) - 1)
        n = (rows[j][(i + 1) % sides] - rows[j][i - 1]).cross(rows[hi][i % sides] - rows[lo][i % sides])
        return n.normalized() if n.length > 1e-6 else Vector((0, 0, 1 if j else -1))

    for j in range(len(rows) - 1):
        for i in range(sides):
            m = (i + 1) % sides
            pts = [rows[j][i], rows[j][m], rows[j + 1][m], rows[j + 1][i]]
            uv = [(TAU * widest * (i + di) / sides, runs[j + dj]) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            nn = [normal(j, i), normal(j, m), normal(j + 1, m), normal(j + 1, i)]
            keep = [0, 1, 2, 3] if profile[j][1] > 1e-4 and profile[j + 1][1] > 1e-4 else ([1, 2, 3] if profile[j][1] <= 1e-4 else [0, 1, 2])
            k.face([pts[c] for c in keep], mat, [uv[c] for c in keep], tone, normals=[nn[c] for c in keep])


def aim(direction, near=(1, 0, 0)):
    """Rotation whose +z runs along `direction` and whose +x stays close to `near`."""
    z = Vector(direction).normalized()
    x = (Vector(near) - z * z.dot(Vector(near))).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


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


# --- right arm: the sword -----------------------------------------------------------------------
def sword_arm():
    k = Kit("SwordArm", 4)
    grip = Matrix.Translation((27.5, 54.0, -15.4)) @ aim((0.32, 0.50, 0.82))
    inward = grip.inverted().to_3x3()
    parts, nails, wrist, forearm = fist(1.45, 64, inward @ Vector((0.52, -0.60, -0.61)), (5.3, -3.9, -4.3))
    with k.at(matrix=grip):
        lay_fist(k, parts, nails)

        # Blade: two broad bevels meeting at a bright central ridge.
        steps = [(7.2, 2.15), (14, 2.10), (24, 2.02), (34, 1.92), (44, 1.80), (52, 1.64), (57, 1.30), (60.5, 0.72), (62.6, 0.05)]
        for (z0, w0), (z1, w1) in zip(steps[:-1], steps[1:]):
            for near in (-1, 1):
                def across(w, z):
                    d = 0.46 * min(1.0, w / 1.4) * near
                    return [Vector((-w, 0, z)), Vector((-0.16 * w, d, z)), Vector((0.16 * w, d, z)), Vector((w, 0, z))]
                a, b = across(w0, z0), across(w1, z1)
                for i, tone in enumerate((0.50, 1.0, 0.16)):
                    q = [a[i], a[i + 1], b[i + 1], b[i]]
                    uv = [(p.x, p.z) for p in q]
                    k.face(q if near < 0 else q[::-1], "steel", uv if near < 0 else uv[::-1], tone, shades=[0.95] * 4)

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

        # Bracer: tooled leather with rolled rims, wrapping the forearm from the wrist back.
        with k.at(*(wrist + forearm * 1.5), matrix=aim(forearm, (0, 0, 1))):
            profile = [(0.0, 3.75), (0.2, 4.05), (3, 4.15), (8, 4.7), (14, 5.35), (20, 5.9), (30, 6.5), (42, 7.0)]
            tube(k, profile, 28, "leather", 0.5, squash=0.90)
            for z, r, fat, tone in ((0.0, 3.95, 0.42, 0.95), (1.15, 4.05, 0.24, 0.7), (9.6, 4.95, 0.36, 0.9), (10.7, 5.05, 0.22, 0.6), (20.5, 6.0, 0.4, 0.85)):
                ring = [(z + fat * math.sin(a), r + fat * math.cos(a)) for a in (-1.5, -0.8, 0.0, 0.8, 1.5)]
                tube(k, ring, 28, "bronze", tone, squash=0.90)
    return finish(k, (40, 32, -32))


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
sword = sword_arm()
torch, flame = torch_arm()
export("hands", [sword, torch, flame])
