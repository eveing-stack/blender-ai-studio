# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Native 3D View sidebar. In an ordinary Blender this is only a controller."""
from pathlib import Path

import bpy
from bpy_extras.io_utils import ImportHelper

from . import bridge, plan

role = "controller"
detached = False
current = {}
tab_opened = False
PHASE = dict(starting="正在启动", paused="已暂停", running="制作中", switching="正在交接",
             pausing="等待暂停", stopping="正在停止", done="已完成", stopped="已停止", error="需恢复")


def update():
    global current, tab_opened
    try:
        state = bridge.status(wait=0)
    except TimeoutError:
        return .25
    except (OSError, ValueError, KeyError):
        state = {"phase": "unavailable"}
    changed = current != state
    current = state
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            if role != "controller" and not tab_opened and area.spaces.active.show_region_ui:
                for region in area.regions:
                    if region.type == "UI" and region.width > 10 and hasattr(region, "active_panel_category"):
                        try:
                            region.active_panel_category = "AI Studio"
                            tab_opened = True
                        except (TypeError, AttributeError, RuntimeError):
                            pass
            if changed:
                for region in area.regions:
                    if region.type == "UI":
                        region.tag_redraw()
    return .6


def execute(operator, action, task=None):
    try:
        bridge.command(action, bpy.app.binary_path, task=task, job=current.get("id"))
    except (ValueError, OSError, KeyError) as exc:
        operator.report({"ERROR"}, str(exc))
        return {"CANCELLED"}
    update()
    return {"FINISHED"}


class BAS_OT_control(bpy.types.Operator):
    bl_idname = "bas.control"
    bl_label = "控制本机任务"
    bl_options = {"INTERNAL"}
    action: bpy.props.StringProperty()

    @classmethod
    def description(cls, context, properties):
        return {"new": "在独立前台窗口制作海盐相机",
                "back": "从安全存档转到独立后台，关闭受管制作窗口",
                "front": "在独立窗口打开已保存进度",
                "watch": "打开最新存档的独立副本",
                "refresh": "用最新存档刷新观察副本",
                "stop": "停止受管制作并保留存档，观察窗口可继续使用",
                "recover": "从上次已保存的版本恢复到前台，不合并手动编辑",
                "close": "只关闭独立观察窗口",
                "pause": "完成当前步骤后暂停",
                "resume": "从下一步继续制作"}.get(properties.action, "本机操作")

    def execute(self, context):
        task = plan.read(bridge.HERE / "camera.json") if self.action == "new" else None
        return execute(self, self.action, task)


class BAS_OT_import(bpy.types.Operator, ImportHelper):
    bl_idname = "bas.import_plan"
    bl_label = "载入任务并在前台开始"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            task = plan.read(Path(self.filepath))
        except (ValueError, OSError, RecursionError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        return execute(self, "new", task)


def button(layout, action, text, icon, active=True, primary=False):
    row = layout.row(align=True)
    row.enabled = active
    if primary:
        row.scale_y = 1.35
    row.operator("bas.control", text=text, icon=icon).action = action


def new_task(layout):
    button(layout, "new", "制作海盐相机", "CAMERA_DATA", primary=True)
    layout.operator("bas.import_plan", text="载入 JSON 任务", icon="IMPORT")


class BAS_PT_studio(bpy.types.Panel):
    bl_label = "Blender AI Studio"
    bl_idname = "BAS_PT_studio"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Studio"

    def draw(self, context):
        layout = self.layout
        s = current
        if detached:
            layout.label(text=detached, icon="ERROR")
            layout.label(text="若有编辑，请先另存为新文件")
            layout.label(text="请在主控制面板检查任务")
            return
        phase = s.get("phase", "idle")
        if phase == "unavailable":
            layout.label(text="无法读取本机任务", icon="ERROR")
            return
        if phase == "idle":
            layout.label(text="本机暂无任务", icon="PLUGIN")
            new_task(layout)
            layout.label(text="将在独立窗口开始")
            return
        p, v = s["writer"], s["viewer"]
        where = "存档" if not p else ("前台" if p["mode"] == "front" else "后台")
        label = PHASE[phase]
        if p and p["ready"] and not p["responsive"]:
            label = "等待响应"
        if role == "viewer":
            layout.label(text="观察副本  ·  " + (f"版本 {v['step']}" if v else "关闭中"), icon="HIDE_OFF")
        layout.label(text=f"{where}  ·  {label}", icon="ERROR" if s["error"] else "PLUGIN")
        layout.label(text=s["name"], icon="FILE_BLEND")
        n, total = s["step"], s["total"]
        layout.progress(factor=n / total, type="BAR", text=f"已保存  {n} / {total}")
        if n:
            layout.label(text=s["label"])
        layout.separator()
        if role != "viewer":
            if s["error"]:
                row = layout.row()
                row.alert = True
                row.label(text=s["error"], icon="ERROR")
                button(layout, "recover", "从存档恢复", "RECOVER_LAST", primary=True)
            elif p:
                enabled = phase not in ("starting", "stopping", "switching", "pausing")
                if n < total:
                    if s["paused"]:
                        button(layout, "resume", "继续制作", "PLAY", enabled, True)
                    else:
                        button(layout, "pause", "暂停制作", "PAUSE", enabled, True)
                    if p["mode"] == "front":
                        button(layout, "back", "切换到后台", "WINDOW", enabled)
                    else:
                        button(layout, "front", "切换到前台", "WINDOW", enabled)
                button(layout, "stop", "停止制作" if n < total else "关闭制作窗口", "CANCEL",
                       not p["stop"])
            elif n < total:
                button(layout, "front", "回到前台", "WINDOW")
                button(layout, "back", "后台续作", "PLAY")
        if v:
            layout.separator()
            if role != "viewer":
                info = f"观察版本  {v['step']} / {total}" if v["responsive"] else "观察窗口连接中"
                layout.label(text=info, icon="HIDE_OFF")
            elif v["step"] < n:
                layout.label(text="有新版本可刷新", icon="INFO")
            button(layout, "refresh", "刷新观察副本", "FILE_REFRESH", v["ready"] and not v["stop"])
            button(layout, "close", "关闭观察", "X", not v["stop"])
        elif role != "viewer":
            button(layout, "watch", "打开观察副本", "HIDE_OFF", bool(n))
        if not p and not v and role == "controller":
            layout.separator()
            new_task(layout)
        if n:
            layout.operator("wm.path_open", text="查看版本文件", icon="FILE_FOLDER").filepath = str(
                Path(s["latest"]).parent)
        layout.separator()
        layout.label(text="最近记录", icon="TIME")
        for line in reversed(s["events"][-3:]):
            layout.label(text=line)


class BAS_PT_about(bpy.types.Panel):
    bl_label = "关于"
    bl_idname = "BAS_PT_about"
    bl_parent_id = "BAS_PT_studio"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Studio"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        col = self.layout.column()
        col.label(text="Blender AI Studio  0.1.0")
        col.label(text="© 2026 EVEING")
        col.label(text="作者与维护者")
        col.operator("wm.url_open", text="@0399199-stack", icon="URL").url = "https://github.com/0399199-stack"


classes = (BAS_OT_control, BAS_OT_import, BAS_PT_studio, BAS_PT_about)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.app.timers.register(update, first_interval=.3, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(update):
        bpy.app.timers.unregister(update)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
