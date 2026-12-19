# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bounded shader graph edits and physical studio lighting for project plans."""
import base64

import bpy
from mathutils import Vector

from . import bridge, scene

PRESETS = {
    "metal": dict(roughness=.23, metallic=1, specular=.6, transmission=0, ior=1.5),
    "glass": dict(roughness=.08, metallic=0, specular=.5, transmission=1, ior=1.46),
    "plastic": dict(roughness=.38, metallic=0, specular=.48, transmission=0, ior=1.48),
}
SOCKETS = {"metallic": "Metallic", "specular": "Specular IOR Level",
           "transmission": "Transmission Weight", "ior": "IOR",
           "coat": "Coat Weight", "coat_roughness": "Coat Roughness", "emission": "Emission Strength"}
PHASES = ("shader", "rgb", "link_rgb", "value", "link_value")
_node_pane = None


def quality(refine):
    """Keep the viewport responsive in motion and resolve fine detail at rest."""
    sc = bpy.context.scene
    if sc.get("bas_preview") != "rendered":
        return
    sc.render.threads = 1 if bpy.app.background else bridge.preview_threads()
    sc.render.preview_pixel_size = "1" if refine else "2"
    sc.cycles.preview_samples = 32 if refine else 12
    sc.cycles.preview_denoising_quality = "BALANCED" if refine else "FAST"


