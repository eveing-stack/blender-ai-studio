# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Read real Blender data and capture only the managed Blender window."""
import json
import os
from pathlib import Path
import sys
import time
import bpy

sys.path.insert(0, str(Path(__file__).parent))
import desktop
desktop.check()
from blender_ai_studio import bridge, guard, scene

test = Path(os.environ["TEST_DIR"])
video = os.environ["CAPTURE"] == "1"
samples = (test / "samples.jsonl").open("w", encoding="utf-8", buffering=1)
frames = test / "frames"
frames.mkdir()
last = {}
done = None
n = 0


def inspect():
    global done, n
    if not bpy.context.screen:
        return .1
    s = bridge.status()
    if not s["writer"] or not s["writer"]["ready"]:
        return .1
    if bpy.context.window_manager.bas_language != "ZH":
        bpy.context.window_manager.bas_language = "ZH"
    area = next(scene.viewports(), None)
    if not area:
        return .1
    op = s["live"] or {}
    civil = time.monotonic()
    if s["phase"] == "done" and not done:
        done = civil
    key = (s["step"], op.get("index", 0))
    sc = bpy.context.scene
    assert guard.active
    case, rim, glass = (sc.objects.get(k) for k in ("Case", "Brass trim", "Glass"))
    obj = sc.objects.get(op.get("name", ""))
    tree = obj.active_material.node_tree if obj and obj.active_material else None
    glass_tree = glass.active_material.node_tree if glass else None
    transmission = 0
    if glass_tree and "Surface" in glass_tree.nodes:
        transmission = glass_tree.nodes["Surface"].inputs["Transmission Weight"].default_value
    row = dict(seconds=civil, step=s["step"], op=op.get("op", ""), name=op.get("name", ""),
               fraction=op.get("fraction", 0), protected=guard.active, follow=scene.following,
               settled=civil-done if done else 0, height=area.height,
               pixel=sc.render.preview_pixel_size, spp=sc.cycles.preview_samples,
               denoise=sc.cycles.use_preview_denoising, device=sc.cycles.device,
               shading=area.spaces.active.shading.type, links=len(tree.links) if tree else 0,
               nodes=len(tree.nodes) if tree else 0, glass=transmission,
               metal=rim.active_material.metallic if rim else 0,
               size=list(case.dimensions) if case else [], verts=len(case.data.vertices) if case else 0,
               bevel=case.modifiers["Edge"].width if case and case.modifiers.get("Edge") else 0,
               lights={o.name: [o.data.energy, *o.location, *o.rotation_euler]
                       for o in sc.objects if o.type == "LIGHT"},
               target=list(area.spaces.active.region_3d.view_location))
    if op.get("op") in ("material", "light", "relight", "tune"):
        key += (int(op["fraction"] * 10),)
    if done:
        key = ("done", int(civil - done))
    if ((video and (not done or civil - done < 5)) or
            (op and op["fraction"] >= .38 or done) and key not in last):
        file = f"{n:05d}.png"
        bpy.ops.screen.screenshot(filepath=str(frames / file))
        row["file"] = file
        n += 1
        last[key] = True
    print(json.dumps(row, ensure_ascii=False), file=samples)
    if done and civil - done > 18:
        assert sc.render.preview_pixel_size == "1" and sc.cycles.preview_samples == 32
        assert sc.cycles.device == "CPU" and not sc.cycles.preview_denoising_use_gpu
        assert sc.cycles.use_preview_denoising and sc.render.threads == bridge.preview_threads()
        samples.close()
        (test / "done").touch()
        return
    return .06


bpy.app.timers.register(inspect, first_interval=.4, persistent=True)
