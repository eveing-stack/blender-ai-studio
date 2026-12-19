# © 2026 EVEING
bl_info = {
    "name": "Blender AI Studio",
    "author": "EVEING (@0399199-stack)",
    "version": (0, 1, 0),
    "blender": (4, 5, 0),
    "location": "3D View > Sidebar > AI Studio",
    "description": "本机分步建模、前后台接力与独立快照观察 (Windows)",
    "category": "3D View",
}


def register():
    from . import ui
    ui.register()


def unregister():
    from . import ui
    ui.unregister()
