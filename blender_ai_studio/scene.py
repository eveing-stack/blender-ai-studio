# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""All Blender data changes happen on the main thread of a managed instance."""
from array import array
import math
import bpy
from mathutils import Vector

from .plan import GEOMETRY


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
        if mat.node_tree:
            shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            shader.inputs["Base Color"].default_value = mat.diffuse_color
            shader.inputs["Roughness"].default_value = mat.roughness
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def viewports():
    if not bpy.app.background:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    yield area


_outline = None
_points = ()


def _draw_cap():
    import gpu
    from gpu_extras.batch import batch_for_shader
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    batch = batch_for_shader(shader, "LINE_STRIP", {"pos": _points})
    shader.bind()
    shader.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
    shader.uniform_float("lineWidth", 2.25)
    shader.uniform_float("color", (1, .42, .04, 1))
    batch.draw(shader)


def outline(obj=None, points=None, closed=True):
    # Pure viewport feedback. Never add guide geometry to the editable model.
    global _outline, _points
    if points:
        matrix = obj.parent.matrix_world @ obj.matrix_basis if obj.parent else obj.matrix_basis
        _points = [matrix @ p for p in points + (points[:1] if closed else [])]
        if not _outline:
            _outline = bpy.types.SpaceView3D.draw_handler_add(_draw_cap, (), "WINDOW", "POST_VIEW")
    elif _outline:
        bpy.types.SpaceView3D.draw_handler_remove(_outline, "WINDOW")
        _outline, _points = None, ()


following = True
_expected = None
_goal = None


def view_state(region):
    return tuple(round(x, 5) for x in (*region.view_location, *region.view_rotation, region.view_distance))


def watch_view():
    global following
    area = next(viewports(), None)
    if following and area and _expected and view_state(area.spaces.active.region_3d) != _expected:
        following = False


def follow():
    global following, _expected
    following = True
    _expected = None
    if _goal:
        place(*_goal)


def place(target, rotation, distance):
    global _goal, _expected
    _goal = (target.copy(), rotation.copy(), distance)
    area = next(viewports(), None)
    if not following or not area:
        return
    space = area.spaces.active
    region = space.region_3d
    widths = {r.type: r.width for r in area.regions}
    offset = max(0, widths.get("UI", 0) - widths.get("TOOLS", 0)) / max(area.width, area.height)
    dx = offset * 36 * distance / space.lens
    region.view_distance = distance
    region.view_rotation = rotation
    region.view_perspective = "PERSP"
    region.view_location = target + rotation @ Vector((dx, 0, 0))
    _expected = view_state(region)
    area.tag_redraw()


def shot(op):
    if op["op"] == "focus":
        bpy.context.view_layer.update()
        obj = bpy.context.scene.objects[op["name"]]
        target = obj.matrix_world @ (sum(map(Vector, obj.bound_box), Vector()) / 8)
        direction = -Vector(op.get("direction", [1, -3, 1]))
        distance = op.get("distance", max(.8, max(obj.dimensions) * 2.25))
    else:
        target = Vector(op["target"])
        direction = target - Vector(op["at"])
        distance = direction.length
    return target, direction.to_track_quat("-Z", "Y"), distance


def travel(op):
    if bpy.app.background:
        # Preserve the same in-progress camera action when handing off while paused.
        return lambda t: None
    end, rotation, distance = shot(op)
    if not _goal or ("duration" not in op and op["op"] == "view"):
        place(end, rotation, distance)
        return None
    start, old, before = _goal

    def sample(t):
        place(start.lerp(end, t), old.slerp(rotation, t), before + (distance - before) * t)
    return sample


