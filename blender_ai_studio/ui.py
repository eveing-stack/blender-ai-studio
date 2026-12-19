# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Native 3D View sidebar. In an ordinary Blender this is only a controller."""
from pathlib import Path
import time

import bpy
from bpy_extras.io_utils import ImportHelper

from . import bl_info, bridge, guard, language, plan, scene, studio
from .language import tr

role = "controller"
detached = False
current = {}
tab_opened = False
last_ui = None
PHASE = dict(starting="正在启动", paused="已暂停", running="制作中", switching="正在交接",
             pausing="等待暂停", stopping="正在停止", done="已完成", stopped="已停止", error="需恢复")
ACTIONS = {
    "noise": "创建噪波纹理", "bump": "微调表面凹凸",
    "group": "建立组件", "grid": "铺设曲面", "loft": "截面放样", "lathe": "旋转成形",
    "tube": "沿线铺管", "mesh": "构建网格", "wall": "增加壁厚", "texture": "连接纹理",
    "box": "创建方体", "cylinder": "创建圆柱", "sphere": "创建球体", "torus": "创建圆环",
    "extrude": "挤出", "inset": "内插", "stretch": "拉伸", "bevel": "倒角",
    "move": "移动", "rotate": "旋转", "paint": "着色", "view": "取景", "focus": "局部跟随",
    "camera": "相机", "light": "灯光", "relight": "调光", "preview": "预览",
    "shader": "创建表面着色器", "rgb": "添加颜色节点", "link_rgb": "连接底色",
    "value": "添加数值节点", "link_value": "连接粗糙度", "tune": "调节材质",
    "material": "调节材质", "assign": "应用材质", "metal": "金属", "glass": "玻璃", "plastic": "塑料"
}


def update():
    global current, tab_opened, last_ui
    try:
        language.sync(role == "controller")
        state = bridge.status(wait=0)
    except TimeoutError:
        return .1
    except (OSError, ValueError, KeyError):
        state = {"phase": "unavailable"}
    flags = (guard.active, guard.request, guard.editing, guard.warning, language.current,
             language.choice, guard.blocked_until > time.monotonic(), scene.following)
    changed = current != state or flags != last_ui
    current, last_ui = state, flags
    for area in scene.viewports():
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
    return .12 if state.get("live") else .35


def execute(operator, action, task=None):
    try:
        bridge.command(action, bpy.app.binary_path, task=task, job=current.get("id"))
    except (ValueError, OSError, KeyError) as exc:
        operator.report({"ERROR"}, tr(str(exc)))
        return {"CANCELLED"}
    update()
    return {"FINISHED"}


class BAS_OT_control(bpy.types.Operator):
    bl_idname = "bas.control"
    bl_label = "AI Studio"
    bl_options = {"INTERNAL"}
    action: bpy.props.StringProperty()

    @classmethod
    def description(cls, context, properties):
        return tr({"new": "在独立前台窗口制作海盐相机",
                   "back": "交接当前动作到独立后台，关闭受管制作窗口",
                   "front": "在独立窗口接续制作", "watch": "打开最新存档的独立副本",
                   "refresh": "用最新存档刷新观察副本",
                   "stop": "停止受管制作并保留存档，观察窗口可继续使用",
                   "recover": "从上次已保存的版本恢复到前台，不合并手动编辑",
                   "close": "只关闭独立观察窗口",
                   "pause": "前台停在当前动作，后台在完成当前步骤后暂停",
                   "resume": "从暂停位置继续制作", "follow": "回到当前制作视角",
                   "take": "仅从观察版本分离副本，不影响制作" if role == "viewer" else
                   "暂停并保存独立副本后开放编辑"}.get(properties.action, "本机操作"))

    def execute(self, context):
        if self.action in ("take", "follow"):
            if not guard.active or role == "controller":
                return {"CANCELLED"}
            if self.action == "follow":
                scene.follow()
            else:
                guard.request = True
            update()
            return {"FINISHED"}
        task = plan.read(bridge.HERE / "camera.json") if self.action == "new" else None
        return execute(self, self.action, task)


