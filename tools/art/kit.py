"""Modelling kit used by the Blender scripts: solid shapes with metre-scaled UVs, baked
soft shading in the vertex colours, and one-call export to Godot.

Blender axes: +x east, +y north, +z up. A building's front faces -y (south, the start).
Vertex colours: red = how open to the sky, green = sway, blue = random tone per part,
alpha = leaf card width / 4 m.
"""
import contextlib
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MODELS = os.path.join(ROOT, "assets", "models")
BLENDS = os.path.join(HERE, "blend")
TAU = math.tau

# Only for viewing in Blender; the game swaps in assets/materials/<name>.tres on import.
PREVIEW = {
    "castle_stone": "#494564", "castle_roof": "#2a284f", "window_lit": "#ffd060", "window_dark": "#110f24",
    "fieldstone": "#7c7371", "pale_stone": "#bda572", "plaster": "#a19988", "timber": "#3e251f",
    "roof_tile": "#83482f", "planks": "#6b392a", "door": "#502f26", "iron": "#28333a", "bronze": "#826138",
    "thatch": "#978555", "bark": "#3e251f", "fir": "#28331f", "fir_far": "#28331f", "leaves": "#5b6331", "leaves_far": "#4a572b",
    "skin": "#a86c3e", "leather": "#684f2f", "sleeve": "#27323d", "steel": "#8a8275", "torch_wood": "#502f26",
    "ember": "#ff9c34", "grip": "#3e251f",
    "gate_stone": "#726773", "carved_stone": "#8a8275", "statue_stone": "#81758a", "tomb_floor": "#5d5470", "tomb_dark": "#13070b",
    "cliff_rock": "#494564", "gilded": "#d79654", "bronze_door": "#567066", "gold": "#ffd060", "canvas": "#a19988", "crate": "#6b392a",
    "charcoal": "#151917", "wool_red": "#6b392a",
}


def hex_colour(code):
    c = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]


def material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        colour = hex_colour(PREVIEW.get(name, "#81758a"))
        mat.diffuse_color = colour
        if mat.node_tree:
            shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if shader:
                shader.inputs["Base Color"].default_value = colour
                shader.inputs["Roughness"].default_value = 0.9
    return mat