def preview(op):
    sc = bpy.context.scene
    sc["bas_preview"] = op["mode"]
    if op["mode"] == "rendered":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.render.threads_mode = "FIXED"
        sc.cycles.preview_denoiser = "OPENIMAGEDENOISE"
        sc.cycles.preview_denoising_use_gpu = False
        sc.cycles.preview_denoising_input_passes = "RGB_ALBEDO_NORMAL"
        sc.cycles.preview_denoising_start_sample = 1
        sc.cycles.use_preview_denoising = True
        quality(False)
        sc.cycles.max_bounces = 5
        tree = sc.world.node_tree
        bg = next(n for n in tree.nodes if n.type == "BACKGROUND")
        if not bg.inputs["Color"].is_linked:
            coords = tree.nodes.new("ShaderNodeTexCoord")
            coords.location = (-940, 280)
            dot = tree.nodes.new("ShaderNodeVectorMath")
            dot.location, dot.operation = (-720, 280), "DOT_PRODUCT"
            dot.inputs[1].default_value = (-.55, -.45, .7)
            ramp = tree.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-475, 280)
            ramp.color_ramp.elements[0].color = (.26, .31, .38, 1)
            ramp.color_ramp.elements[1].color = (3.4, 3.17, 2.9, 1)
            ramp.color_ramp.elements.new(.72).color = (.62, .7, .78, 1)
            tree.links.new(coords.outputs["Generated"], dot.inputs[0])
            tree.links.new(dot.outputs["Value"], ramp.inputs[0])
            tree.links.new(ramp.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = op.get("strength", .45)
    for area in scene.viewports():
        area.spaces.active.shading.type = op["mode"].upper()


def show_nodes(obj):
    global _node_pane
    if bpy.app.background:
        return
    for previous in bpy.context.selected_objects:
        previous.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    screen = bpy.context.screen
    area = next((a for a in screen.areas if a.type == "NODE_EDITOR"), None)
    if not area:
        view = next(scene.viewports(), None)
        if not view or view.height < 360:
            return
        with bpy.context.temp_override(area=view):
            result = bpy.ops.screen.area_split(direction="HORIZONTAL", factor=.33)
        if "FINISHED" not in result:
            return
        area = min(scene.viewports(), key=lambda a: a.y)
        area.type = "NODE_EDITOR"
        _node_pane = area.as_pointer()
        area.ui_type = "ShaderNodeTree"
        area.spaces.active.show_region_ui = False
        area.spaces.active.show_region_toolbar = False
        from . import ui
        ui.tab_opened = False

    def fit():
        if not bpy.context.screen or area not in list(bpy.context.screen.areas) or area.type != "NODE_EDITOR":
            return
        region = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(area=area, region=region):
            if bpy.ops.node.view_all.poll():
                bpy.ops.node.view_all()
    bpy.app.timers.register(fit, first_interval=.1)


def close_nodes():
    global _node_pane
    if _node_pane and bpy.context.screen:
        for area in bpy.context.screen.areas:
            if area.as_pointer() == _node_pane and area.type == "NODE_EDITOR":
                view = next(scene.viewports(), None)
                if view:
                    with bpy.context.temp_override(area=view):
                        bpy.ops.screen.area_join(source_xy=(view.x + 50, view.y + 50),
                                                 target_xy=(area.x + 50, area.y + 50))
                break
        _node_pane = None


def node_edit(obj, kind):
    if kind == "shader":
        old = obj.active_material
        mat = bpy.data.materials.new("PBR " + obj.name)
        if mat.node_tree is None:
            mat.use_nodes = True
        mat.diffuse_color = old.diffuse_color
        mat.roughness = old.roughness
        obj.active_material = mat
        tree = mat.node_tree
        tree.nodes.clear()
        shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
        shader.name, shader.location = "Surface", (0, 180)
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Roughness"].default_value = mat.roughness
        for socket in shader.inputs:
            socket.hide = socket.name not in ("Base Color", "Roughness", *SOCKETS.values())
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        output.location = (345, 180)
        tree.links.new(shader.outputs[0], output.inputs["Surface"])
    else:
        tree = obj.active_material.node_tree
        shader = tree.nodes["Surface"]
        if kind == "rgb":
            node = tree.nodes.new("ShaderNodeRGB")
            node.name, node.label, node.location = "Pigment", "底色", (-285, 180)
            node.outputs[0].default_value = obj.active_material.diffuse_color
        elif kind == "value":
            node = tree.nodes.new("ShaderNodeValue")
            node.name, node.label, node.location = "Finish", "粗糙度", (-285, -70)
            node.outputs[0].default_value = obj.active_material.roughness
        elif kind == "link_rgb":
            tree.links.new(tree.nodes["Pigment"].outputs[0], shader.inputs["Base Color"])
        elif kind == "link_value":
            tree.links.new(tree.nodes["Finish"].outputs[0], shader.inputs["Roughness"])
    show_nodes(obj)


def texture(obj, data):
    # Raw sRGB pixels only. A task never names a file to load.
    import numpy as np
    width, height = data["width"], data["height"]
    pixels = np.frombuffer(base64.b64decode(data["rgb"]), dtype=np.uint8).reshape(-1, 3)
    rgb = np.arange(256, dtype=np.float32) / 255
    linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb+.055)/1.055)**2.4)
    rgba = np.ones((len(pixels), 4), dtype=np.float32)
    rgba[:, :3] = linear[pixels]
    image = bpy.data.images.new(obj.name, width, height, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    tree = obj.active_material.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    node.location = (-365, 560)
    tree.nodes.active = node
    shader = tree.nodes["Surface"]
    for key in ("Base Color", "Emission Color"):
        tree.links.new(node.outputs["Color"], shader.inputs[key])
    bpy.context.scene["bas_texture"] = True
    for area in scene.viewports():
        area.spaces.active.shading.color_type = "TEXTURE"
    show_nodes(obj)


def grain(obj, kind, data):
    tree = obj.active_material.node_tree
    shader = tree.nodes["Surface"]
    if kind == "noise":
        coords = tree.nodes.new("ShaderNodeTexCoord")
        coords.location = (-1110, -190)
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.name, noise.location = "Grain", (-870, -190)
        noise.inputs["Scale"].default_value = data["scale"]
        noise.inputs["Detail"].default_value = 3.2
        noise.inputs["Roughness"].default_value = .63
        ramp = tree.nodes.new("ShaderNodeMapRange")
        ramp.location = (-565, -175)
        for i, value in enumerate((.21, .78, data["low"], data["high"]), 1):
            ramp.inputs[i].default_value = value
        tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], shader.inputs["Roughness"])
        show_nodes(obj)
        return lambda t: None
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (-285, -310)
    bump.inputs["Distance"].default_value = data["depth"]
    tree.links.new(tree.nodes["Grain"].outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    show_nodes(obj)

    def sample(t):
        bump.inputs["Strength"].default_value = t * data["strength"]
    return sample


def surface(obj, op):
    kind = op["op"]
    if kind in PHASES:
        node_edit(obj, kind)
        if kind == "shader":
            for name in op["targets"]:
                bpy.context.scene.objects[name].active_material = obj.active_material
        return lambda t: None
    if kind in ("noise", "bump"):
        return grain(obj, kind, op["grain"])
    if kind == "texture":
        texture(obj, op["texture"])
        return lambda t: None
    if kind == "assign":
        obj.active_material = bpy.data.objects[op["source"]].active_material
        show_nodes(obj)
        return None
    show_nodes(obj)
    mat = obj.active_material
    nodes = mat.node_tree.nodes
    inputs = nodes["Surface"].inputs
    pigment, rough = nodes["Pigment"].outputs[0], nodes["Finish"].outputs[0]
    start = Vector(pigment.default_value)
    end = Vector(scene.color(op["color"])) if "color" in op else start
    glow = inputs["Emission Color"]
    glow_start = Vector(glow.default_value)
    glow_end = Vector(scene.color(op["glow"])) if "glow" in op else glow_start
    values = {key: inputs[socket] for key, socket in SOCKETS.items()}
    values["roughness"] = rough
    targets = {**PRESETS.get(op.get("finish"), {}), **op}
    changes = [(socket, socket.default_value, targets[key]) for key, socket in values.items()
               if key in targets]

    def sample(t):
        pigment.default_value = start.lerp(end, t)
        glow.default_value = glow_start.lerp(glow_end, t)
        mat.diffuse_color = pigment.default_value
        for socket, before, after in changes:
            socket.default_value = before + (after - before) * t
        mat.roughness = rough.default_value
        mat.metallic = inputs["Metallic"].default_value
    return sample


def lighting(op):
    close_nodes()
    obj = (scene.create(op) if op["op"] == "light"
           else bpy.context.scene.objects[op["name"]])
    data = obj.data
    end = Vector(op["at"])
    target = Vector(op["target"])
    if op["op"] == "light":
        data.energy = 0
        obj.location = target + (end - target) * 1.35 + Vector((0, 0, .6))
        obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()
    start, rotation = obj.location.copy(), obj.rotation_euler.to_quaternion()
    direction = (target - end).to_track_quat("-Z", "Y")
    power, width = data.energy, data.size
    color = Vector(data.color)
    tint = Vector(scene.color(op["color"])[:3]) if "color" in op else color

    def sample(t):
        obj.location = start.lerp(end, t)
        obj.rotation_euler = rotation.slerp(direction, t).to_euler()
        data.energy = power + (op["power"] - power) * t
        data.size = width + (op["width"] - width) * t
        data.color = color.lerp(tint, t)
    return sample