class BAS_OT_import(bpy.types.Operator, ImportHelper):
    bl_idname = "bas.import_plan"
    bl_label = "AI Studio · JSON"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={"HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return tr("载入任务并在前台开始")

    def execute(self, context):
        try:
            task = plan.read(Path(self.filepath))
        except (ValueError, OSError, RecursionError) as exc:
            self.report({"ERROR"}, tr(str(exc)))
            return {"CANCELLED"}
        return execute(self, "new", task)


def button(layout, action, text, icon, active=True, primary=False):
    row = layout.row(align=True)
    row.enabled = active
    if primary:
        row.scale_y = 1.35
    row.operator("bas.control", translate=False, text=tr(text), icon=icon).action = action


def new_task(layout):
    button(layout, "new", "体验实时建模（演示）", "CAMERA_DATA", primary=True)
    layout.operator("bas.import_plan", translate=False, text=tr("载入 JSON 任务"), icon="IMPORT")


def display_op(layout, op):
    kind = op["op"]
    verb = tr(ACTIONS[op.get("finish", kind)])
    t = op["amount"]
    title = f"{op['index']}/{op['total']}    {op['name'] or verb}"
    layout.label(translate=False, text=title, icon="MESH_DATA")
    if kind in studio.PHASES:
        layout.label(translate=False, text=verb, icon="NODETREE")
        return
    value = f"{t:.0%}"
    if "thickness" in op:
        value = f"{op['thickness']*1000:.3f} mm"
    elif "faces" in op:
        value = f"{op['verts']:,} {tr('顶点')} · {op['faces']:,} {tr('面')}"
    elif "points" in op:
        value = f"{op['points']:,} {tr('控制点')}"
    elif kind == "extrude":
        value = f"{op['face']}  {t * op['distance']:.3f} m"
    elif "width" in op:
        value = f"{op['width']*1000:.3f} mm"
    elif "power" in op:
        value = f"{op['power']:.0f} W"
    if "roughness" in op:
        param = "transmission" if op.get("finish") == "glass" else "roughness"
        key = tr("透射" if param == "transmission" else "粗糙度")
        value = f"{key} {op[param]:.2f}"
    layout.progress(translate=False, factor=t, type="BAR", text=f"{verb}  {value}")


class BAS_PT_studio(bpy.types.Panel):
    bl_label = "Blender AI Studio"
    bl_idname = "BAS_PT_studio"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Studio"

    def draw(self, context):
        layout = self.layout
        s = current
        layout.prop(context.window_manager, "bas_language", text="", icon="WORLD", translate=False)
        if guard.editing:
            layout.label(translate=False, text=tr("已接管独立副本"), icon="UNLOCKED")
            layout.label(translate=False, text=tr("检查点已校验"), icon="CHECKMARK")
            layout.operator("wm.path_open", translate=False, text=tr("打开副本目录"), icon="FILE_FOLDER").filepath = str(
                Path(bpy.data.filepath).parent)
            return
        if detached:
            layout.label(translate=False, text=tr(detached), icon="ERROR")
            layout.label(translate=False, text=tr("若有编辑，请先另存为新文件"))
            layout.label(translate=False, text=tr("请在主控制面板检查任务"))
            return
        phase = s.get("phase", "idle")
        if phase == "unavailable":
            layout.label(translate=False, text=tr("无法读取本机任务"), icon="ERROR")
            return
        if phase == "idle":
            layout.label(translate=False, text=tr("本机暂无任务"), icon="PLUGIN")
            new_task(layout)
            layout.label(translate=False, text=tr("将在独立窗口开始"))
            return
        p, v = s["writer"], s["viewer"]
        where = "存档" if not p else ("前台" if p["mode"] == "front" else "后台")
        label = PHASE[phase]
        if p and p["ready"] and not p["responsive"]:
            label = "等待响应"
        if role == "viewer":
            version = f"{tr('版本')} {v['step']}" if v else tr("关闭中")
            layout.label(translate=False, text=f"{tr('观察副本')}  ·  {version}", icon="HIDE_OFF")
        layout.label(translate=False, text=f"{tr(where)}  ·  {tr(label)}", icon="ERROR" if s["error"] else "PLUGIN")
        layout.label(translate=False, text=tr(s["name"]), icon="FILE_BLEND")
        if s.get("active_label") and role != "viewer":
            layout.label(translate=False, text=tr(s["active_label"]), icon="FORWARD")
        if guard.active:
            protected = "已拦截编辑" if time.monotonic() < guard.blocked_until else "观看保护已开启"
            layout.label(translate=False, text=tr(protected), icon="LOCKED")
            if not scene.following:
                button(layout, "follow", "恢复跟随", "VIEW_CAMERA")
            if guard.warning:
                layout.label(translate=False, text=tr(guard.warning), icon="ERROR")
        n, total = s["step"], s["total"]
        if s["live"] and role != "viewer":
            display_op(layout, s["live"])
        elif n:
            layout.label(translate=False, text=tr(s["label"]))
        count = (s.get("live") or {}).get("objects", s["objects"])
        saved = f"{tr('已保存')}  {n} / {total}"
        if count is not None and role != "viewer":
            saved += f"    ·    {count:,} {tr('对象')}"
        layout.progress(translate=False, factor=n / total, type="BAR", text=saved)
        layout.separator()
        if role != "viewer":
            if s["error"]:
                row = layout.row()
                row.alert = True
                row.label(translate=False, text=tr(s["error"]), icon="ERROR")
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
        if guard.active:
            text = "编辑观察副本" if role == "viewer" else "接管编辑"
            button(layout, "take", "正在校验副本" if guard.request else text, "UNLOCKED",
                   not guard.request and phase not in ("starting", "stopping", "switching"))
        if v:
            layout.separator()
            if role != "viewer":
                info = f"{tr('观察版本')}  {v['step']} / {total}" if v["responsive"] else tr("观察窗口连接中")
                layout.label(translate=False, text=info, icon="HIDE_OFF")
            elif v["step"] < n:
                layout.label(translate=False, text=tr("有新版本可刷新"), icon="INFO")
            button(layout, "refresh", "刷新观察副本", "FILE_REFRESH", v["ready"] and not v["stop"])
            button(layout, "close", "关闭观察", "X", not v["stop"])
        elif role != "viewer":
            button(layout, "watch", "打开观察副本", "HIDE_OFF", bool(n))
        if not p and not v and role == "controller":
            layout.separator()
            new_task(layout)
        if n:
            layout.operator("wm.path_open", translate=False, text=tr("查看版本文件"), icon="FILE_FOLDER").filepath = str(
                Path(s["latest"]).parent)
        layout.separator()
        layout.label(translate=False, text=tr("最近记录"), icon="TIME")
        for line in reversed(s["events"][-3:]):
            layout.label(translate=False, text=language.event(line))


class BAS_PT_about(bpy.types.Panel):
    bl_label = ""
    bl_idname = "BAS_PT_about"
    bl_parent_id = "BAS_PT_studio"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Studio"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(translate=False, text=tr("关于"))

    def draw(self, context):
        col = self.layout.column()
        repo = bl_info["doc_url"].partition("/blob/")[0]
        profile = repo.rsplit("/", 1)[0]
        handle = "@" + profile.rsplit("/", 1)[-1]
        col.label(translate=False, text="Blender AI Studio  %d.%d.%d" % bl_info["version"])
        col.label(translate=False, text="© 2026 EVEING")
        col.label(translate=False, text=tr("作者与维护者"))
        col.operator("wm.url_open", translate=False, text=handle, icon="URL").url = profile
        col.operator("wm.url_open", translate=False, text=tr("项目仓库"), icon="URL").url = repo


classes = (BAS_OT_control, BAS_OT_import, BAS_PT_studio, BAS_PT_about)
LANGS = [(code, text, "", i) for i, (code, text) in
         enumerate(zip(language.choices, ("跟随 Blender", "简体中文", "English")))]
LANGS_EN = [("AUTO", "Follow Blender", "", 0), *LANGS[1:]]


def set_language(self, value):
    language.sync(role == "controller", language.choices[value])
    update()


def register():
    if role != "controller":
        bpy.utils.register_class(guard.BAS_OT_protect)
    bpy.types.WindowManager.bas_language = bpy.props.EnumProperty(
        name="AI Studio", items=lambda self, ctx: LANGS if language.current == "ZH" else LANGS_EN,
        get=lambda self: language.choices.index(language.choice), set=set_language)
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.app.timers.register(update, first_interval=.3, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(update):
        bpy.app.timers.unregister(update)
    if role != "controller":
        guard.disable()
        bpy.utils.unregister_class(guard.BAS_OT_protect)
    del bpy.types.WindowManager.bas_language
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
