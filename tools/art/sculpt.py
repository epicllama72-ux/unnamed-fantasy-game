"""Rounded shapes for the Blender scripts: flesh melted from simple solids, pebbles and tubes."""
import math

import bmesh
import bpy
import numpy as np
from kit import TAU
from mathutils import Matrix, Vector

GOLDEN = math.pi * (3 - math.sqrt(5))


def fused(parts, voxel=0.17, smooth=4, faces=2600, press=None):
    """Melt solids into a single skin. Each part is a rounded cone (p0, r0, p1, r1) or a list
    of points to wrap tightly. `press` may move every point of the skin before it is thinned
    out: it gets arrays of points and normals and returns the new points."""
    verts, polys = [], []
    for part in parts:
        bm = bmesh.new()
        if isinstance(part, list):
            for p in part:
                bm.verts.new(Vector(p))
        else:
            p0, r0, p1, r1 = part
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
    if press is not None:
        skin = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        points, normals = np.empty(len(skin.vertices) * 3), np.empty(len(skin.vertices) * 3)
        skin.vertices.foreach_get("co", points)
        skin.vertices.foreach_get("normal", normals)
        skin.vertices.foreach_set("co", press(points.reshape(-1, 3), normals.reshape(-1, 3)).ravel())
        skin.update()
        thing.modifiers.clear()
        thing.data = skin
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
