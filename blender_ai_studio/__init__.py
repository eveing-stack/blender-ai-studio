# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

bl_info = {
    "name": "Blender AI Studio",
    "author": "EVEING (@eveing-stack)",
    "version": (0, 3, 0),
    "blender": (4, 5, 0),
    "location": "3D View > Sidebar > AI Studio",
    "description": "实时曲面、放样、铺管和精细倒角，支持前后台接力与独立观察 (Windows)",
    "doc_url": "https://github.com/eveing-stack/blender-ai-studio/blob/main/docs/tutorial.md",
    "category": "3D View",
}


def register():
    import bpy
    from . import bridge, ui
    bridge.ROOT = bridge.profile_root("%d.%d" % bpy.app.version[:2])
    ui.register()


def unregister():
    from . import ui
    ui.unregister()
