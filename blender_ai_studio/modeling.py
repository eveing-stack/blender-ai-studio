# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""One operation owns one mesh edit. Samples always use its original coordinates."""
import math

import bmesh
import bpy
from mathutils import Vector

from . import scene, studio, surfaces
from .plan import SHAPES, SURFACES, require


def actions(step):
    for op in step["ops"]:
        if op["op"] == "material":
            for kind in studio.PHASES:
                yield dict(op=kind, name=op["name"], duration=.7, targets=op.get("targets", []))
            if "texture" in op:
                yield dict(op="texture", name=op["name"], duration=1, texture=op["texture"])
        yield op
        if "grain" in op:
            for kind in ("noise", "bump"):
                yield dict(op=kind, name=op["name"], duration=.9, grain=op["grain"])
        if op.get("bevel"):
            yield dict(op="bevel", name=op["name"], width=op["bevel"], duration=.55)


def axis(face):
    return "XYZ".index(face[1]), 1 if face[0] == "+" else -1


def circle(n):
    return [(math.cos(i * math.tau / n), math.sin(i * math.tau / n)) for i in range(n)]


def build(obj, op):
    mesh = obj.data
    x, y, z = op["size"]
    if op["op"] in ("box", "cylinder"):
        ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)] if op["op"] == "box" else circle(64)
        base = [(x * u / 2, y * v / 2, -z / 2) for u, v in ring]
        mesh.from_pydata(base, [], [list(range(len(base)))])
        return extend(obj, dict(face="+Z", distance=z), base=True)

    # Build a sphere by latitude or a torus by revolving an open profile.
    sphere = op["op"] == "sphere"
    rings, count = (24, 40) if sphere else (64, 16)
    profile = circle(count)

    def sample(t):
        n = min(rings - 1, max(1, math.ceil(t * rings)))
        verts, faces = [], []
        for k in range(n + 1):
            if sphere:
                if not k:
                    verts.append((0, 0, -z / 2))
                    continue
                a = math.pi * (k / rings - .5)
                verts.extend((x * u * math.cos(a) / 2, y * v * math.cos(a) / 2,
                              z * math.sin(a) / 2) for u, v in profile)
            else:
                a = math.tau * k / rings
                verts.extend((x * (.43 + .07 * u) * math.cos(a),
                              y * (.43 + .07 * u) * math.sin(a), z * .07 * v) for u, v in profile)
        for i in range(count):
            j = (i + 1) % count
            if sphere:
                faces.append((0, 1 + j, 1 + i))
            for k in range(int(sphere), n):
                start = (k - int(sphere)) * count + int(sphere)
                a, b = start + i, start + j
                face = (a, b, b + count, a + count)
                faces.append(face if sphere else face[::-1])
            if t == 1:
                start = len(verts) - count
                faces.append((start + i, start + j, len(verts)) if sphere else
                             (start + i, i, j, start + j))
        if sphere and t == 1:
            verts.append((0, 0, z / 2))
        mesh.clear_geometry()
        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.update()
    return sample


def resize(obj, op):
    mesh = obj.data
    points = [v.co.copy() for v in mesh.vertices]
    low = Vector(tuple(map(min, zip(*points))))
    high = Vector(tuple(map(max, zip(*points))))
    pivot = (low + high) * .5
    anchor = op.get("anchor")
    if anchor:
        i, sign = axis(anchor)
        pivot[i] = (high if sign > 0 else low)[i]
    require(min(high - low) > 1e-6, "不能拉伸零厚度网格")
    scales = Vector([s / d for s, d in zip(op["size"], high - low)])
    ends = [pivot + (pt - pivot) * scales for pt in points]

    def sample(t):
        for v, a, b in zip(mesh.vertices, points, ends):
            v.co = b if t == 1 else a.lerp(b, t)
        mesh.update()
    return sample


def extend(obj, op, base=False):
    """Replace the end cap with one new ring and cap, shared with the side faces."""
    index, sign = axis(op["face"])
    normal = Vector((0, 0, 0))
    normal[index] = sign
    mesh = obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        end = max(v.co.dot(normal) for v in bm.verts)
        caps = [f for f in bm.faces if f.normal.dot(normal) > .99999
                and all(abs(v.co.dot(normal) - end) < 1e-5 for v in f.verts)]
        if len(caps) > 1:
            # An inset leaves a coplanar border. Only the central face spans the axis.
            center = sum((f.calc_center_median() for f in caps), Vector()) / len(caps)
            caps = [f for f in caps if (f.calc_center_median() - center).length < 1e-5]
        require(len(caps) == 1, "需要唯一平整的端面，请检查挤出方向")
        cap = caps[0]
        ring = list(cap.verts)
        start = [v.co.copy() for v in ring]
        center = cap.calc_center_median()
        distance = op.get("distance", 0)
        ratio = op.get("taper", op.get("factor", 1))
        goal = [center + (p - center) * ratio + normal * distance for p in start]
        require(max(p.length for p in goal) <= 1000 and
                min((p - goal[i-1]).length for i, p in enumerate(goal)) > 1e-6,
                "端面过大或过小，请调整收放比例")
        if base:
            cap.normal_flip()
        else:
            bm.faces.remove(cap)
        tip = [bm.verts.new(v.co) for v in ring]
        for i, v in enumerate(ring):
            side = bm.faces.new((ring[i-1], v, tip[i], tip[i-1]))
            side.smooth = len(ring) > 4 and distance > 0
        bm.faces.new(tip)
        bm.verts.index_update()
        ids = [v.index for v in tip]
        bm.to_mesh(mesh)
    finally:
        bm.free()

    def sample(t):
        points = [a.lerp(b, t) if t < 1 else b for a, b in zip(start, goal)]
        for i, point in zip(ids, points):
            mesh.vertices[i].co = point
        mesh.update()
        if not bpy.app.background:
            scene.outline(obj, points if t < 1 else None)
    return sample


