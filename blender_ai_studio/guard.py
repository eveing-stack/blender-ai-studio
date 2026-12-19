# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""A temporary event filter, registered only in the private interactive process."""
import time

import bpy

active = False
generation = 0
request = False
editing = False
warning = ""
blocked_until = 0
NAV = {"TRACKPADPAN", "TRACKPADZOOM",
       "MOUSEROTATE", "MOUSESMARTZOOM", "NUMPAD_1", "NUMPAD_2", "NUMPAD_3", "NUMPAD_4",
       "NUMPAD_5", "NUMPAD_6", "NUMPAD_7", "NUMPAD_8", "NUMPAD_9", "NUMPAD_PLUS",
       "NUMPAD_MINUS", "HOME", "N"}


def allowed(window, event):
    key = event.type
    if (key.startswith(("TIMER", "NDOF_")) or key in
            ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE", "WINDOW_DEACTIVATE", "WINDEACTIVATE")):
        return True
    x, y = event.mouse_x, event.mouse_y
    for area in window.screen.areas:
        if area.type not in ("VIEW_3D", "NODE_EDITOR"):
            continue
        for region in area.regions:
            if not (region.x <= x < region.x + region.width and region.y <= y < region.y + region.height):
                continue
            if region.type == "UI" and area.type == "VIEW_3D" and key == "LEFTMOUSE":
                return (getattr(region, "active_panel_category", "") == "AI Studio"
                        or x > region.x + region.width - 30)
            if key == "MIDDLEMOUSE":
                return not event.alt
            if key in ("WHEELUPMOUSE", "WHEELDOWNMOUSE"):
                return not (event.alt or event.ctrl or event.shift)
            if area.type == "VIEW_3D" and key in NAV and not (event.alt or event.shift):
                return not event.ctrl or key in ("NUMPAD_1", "NUMPAD_3", "NUMPAD_7")
    return False


class BAS_OT_protect(bpy.types.Operator):
    bl_idname = "bas.protect"
    bl_label = "AI Studio"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        global active, generation
        generation += 1
        self.serial = generation
        context.window_manager.modal_handler_add(self)
        active = True
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        global blocked_until
        if not active or self.serial != generation:
            return {"FINISHED", "PASS_THROUGH"}
        if allowed(context.window, event):
            return {"PASS_THROUGH"}
        if event.value == "PRESS":
            blocked_until = time.monotonic() + 1.7
        return {"RUNNING_MODAL"}


def enable():
    if not active:
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            if "RUNNING_MODAL" not in bpy.ops.bas.protect():
                raise RuntimeError("观看保护未启动")


def disable():
    global active, request
    active = request = False