def setup(steps):
    global _expected
    if not bpy.context.window:
        return .15
    for area in viewports():
        space = area.spaces.active
        space.shading.type = bpy.context.scene.get("bas_preview", "solid").upper()
        space.shading.color_type = "TEXTURE" if bpy.context.scene.get("bas_texture") else "MATERIAL"
        space.shading.show_cavity = True
        space.overlay.show_overlays = False
        space.show_region_ui = True
        _expected = view_state(space.region_3d)
    for step in reversed(steps):
        for op in reversed(step["ops"]):
            if op["op"] in ("view", "focus") or (op["op"] == "camera" and "duration" in op):
                place(*shot(op))
                return


def create(op):
    kind = op["op"]
    name = op["name"]
    if kind in GEOMETRY or kind == "group":
        container = bpy.context.scene.collection
        if "collection" in op:
            child = container.children.get(op["collection"])
            if not child:
                child = bpy.data.collections.new(op["collection"])
                container.children.link(child)
            container = child
        data = None
        if kind == "tube":
            data = bpy.data.curves.new(name, "CURVE")
        elif kind != "group":
            data = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name, data)
        container.objects.link(obj)
        if "parent" in op:
            obj.parent = bpy.context.scene.objects[op["parent"]]
        if data:
            bpy.context.view_layer.objects.active = obj
            paint(obj, op["color"])
        else:
            obj.empty_display_size = .02
    else:
        if kind == "light":
            data = bpy.data.lights.new(name, "AREA")
            data.energy = op["power"]
            data.size = op["width"]
            data.shape = op.get("shape", "SQUARE")
            if "height" in op:
                data.size_y = op["height"]
        else:
            data = bpy.data.cameras.new(name)
            data.lens = op["lens"]
            if "ortho" in op:
                data.type, data.ortho_scale = "ORTHO", op["ortho"]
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
    return obj


def mesh_signature(mesh):
    coords = array("f", [0]) * (3 * len(mesh.vertices))
    mesh.vertices.foreach_get("co", coords)
    return len(mesh.edges), len(mesh.polygons), hash(coords.tobytes())


def data_signature(obj):
    if obj.type == "MESH":
        return mesh_signature(obj.data)
    if obj.type == "CURVE":
        return (obj.data.bevel_depth, obj.data.bevel_resolution,
                tuple((s.use_cyclic_u, tuple(tuple(p.co) for p in s.points),
                       tuple((tuple(p.co), tuple(p.handle_left), tuple(p.handle_right))
                             for p in s.bezier_points)) for s in obj.data.splines))
    if obj.type == "LIGHT":
        return obj.data.energy, getattr(obj.data, "size", None), tuple(obj.data.color)
    if obj.type == "CAMERA":
        return obj.data.lens, obj.data.shift_x, obj.data.shift_y


def material_signature(mat):
    tree = mat.node_tree
    nodes = ()
    if tree:
        nodes = (tuple((n.name, n.type, tuple(n.location), n.mute,
                        tuple((s.name, s.default_value if isinstance(s.default_value, (float, int))
                               else tuple(s.default_value))
                              for s in (*n.inputs, *n.outputs) if s.type in ("VALUE", "RGBA")))
                       for n in tree.nodes),
                 tuple((l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                       for l in tree.links))
    return mat.name, tuple(mat.diffuse_color), mat.roughness, mat.metallic, nodes


def object_signature(o):
    return (o.as_pointer(), tuple(o.location), tuple(o.rotation_euler), tuple(o.scale),
            o.parent.name if o.parent else None, o.hide_render, o.hide_viewport, o.data.name if o.data else None,
            tuple(slot.name for slot in o.material_slots),
            tuple((m.name, getattr(m, "width", None), getattr(m, "segments", None),
                   getattr(m, "thickness", None)) for m in o.modifiers), data_signature(o))


def signature(names=None):
    # A full scan at checkpoints, plus the active objects on every sample.
    sc = bpy.context.scene
    objects = sc.objects if names is None else (sc.objects.get(n) for n in names)
    return (sc.as_pointer(), sc.frame_current, len(sc.objects),
            tuple(material_signature(m) for m in bpy.data.materials if m.users),
            {o.name: object_signature(o) for o in objects if o is not None})
