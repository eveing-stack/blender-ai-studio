# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Only invoked as an extra script by the isolated UI test."""
import bpy
import os
from pathlib import Path
import sys
import time

test = Path(os.environ["TEST_DIR"])
sys.path.insert(0, str(Path(__file__).parent))
import desktop
desktop.check()
from blender_ai_studio import bridge, ui

started = time.monotonic()
seen = set()


def inspect():
    if not bpy.context.screen:
        return .15
    s = bridge.status()
    role = ui.role
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            r = next(reg for reg in area.regions if reg.type == "UI")
            view = area.spaces.active.region_3d
            break
    if "report" not in seen:
        if role == "writer":
            bpy.context.window_manager.bas_language = "ZH"
        print("panel", [k for k in dir(r) if "panel" in k], flush=True)
        seen.add("report")
    age = time.monotonic() - started
    if age > 1.5 and "turn" not in seen and role == "writer" and s["step"]:
        view.view_rotation = (0.8, .58, .05, .16)
        seen.add("turn")
        print("Viewport rotated", flush=True)
    key = role + "_" + s["phase"]
    if role == "viewer":
        v = s.get("viewer")
        if not v or v["step"] != s["step"] or v != ui.current.get("viewer"):
            return .2
        if key + "_ready" not in seen:
            seen.add(key + "_ready")
            return .6
        assert bpy.context.scene.get("bas_step") == v["step"]
    if role == "writer" and not (test / "edit").exists():
        for action in ("pause", "resume"):
            if (test / action).exists() and action not in seen:
                assert "FINISHED" in bpy.ops.bas.control(action=action)
                print("Panel action", action, flush=True)
                seen.add(action)
    if (age > 2.4 and key not in seen and s["phase"] == ui.current.get("phase")
            and r.width > 20 and getattr(r, "active_panel_category", "") == "AI Studio"):
        if key + "_settled" not in seen and s["phase"] in ("paused", "done"):
            seen.add(key + "_settled")
            return 8 if key == "viewer_done" else .5
        print("screenshot", key, r.width, getattr(r, "active_panel_category", None), flush=True)
        bpy.ops.screen.screenshot(filepath=str(test / (key + ".png")))
        seen.add(key)
    if (test / "edit").exists() and "edit" not in seen and role == "writer":
        seen.add("edit")
        bpy.data.objects["Body"].location.x += 2
    if ui.detached and "detached" not in seen:
        assert bpy.data.objects["Body"].location.x == 2
        print("detached", bpy.context.scene["bas_step"], flush=True)
        seen.add("detached")
        (test / "edit-kept").touch()
    return .25


bpy.app.timers.register(inspect, first_interval=.2, persistent=True)