class Kit:
    def __init__(self, name, seed=1):
        self.name = name
        self.rng = random.Random(seed)
        self.verts, self.faces, self.uvs, self.mats, self.tones, self.sways = [], [], [], [], [], []
        self.shades = []  # optional hand-set shading per corner, None to bake it
        self.sizes = []  # leaf cards: width in metres, so the shader can turn them to the camera
        self.normals = []  # optional per-corner normal, None to compute
        self.frame = Matrix()

    # --- placement ---------------------------------------------------------------------------
    @contextlib.contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, turn=0.0, matrix=None):
        """Work in a shifted, turned (degrees about up) local frame."""
        keep = self.frame
        self.frame = keep @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        if matrix is not None:
            self.frame = self.frame @ matrix
        try:
            yield self
        finally:
            self.frame = keep

    # --- faces -------------------------------------------------------------------------------
    def face(self, pts, mat, uvs=None, tone=None, sway=None, normals=None, shades=None, size=None):
        """Points run anticlockwise seen from outside."""
        local = [Vector(p) for p in pts]
        if uvs is None:
            n = Vector((0, 0, 0))
            for i in range(len(local)):
                n += local[i].cross(local[(i + 1) % len(local)])
            n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
            if abs(n.z) > 0.95:
                t, b = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                t = Vector((0, 0, 1)).cross(n).normalized()
                b = n.cross(t)
            uvs = [(p.dot(t), p.dot(b)) for p in local]
        base = len(self.verts)
        self.verts.extend(self.frame @ p for p in local)
        self.faces.append(tuple(range(base, base + len(local))))
        self.uvs.append(uvs)
        self.mats.append(mat)
        self.tones.append(self.rng.random() if tone is None else tone)
        self.sways.append(sway or [0.0] * len(local))
        self.shades.append(shades)
        self.sizes.append(1.0 if size is None else size / 4.0)
        turn = self.frame.to_3x3()
        self.normals.append([(turn @ Vector(q)).normalized() for q in normals] if normals else None)

    def panel(self, a, b, c, d, mat, cell=3.5, tone=None):
        """A quad split into cells, so shading can vary across a big wall."""
        a, b, c, d = map(Vector, (a, b, c, d))
        nu = max(1, round(max((b - a).length, (c - d).length) / cell))
        nv = max(1, round(max((d - a).length, (c - b).length) / cell))
        tone = self.rng.random() if tone is None else tone

        def p(i, j):
            u, v = i / nu, j / nv
            return (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v

        for j in range(nv):
            for i in range(nu):
                self.face([p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], mat, tone=tone)

    def box(self, x, y, z, sx, sy, sz, mat, skip="", cell=3.5, tone=None, top=None):
        """Box centred on x, y and standing on z. `skip` drops faces named by n s e w t b."""
        x0, x1, y0, y1, z0, z1 = x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z, z + sz
        tone = self.rng.random() if tone is None else tone
        sides = {
            "s": ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
            "n": ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
            "e": ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
            "w": ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
            "t": ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
            "b": ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)),
        }
        for key, quad in sides.items():
            if key not in skip:
                self.panel(*quad, top if key == "t" and top else mat, cell, tone)

    def beam(self, p0, p1, wide, deep, mat, up=(0, 0, 1), tone=None):
        """Square timber from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        along = (p1 - p0).normalized()
        side = along.cross(Vector(up))
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        rise = side.cross(along).normalized()
        s, r = side * wide / 2, rise * deep / 2
        a = [p0 - s - r, p0 + s - r, p0 + s + r, p0 - s + r]
        b = [q + (p1 - p0) for q in a]
        length = (p1 - p0).length
        tone = self.rng.random() if tone is None else tone
        for i in range(4):
            j = (i + 1) % 4
            u0 = tone * 3 + i * 0.31
            self.face([a[j], a[i], b[i], b[j]], mat, [(u0 + wide, 0), (u0, 0), (u0, length), (u0 + wide, length)], tone)
        self.face([a[0], a[1], a[2], a[3]], mat, tone=tone)
        self.face([b[3], b[2], b[1], b[0]], mat, tone=tone)

    def lathe(self, x, y, profile, sides, mat, phase=0.0, tone=None, arc=(0.0, TAU), closed=True):
        """Spin a (radius, height) profile, listed bottom to top, around a vertical axis."""
        tone = self.rng.random() if tone is None else tone
        steps = sides
        widest = max(r for r, _ in profile)
        run = 0.0
        for k in range(len(profile) - 1):
            (r0, z0), (r1, z1) = profile[k], profile[k + 1]
            leg = math.hypot(r1 - r0, z1 - z0)
            m = mat[k] if isinstance(mat, (list, tuple)) else mat
            for i in range(steps):
                a0 = phase + arc[0] + (arc[1] - arc[0]) * i / steps
                a1 = phase + arc[0] + (arc[1] - arc[0]) * (i + 1) / steps
                c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
                u0, u1 = (a0 - phase) * widest, (a1 - phase) * widest
                pts = [(x + r0 * c0, y + r0 * s0, z0), (x + r0 * c1, y + r0 * s1, z0),
                       (x + r1 * c1, y + r1 * s1, z1), (x + r1 * c0, y + r1 * s0, z1)]
                uv = [(u0, run), (u1, run), (u1, run + leg), (u0, run + leg)]
                if r0 < 1e-4:
                    pts, uv = pts[1:], uv[1:]
                elif r1 < 1e-4:
                    pts, uv = pts[:3], uv[:3]
                self.face(pts, m, uv, tone)
            run += leg

    # --- finishing ---------------------------------------------------------------------------
    def build(self, reach=6.0, rays=20, ground=True, smooth=None, shade=True, floor=0.25, parts=None):
        """Turn the collected faces into a Blender object with baked shading."""
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        names = sorted(set(self.mats))
        for n in names:
            mesh.materials.append(material(n))
        slot = {n: i for i, n in enumerate(names)}
        mesh.polygons.foreach_set("material_index", [slot[m] for m in self.mats])
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [c for face in self.uvs for uv in face for c in uv])

        light = self._openness(reach, rays, ground) if shade else [1.0] * sum(map(len, self.faces))
        colours, k = [], 0
        for f, face in enumerate(self.faces):
            for i in range(len(face)):
                open_sky = floor + (1 - floor) * light[k] if self.shades[f] is None else self.shades[f][i]
                colours.extend((open_sky, self.sways[f][i], self.tones[f], self.sizes[f]))
                k += 1
        attribute = mesh.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER")
        attribute.data.foreach_set("color", colours)
        mesh.color_attributes.active_color = attribute
        mesh.color_attributes.render_color_index = 0

        custom = [n for normals, face in zip(self.normals, self.faces) for n in (normals or [None] * len(face))]
        if any(n is not None for n in custom):
            mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))
            mesh.normals_split_custom_set([tuple(n) if n else (0, 0, 0) for n in custom])
        elif smooth is not None:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            bm.to_mesh(mesh)
            bm.free()
            mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
            mesh.set_sharp_from_angle(angle=math.radians(smooth))
        mesh.update()
        thing = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(thing)
        return thing

    def _openness(self, reach, rays, ground):
        """For every face corner, the share of nearby sky it can see (0..1)."""
        verts = [tuple(v) for v in self.verts]
        faces = list(self.faces)
        if ground:
            b = len(verts)
            verts += [(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)]
            faces.append((b, b + 1, b + 2, b + 3))
        tree = BVHTree.FromPolygons(verts, faces)
        golden = math.pi * (3 - math.sqrt(5))
        dome = []
        for i in range(rays):
            z = 0.12 + 0.88 * (i + 0.5) / rays
            r = math.sqrt(1 - z * z)
            dome.append((r * math.cos(golden * i), r * math.sin(golden * i), z))
        cache, out = {}, []
        for face in self.faces:
            pts = [self.verts[i] for i in face]
            n = Vector((0, 0, 0))
            for i in range(len(pts)):
                n += pts[i].cross(pts[(i + 1) % len(pts)])
            n = n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))
            t = n.orthogonal().normalized()
            b = n.cross(t)
            centre = sum(pts, Vector()) / len(pts)
            for p in pts:
                key = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in cache:
                    start = p + (centre - p) * 0.04 + n * 0.03
                    seen = 0.0
                    for dx, dy, dz in dome:
                        hit = tree.ray_cast(start, t * dx + b * dy + n * dz, reach)
                        seen += 1.0 if hit[0] is None else hit[3] / reach
                    cache[key] = seen / rays
                out.append(cache[key])
        return out


def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export(name, objects, solid=(), unseen=()):
    """Save an editable .blend and the .glb the game loads. Objects in `solid` get collision;
    those in `unseen` are nothing but collision."""
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(BLENDS, exist_ok=True)
    # Only the scene: a normal save also stores the window layout, with your home folder in it.
    bpy.data.libraries.write(os.path.join(BLENDS, name + ".blend"), {bpy.context.scene}, compress=True)
    for thing in objects:
        if thing in solid:
            thing.name = thing.name + "-col"
        elif thing in unseen:
            thing.name = thing.name + "-colonly"
    bpy.ops.object.select_all(action="DESELECT")
    for thing in objects:
        thing.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, name + ".glb"), export_format="GLB", use_selection=True, export_apply=True,
        export_yup=True, export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_tangents=False, export_image_format="NONE")
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects if o.type == "MESH")
    print(f"built {name}: {tris} triangles")
