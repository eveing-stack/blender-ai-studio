# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Executed by Blender, within the test profile only."""
from pathlib import Path
import os
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
name = "blender_ai_studio"
prefs = bpy.ops.preferences
scripts = Path(os.environ["BLENDER_USER_SCRIPTS"])
assert Path(bpy.utils.user_resource("SCRIPTS")).resolve() == scripts.resolve()
module = scripts / "addons" / name


def check_about(repo_label):
    from blender_ai_studio import bl_info, ui
    panel = Mock()
    column = panel.layout.column.return_value
    author, project = SimpleNamespace(), SimpleNamespace()
    column.operator.side_effect = (author, project)
    ui.BAS_PT_about.draw(panel, bpy.context)
    assert [call.kwargs["text"] for call in column.operator.call_args_list] == ["@eveing-stack", repo_label]
    assert author.url == "https://github.com/eveing-stack"
    assert project.url == author.url + "/blender-ai-studio"
    assert bl_info["author"] == "EVEING (@eveing-stack)"
    assert bl_info["doc_url"].startswith(project.url + "/blob/")
    assert column.label.call_args_list[0].kwargs["text"].endswith("%d.%d.%d" % bl_info["version"])


if args[0] == "install":
    assert not module.exists()
    assert "FINISHED" in prefs.addon_install(filepath=args[1], overwrite=False)
    assert "FINISHED" in prefs.addon_enable(module=name)
    assert (module / "boot.py").is_file()
    assert hasattr(bpy.types, "BAS_PT_studio")
    from blender_ai_studio import ui
    assert bpy.app.timers.is_registered(ui.update)
    assert ui.bridge.status()["phase"] == "idle"
    prefs_view, wm = bpy.context.preferences.view, bpy.context.window_manager
    prefs_view.language = "zh_HANS"
    ui.update()
    assert wm.bas_language == "AUTO" and ui.tr("已暂停") == "已暂停"
    check_about("项目仓库")
    wm.bas_language = "EN"
    assert ui.tr("已暂停") == "Paused" and prefs_view.language == "zh_HANS"
    check_about("Project repository")
    assert len(bpy.context.scene.objects) == 3
    assert "FINISHED" in bpy.ops.wm.save_userpref()
elif args[0] == "language":
    from blender_ai_studio import ui
    prefs_view, wm = bpy.context.preferences.view, bpy.context.window_manager
    ui.update()
    assert wm.bas_language == "EN" and prefs_view.language == "zh_HANS"
    assert ui.tr("已暂停") == "Paused"
    wm.bas_language = "AUTO"
    assert ui.tr("已暂停") == "已暂停"
    prefs_view.language = "en_US"
    ui.update()
    assert ui.tr("已暂停") == "Paused"
    wm.bas_language = "ZH"
    assert ui.tr("已暂停") == "已暂停" and prefs_view.language == "en_US"
    wm.bas_language = "AUTO"
    assert ui.tr("已暂停") == "Paused"
    print("PASS auto, override, restart, reset", flush=True)
elif args[0] == "uninstall":
    assert name in bpy.context.preferences.addons
    from blender_ai_studio import ui
    assert "FINISHED" in prefs.addon_disable(module=name)
    assert not bpy.app.timers.is_registered(ui.update)
    assert not hasattr(bpy.types, "BAS_PT_studio")
    window = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=window, area=window.screen.areas[0]):
        assert "FINISHED" in prefs.addon_remove(module=name)
    assert not module.exists()
    assert "FINISHED" in bpy.ops.wm.save_userpref()
elif args[0] == "geometry":
    sys.path.insert(0, str(Path(__file__).parent))
    import geometry
    geometry.run()
elif args[0] == "desk":
    bpy.ops.wm.open_mainfile(filepath=args[1], load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    assert abs(scene.objects["Vase"].location.x - .88) < 1e-5
    assert scene.objects["Vase"].active_material.name == "BAS_438785"
elif args[0] == "verify":
    import json
    checks = json.loads(Path(args[1]).read_text("utf-8"))
    for index, (path, names, job) in enumerate(checks, 1):
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        assert scene["bas_step"] == index and scene["bas_job"] == job
        assert sorted(o.name for o in scene.objects) == names
        if index == len(checks):
            assert scene.camera and scene.camera.data.lens == 55
            assert sum(o.type == "LIGHT" for o in scene.objects) == 3
            assert scene.objects["Body"].active_material.name == "BAS_25847D"
            assert scene.objects["Top"].active_material.metallic == 1
            assert scene.objects["Bottom"].active_material == scene.objects["Top"].active_material
            assert len(scene.objects["Glass"].active_material.node_tree.links) == 3
            print("VERIFIED", len(checks), len(scene.objects))
else:
    raise ValueError("Unsupported operation")
print("OK", args[0], bpy.app.version_string, flush=True)
if not bpy.app.background:
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
