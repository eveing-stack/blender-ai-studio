# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""All Blender data changes happen on the main thread of a managed instance."""
import math
import bpy
from mathutils import Vector

from .plan import SHAPES


def color(hex_value):
    def linear(v):
        v /= 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(linear(v) for v in bytes.fromhex(hex_value)) + (1,)


def paint(obj, value):
    mat = bpy.data.materials.get("BAS_" + value)
    if not mat:
        mat = bpy.data.materials.new("BAS_" + value)
        mat.diffuse_color = color(value)
        mat.roughness = .36
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def viewports():
    if not bpy.app.background:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    yield area


def frame(at, target):
    direction = Vector(target) - Vector(at)
    for area in viewports():
        space = area.spaces.active
        region = space.region_3d
        region.view_distance = direction.length
        region.view_rotation = direction.to_track_quat("-Z", "Y")
        region.view_perspective = "PERSP"
        region.view_location = target
        center(area)


def center(area):
    space = area.spaces.active
    region = space.region_3d
    widths = {r.type: r.width for r in area.regions}
    if space.show_region_ui and widths.get("UI", 0) < 12:
        bpy.app.timers.register(lambda: center(area) if area in list(viewports()) else None,
                                first_interval=.35)
        return
    offset = (widths.get("UI", 0) - widths.get("TOOLS", 0)) / max(area.width, area.height)
    dx = max(offset, 0) * 36 * region.view_distance / space.lens
    region.view_location += region.view_rotation @ Vector((dx, 0, 0))


def setup(steps):
    if not bpy.context.window:
        return .15
    for area in viewports():
        space = area.spaces.active
        space.shading.type = "SOLID"
        space.shading.color_type = "MATERIAL"
        space.shading.show_cavity = True
        space.overlay.show_overlays = False
        space.show_region_ui = True
    for step in reversed(steps):
        for op in reversed(step["ops"]):
            if op["op"] == "view":
                frame(op["at"], op["target"])
                return


def apply(op):
    kind = op["op"]
    if kind == "view":
        frame(op["at"], op["target"])
        return
    name = op["name"]
    if kind in SHAPES:
        mesh = bpy.ops.mesh
        if kind == "box":
            mesh.primitive_cube_add(size=1)
        elif kind == "cylinder":
            mesh.primitive_cylinder_add(vertices=64, radius=.5, depth=1)
        elif kind == "sphere":
            mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=.5)
        else:
            mesh.primitive_torus_add(major_segments=64, minor_segments=16,
                                     major_radius=.43, minor_radius=.07)
        obj = bpy.context.object
        obj.name = name
        from mathutils import Matrix
        obj.data.transform(Matrix.Diagonal(Vector((*op["size"], 1))))
        for poly in obj.data.polygons:
            poly.use_smooth = kind in ("sphere", "torus") or (kind == "cylinder" and len(poly.vertices) == 4)
        if op.get("bevel"):
            mod = obj.modifiers.new("Edge", "BEVEL")
            mod.width = op["bevel"]
            mod.segments = 6
            mod.harden_normals = True
        paint(obj, op["color"])
    elif kind in ("move", "paint"):
        obj = bpy.context.scene.objects[name]
        if kind == "paint":
            paint(obj, op["color"])
            return
    else:
        if kind == "light":
            data = bpy.data.lights.new(name, "AREA")
            data.energy = op["power"]
            data.size = op["width"]
        else:
            data = bpy.data.cameras.new(name)
            data.lens = op["lens"]
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        if kind == "camera":
            bpy.context.scene.camera = obj
        obj.rotation_euler = (Vector(op["target"]) - Vector(op["at"])).to_track_quat("-Z", "Y").to_euler()
    obj.location = op["at"]
    if "rot" in op:
        obj.rotation_euler = [math.radians(angle) for angle in op["rot"]]
    if obj.name != name:
        raise ValueError("对象名称冲突")


def signature():
    # Catch direct RNA edits even when Blender has not set the UI dirty flag.
    return (bpy.context.scene.as_pointer(), bpy.context.scene.frame_current,
            tuple((o.name, o.as_pointer(), tuple(o.location), tuple(o.rotation_euler), tuple(o.scale),
                   o.hide_render, o.hide_viewport, o.data.name if o.data else None,
                   tuple((slot.name, tuple(slot.material.diffuse_color) if slot.material else ())
                         for slot in o.material_slots),
                   tuple((m.name, getattr(m, "width", None)) for m in o.modifiers),
                   (len(o.data.vertices), len(o.data.polygons)) if o.type == "MESH" else None)
                  for o in bpy.context.scene.objects))
