# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Isolated test-only event injection through Blender's own Window API."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import desktop
desktop.check()
test = Path(os.environ["TEST_DIR"])
original = subprocess.Popen


def instrument(args, **kwargs):
    if kwargs.get("env", {}).get("BAS_ROLE") == "writer":
        pos = args.index("--python")
        args = [*args[:pos], "--enable-event-simulate", "-P", str(Path(__file__).resolve()), *args[pos:]]
        if "--background" not in args:
            args[1:1] = ["-p", "10", "10", "1430", "930"]
    return original(args, **kwargs)


subprocess.Popen = instrument
stage = {}


def attempt(action, s):
    from blender_ai_studio import bridge, guard, language, scene, ui
    wm = bpy.context.window_manager
    area = next(scene.viewports())
    view = area.spaces.active.region_3d
    obj = bpy.data.objects["Body"]
    role = ui.role
    if action.endswith("take"):
        if action not in stage:
            assert guard.active
            assert "FINISHED" in bpy.ops.bas.control(action="take")
            stage[action] = True
            return
        if not guard.editing:
            return
        assert not guard.active
        path = Path(bpy.data.filepath)
        checkpoint = path.with_name("checkpoint.blend")
        assert path.name == "editable.blend" and checkpoint.exists()
        assert bridge.sha(path) == bridge.sha(checkpoint)
        if role == "writer":
            assert len(obj.data.vertices) == 16 and len(obj.modifiers) == 1
        obj.location.x += 1
        assert obj.location.x == 1
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False)
        assert bridge.sha(path) != bridge.sha(checkpoint)
        bpy.ops.screen.screenshot(filepath=str(test / (action + ".png")))
    elif action == "navigate":
        assert guard.active
        if not stage.get(action):
            stage[action] = time.monotonic()
            view.view_rotation = (.91, .39, .13, .12)
            view.view_location.x += .18
            view.view_distance *= .91
            return
        if scene.following:
            return
        assert not ui.detached
        bpy.ops.screen.screenshot(filepath=str(test / "navigation.png"))
    elif action == "follow":
        assert not scene.following
        assert "FINISHED" in bpy.ops.bas.control(action="follow")
        assert scene.following and scene.view_state(view) == scene._expected
    elif action in ("probe", "compare"):
        assert guard.active and s["phase"] == "paused"
        key = test / "geometry.json"
        info = dict(coords=[list(v.co) for v in obj.data.vertices], edges=len(obj.data.edges),
                    faces=len(obj.data.polygons), light=bpy.data.objects["Key"].data.energy,
                    camera=bpy.data.objects["Lens"].data.lens, material=list(obj.active_material.diffuse_color))
        assert len(info["coords"]) == 16 and info["faces"] == 14
        if action not in stage:
            if action == "compare":
                assert json.loads(key.read_text()) == info
            else:
                key.write_text(json.dumps(info))
            stage[action] = (time.monotonic(), scene.signature())
            win = bpy.context.window
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            for button in ("G", "R", "S", "DEL", "X", "TAB", "H"):
                for value in ("PRESS", "RELEASE"):
                    win.event_simulate(type=button, value=value, x=area.x + 160, y=area.y + 125)
            return
        else:
            when, before = stage[action]
            if time.monotonic() - when < .55:
                return
            assert guard.blocked_until > when
            assert not ui.detached and bpy.context.mode == "OBJECT" and scene.signature() == before
            assert json.loads(key.read_text()) == info and not obj.hide_get()
        bpy.ops.screen.screenshot(filepath=str(test / (action + ".png")))
    elif action in ("zh", "en", "viewer-zh", "viewer-en"):
        expected = action.split("-")[-1].upper()
        if not action.startswith("viewer-") and action not in stage:
            before = bpy.context.preferences.view.language
            wm.bas_language = expected
            assert wm.bas_language == expected and language.current == expected
            assert bpy.context.preferences.view.language == before
            stage[action] = True
        if language.current != expected:
            return
        assert guard.active
        if not stage.get(action + "-wait"):
            stage[action + "-wait"] = True
            return
        bpy.ops.screen.screenshot(filepath=str(test / (action + ".png")))
    else:
        raise AssertionError(action)
    print("PASS", action, flush=True)
    (test / (action + ".ok")).touch()


def inspect():
    from blender_ai_studio import bridge, ui
    try:
        if bpy.context.screen:
            s = bridge.status()
            actions = (("viewer-zh", "viewer-en", "viewer-take") if ui.role == "viewer" else
                       ("navigate", "follow", "probe", "compare", "zh", "en", "take"))
            for action in actions:
                if (test / action).exists() and not (test / (action + ".ok")).exists():
                    attempt(action, s)
                    break
    except Exception:
        traceback.print_exc()
        (test / "failed").touch()
        return
    return .1


if not bpy.app.background:
    bpy.app.timers.register(inspect, first_interval=.6, persistent=True)