def change(obj, op):
    if op["op"] == "wall":
        mod = obj.modifiers.new("Wall", "SOLIDIFY")
        mod.offset = op.get("offset", -1)
        mod.use_even_offset = op.get("even", True)

        def sample(t):
            mod.thickness = op["thickness"] * t

    elif op["op"] == "bevel":
        mod = obj.modifiers.get("Edge")
        initial = mod.width if mod else 0
        if not mod:
            mod = obj.modifiers.new("Edge", "BEVEL")
        mod.segments = op.get("segments", 6)
        mod.harden_normals = True
        mod.angle_limit = math.radians(op.get("angle", 30))
        mod.use_clamp_overlap = op.get("clamp", True)
        if op.get("weighted") and not obj.modifiers.get("Normals"):
            normals = obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
            normals.keep_sharp = True

        def sample(t):
            mod.width = initial + (op["width"] - initial) * t

    elif op["op"] == "paint":
        temp = obj.active_material.copy()
        obj.active_material = temp
        before, after = Vector(temp.diffuse_color), Vector(scene.color(op["color"]))

        def sample(t):
            if t < 1:
                temp.diffuse_color = before.lerp(after, t)
            else:
                scene.paint(obj, op["color"])
                bpy.data.materials.remove(temp)
    else:
        before, after = obj.location.copy(), Vector(op.get("at", obj.location))
        rotation = Vector(obj.rotation_euler)
        target = Vector(tuple(map(math.radians, op["rot"]))) if "rot" in op else rotation

        def sample(t):
            obj.location = before.lerp(after, t)
            obj.rotation_euler = rotation.lerp(target, t)
    return sample


def begin(op):
    kind = op["op"]
    if kind == "preview":
        studio.preview(op)
        return None
    if kind in ("light", "relight"):
        return studio.lighting(op)
    if kind in ("view", "focus"):
        return scene.travel(op)
    if kind == "camera":
        scene.create(op)
        return scene.travel(dict(op, op="view")) if "duration" in op else None
    if kind == "group":
        scene.create(op)
        return None
    if kind in SURFACES:
        return surfaces.build(scene.create(op), op)
    if kind in SHAPES:
        return build(scene.create(op), op)
    obj = bpy.context.scene.objects[op["name"]]
    if kind in (*studio.PHASES, "noise", "bump", "texture", "material", "assign", "tune"):
        return studio.surface(obj, op)
    if kind == "stretch":
        return resize(obj, op)
    if kind in ("extrude", "inset"):
        return extend(obj, op)
    return change(obj, op)


class Step:
    def __init__(self, step, cursor=None):
        self.ops = list(actions(step))
        self.index, self.fraction = 0, 0
        self.sample = None
        if cursor:
            index, fraction = cursor
            require(0 <= index < len(self.ops) and 0 <= fraction < 1, "动作进度无效")
            for _ in range(index):
                self.advance(0, finish=True)
            if fraction:
                self.fraction = fraction
                self.advance(0)

    def affected(self):
        op = self.ops[self.index]
        return {op.get("name", ""), *op.get("targets", [])}

    def advance(self, elapsed, finish=False):
        op = self.ops[self.index]
        if self.sample is None:
            self.sample = begin(op)
        if self.sample is not None:
            duration = op.get("duration", .65 if op["op"] in SHAPES else 1.25)
            # Keep intermediate geometry visible even when a dense scene draws slowly.
            delta = min(.32, elapsed / duration)
            f = 1 if finish else min(1, max(.001, self.fraction + delta))
            self.fraction = f
            self.sample(f * f * (3 - 2 * f))
            if f < 1:
                return False
        self.index += 1
        self.fraction, self.sample = 0, None
        return self.index == len(self.ops)

    def info(self):
        op = self.ops[self.index]
        t = self.fraction
        extra = {k: op[k] for k in ("distance", "face", "factor", "finish") if k in op}
        obj = bpy.context.scene.objects.get(op.get("name", ""))
        if t and op["op"] in (*SURFACES, "wall"):
            if obj.type == "CURVE":
                spline = obj.data.splines[0]
                extra["points"] = len(spline.bezier_points) + len(spline.points)
            else:
                extra.update(verts=len(obj.data.vertices), faces=len(obj.data.polygons))
            if op["op"] == "wall":
                extra["thickness"] = obj.modifiers["Wall"].thickness
        if t and op["op"] == "bevel":
            extra["width"] = obj.modifiers["Edge"].width
        if t and op["op"] in ("light", "relight"):
            extra["power"] = obj.data.energy
        if t and op["op"] in ("material", "tune"):
            mat = obj.active_material
            extra.update(roughness=mat.roughness, metallic=mat.metallic,
                         transmission=mat.node_tree.nodes["Surface"].inputs["Transmission Weight"].default_value)
        return dict(op=op["op"], name=op.get("name", ""), index=self.index + 1,
                    total=len(self.ops), objects=len(bpy.context.scene.objects), fraction=t, amount=t*t*(3-2*t), **extra)
