# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run inside a disposable Blender. Inspect actual base and evaluated geometry."""
import bmesh
import bpy
from mathutils import Vector

from blender_ai_studio import modeling as m, plan


def check(mesh):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert all(f.calc_area() > 1e-10 for f in bm.faces)
        assert bm.calc_volume(signed=True) > 0
        return len(bm.verts), len(bm.faces)
    finally:
        bm.free()


def run():
    surfaces()
    for kind, counts in (("sphere", (922, 960)), ("torus", (1024, 1024)), ("cylinder", (128, 66))):
        sample = m.begin(dict(op=kind, name="Test " + kind, size=[2, 2, 1], at=[0, 0, 0], color="EDDCCB"))
        mesh = bpy.data.objects["Test " + kind].data
        sample(.4)
        if kind != "cylinder":
            assert 0 < len(mesh.vertices) < counts[0]
        sample(1)
        assert check(mesh) == counts
    for face in plan.FACES:
        name = "Test " + face
        m.begin(dict(op="box", name=name, size=[1, 1, 1], at=[0, 0, 0],
                     color="EDDCCB", rot=[10, 30, 45]))(1)
        obj = bpy.data.objects[name]
        mesh = obj.data
        axis, sign = m.axis(face)
        sample = m.begin(dict(op="stretch", name=name, size=[2, 2, 2], anchor=face))
        for t in (.1, .5, 1):
            sample(t)
            p = [v.co[axis] * sign for v in mesh.vertices]
            assert abs(max(p) - .5) < 1e-5 and abs(min(p) + .5 + t) < 1e-5
            assert check(mesh) == (8, 6)
        sample = m.begin(dict(op="inset", name=name, face=face, factor=.4))
        for t in (.1, .5, 1):
            sample(t)
            assert check(mesh) == (12, 10)
        sample = m.begin(dict(op="extrude", name=name, face=face, distance=3, taper=.65))
        for t in (.1, .5, 1):
            sample(t)
            assert check(mesh) == (16, 14)
            assert abs(max(v.co[axis] * sign for v in mesh.vertices) - .5 - t * 3) < 1e-5
        sample = m.begin(dict(op="bevel", name=name, width=.08, segments=4))
        for t in (.1, .5, 1):
            sample(t)
            bpy.context.view_layer.update()
            assert abs(obj.modifiers["Edge"].width - .08 * t) < 1e-6
            result = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            assert check(result.data)[0] > 16
        old = Vector(obj.active_material.diffuse_color)
        sample = m.begin(dict(op="paint", name=name, color="000000"))
        sample(.5)
        assert 0 < obj.active_material.diffuse_color[0] < old[0]
        sample(1)
        sample = m.begin(dict(op="move", name=name, at=[1, 2, 3]))
        sample(.5)
        assert tuple(obj.location) == (.5, 1, 1.5)
        sample(1)
    assert not any(mat.name.endswith(".001") for mat in bpy.data.materials if mat.name.startswith("BAS_"))
    print("PASS all 6 local faces, manifold caps, evaluated bevel, material and move", flush=True)


def surfaces():
    m.begin(dict(op="group", name="Unit", at=[1, 0, 0]))
    cases = [
        dict(op="loft", sections=[[0, 0, 0, 1, 1], [.2, 0, 1, 1.5, 1], [0, 0, 2, .7, .4]],
             subdivisions=8, segments=96),
        dict(op="lathe", profile=[[0, 1], [1, 1.25], [2, .8]], segments=128, subdivisions=6),
        dict(op="grid", rows=[[[x, 0, z] for x in range(8)] for z in range(20)]),
        dict(op="mesh", vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]],
             faces=[[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]),
        dict(op="tube", path=[[i, i%2, 0] for i in range(30)], radius=.03, cyclic=True, bezier=True)]
    for case in cases:
        name = case["op"]
        op = dict(case, name=name, at=[0, 0, 0], color="8797AA", parent="Unit")
        sample = m.begin(op)
        obj = bpy.data.objects[name]
        sizes = []
        for t in (.1, .5, 1):
            sample(t)
            data = obj.data
            sizes.append(len(data.splines[0].bezier_points) if name == "tube" else len(data.polygons))
        assert sizes[0] < sizes[1] < sizes[2], (name, sizes)
        if name in ("loft", "lathe", "mesh"):
            check(data)
        if name == "tube":
            assert data.splines[0].use_cyclic_u and sizes[-1] == 30
        if name == "grid":
            sample = m.begin(dict(op="wall", name=name, thickness=.03))
            sample(.4)
            assert abs(obj.modifiers["Wall"].thickness - .012) < 1e-6
            sample(1)
        assert obj.parent.name == "Unit"
    print("PASS progressive loft, lathe, grid, wall, mesh and cyclic Bezier tube", flush=True)
