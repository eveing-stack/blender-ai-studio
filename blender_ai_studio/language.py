# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Plugin-only language preference shared by the host and its private workers."""
import json
import os
import re

import bpy

from . import bridge

choices = ("AUTO", "ZH", "EN")
choice, current = "AUTO", "ZH"


def host():
    locale = bpy.context.preferences.view.language
    if locale == "DEFAULT":
        locale = bpy.app.translations.locale
    return "ZH" if locale.lower().startswith("zh") else "EN"


def sync(controller, select=None):
    global choice, current
    path = bridge.ROOT / "language.json"
    previous = choice, current
    try:
        data = json.loads(path.read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        data = {}
    pref = data.get("language", "AUTO")
    choice = select if select in choices else pref if pref in choices else "AUTO"
    detected = host() if controller else data.get("host", host())
    current = detected if choice == "AUTO" else choice
    if select is not None or (controller and detected != data.get("host")):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(dict(language=choice, host=detected)), "utf-8")
        os.replace(tmp, path)
    return previous != (choice, current)


def tr(text):
    if current == "ZH" or not text:
        return text
    if text in EN:
        return EN[text]
    match = re.fullmatch(r"数值需在 (\S+) 到 (\S+) 之间", text)
    if match:
        return f"Expected {match[1]} to {match[2]}"
    if text.endswith(" 字段不正确"):
        return "Invalid fields for " + text.split()[0]
    if "已连接 · " in text:
        mode, step = text.split("已连接 · ")
        return f"{tr(mode)} connected · {step}"
    if text.startswith("恢复到版本 "):
        return "Restored version " + text.split()[-1]
    if text.startswith("观察 · "):
        return "Viewer · " + tr(text[5:])
    return text


def event(line):
    time, _, body = line.partition(" ")
    return time + " " + (body[:4] + tr(body[4:]) if body[:2].isdigit() else tr(body))


EN = dict(row.split("|", 1) for row in """
跟随 Blender|Follow Blender
插件语言|Add-on language
本机暂无任务|No active project
将在独立窗口开始|Opens in a separate window
体验实时建模（演示）|Try live modeling (demo)
载入 JSON 任务|Load JSON project
载入任务并在前台开始|Load a plan in a new foreground window
控制本机任务|Control local project
本机操作|Local operation
在独立前台窗口制作海盐相机|Build the Sea Salt camera in a new window
交接当前动作到独立后台，关闭受管制作窗口|Continue in a separate background process and close the managed window
在独立窗口接续制作|Continue in a separate window
打开最新存档的独立副本|Inspect a copy of the latest saved step
用最新存档刷新观察副本|Reload the latest saved step in the viewer
停止受管制作并保留存档，观察窗口可继续使用|Stop the writer and keep the saved steps and viewer
从上次已保存的版本恢复到前台，不合并手动编辑|Restore the latest saved step without merging manual edits
只关闭独立观察窗口|Close only the viewer
前台停在当前动作，后台在完成当前步骤后暂停|Pause the foreground action or finish the current background step
从暂停位置继续制作|Continue from the paused position
正在启动|Starting
已暂停|Paused
制作中|Building
正在交接|Switching
等待暂停|Pausing
正在停止|Stopping
已完成|Complete
已停止|Stopped
需恢复|Recovery needed
等待响应|Waiting for response
存档|Saved
前台|Foreground
后台|Background
观察副本|Viewer
关闭中|Closing
版本|Version
已保存|Saved
从存档恢复|Recover saved step
暂停制作|Pause
继续制作|Resume
切换到后台|Switch to background
切换到前台|Switch to foreground
停止制作|Stop building
关闭制作窗口|Close writer
回到前台|Continue in foreground
后台续作|Continue in background
观察版本|Viewing
观察窗口连接中|Connecting viewer
有新版本可刷新|Newer version available
刷新观察副本|Refresh viewer
关闭观察|Close viewer
打开观察副本|Open viewer
查看版本文件|Show saved files
最近记录|Recent activity
关于|About
作者与维护者|Author and maintainer
项目仓库|Project repository
若有编辑，请先另存为新文件|Save your edits to a new file
请在主控制面板检查任务|Check the main control panel
观看保护已开启|Viewing protection on
已拦截编辑|Edit blocked
已暂停跟随|Following paused
恢复跟随|Resume following
接管编辑|Take over editing
编辑观察副本|Edit a separate copy
正在校验副本|Verifying copy
已接管独立副本|Editing separate copy
检查点已校验|Checkpoint verified
打开副本目录|Show copy folder
暂停并保存独立副本后开放编辑|Pause, verify a separate copy, then enable editing
仅从观察版本分离副本，不影响制作|Edit a copy of the viewed version without affecting the writer
回到当前制作视角|Return to the current shot
创建方体|Build box
创建圆柱|Build cylinder
创建球体|Sweep sphere
创建圆环|Sweep torus
挤出|Extrude
内插|Inset
拉伸|Stretch
倒角|Bevel
移动|Move
旋转|Rotate
着色|Color
取景|Frame
局部跟随|Frame detail
相机|Camera
灯光|Light
调光|Adjust light
预览|Preview
创建表面着色器|Build surface
添加颜色节点|Add RGB
连接底色|Link base color
添加数值节点|Add value
连接粗糙度|Link roughness
调节材质|Tune material
应用材质|Assign material
金属|Metal
塑料|Plastic
玻璃|Glass
底色|Base color
粗糙度|Roughness
透射|Transmission
海盐相机|Sea Salt camera
弧光台灯|Arc lamp
搭建圆角机身|Round the body
包覆青绿色外壳|Color the case
压入黄铜饰条|Fit brass inlay
装配镜头卡口|Fit lens mount
叠加对焦环|Stack focus rings
嵌入光圈|Fit aperture
设置蓝色镜片|Fit lens
制作镜面反光|Add reflections
安装取景器|Mount finder
增加快门和拨盘|Add shutter and dials
添加闪光灯|Mount flash
细化握柄纹路|Shape the grip
添加背带挂耳|Fit strap clips
调整主光和轮廓光|Set studio lights
完成相机取景|Frame the camera
制作中断，请从存档恢复|Interrupted. Recover saved step
制作实例仍在运行|Writer still running
制作已停止|Writer stopped
制作锁尚未释放|Writer lock still held
后台制作完成|Background complete
启动前台|Starting foreground
启动后台|Starting background
已关闭观察|Viewer closed
已分离观察副本|Viewer copy detached
已暂停并接管独立副本|Paused for editing a copy
已继续|Resumed
观察窗口已离线|Viewer disconnected
JSON 超过 128 MiB|JSON exceeds 128 MiB
微纹理参数无效|Invalid grain settings
创建噪波纹理|Create noise texture
微调表面凹凸|Tune bump strength
建立组件|Create group
铺设曲面|Build surface
截面放样|Loft sections
旋转成形|Revolve profile
沿线铺管|Sweep tube
构建网格|Build mesh
增加壁厚|Thicken shell
连接纹理|Connect texture
对象|objects
顶点|verts
面|faces
控制点|points
曲面采样数量无效|Invalid surface sample count
需要至少两个采样点|At least two samples required
采样点维数不符|Invalid point dimension
需要有效的面索引|Invalid face indices
需要至少两个截面|At least two sections required
截面点数不一致|Inconsistent row lengths
仅闭合截面可封口|Only closed sections support caps
截面半径需为正数|Section radius must be positive
UV 与顶点数量不一致|UV count must match vertex count
父级组不存在|Parent group missing
选项需为布尔值|Expected a boolean
曲线不支持此网格操作|Mesh operation unavailable on curve
材质目标不存在|Material target missing
纹理格式无效|Invalid raw texture
灯光形状无效|Invalid light shape
不能拉伸零厚度网格|Cannot stretch a flat mesh
任务字段不正确|Invalid project fields
任务定义已改动，已脱离控制|Plan changed. Detached
保存失败|Save failed
倒角段数应为 1 到 12|Use 1 to 12 bevel segments
副本校验失败|Copy verification failed
动作进度无效|Invalid operation progress
取景方向不能为零|View direction cannot be zero
只支持塑料、金属和玻璃|Choose plastic, metal or glass
只能修改已有几何体|Select existing geometry
名称为空、过长或含特殊字符|Empty, long or invalid name
回退前请先关闭观察窗口|Close the viewer before rollback
固定端应为局部坐标轴的正面或负面|Use a signed local axis as anchor
圆柱只能操作局部 ±Z 端面|Select a local Z cap on a cylinder
存档与任务不一致|Checkpoint does not match plan
实例身份已失效|Instance expired
对象名称冲突|Object name conflict
对象名称重复|Duplicate object name
当前任务已变化|Project changed
当前没有可暂停或继续的制作|Nothing to pause or resume
接管存档失败，仍受保护|Save failed. Protection on
控制端忙，请重试|Controller busy. Retry
操作失败，请检查实例日志|Failed. Check the session log
操作未获允许|Unsupported operation
无效任务编号|Invalid project ID
无效版本编号|Invalid version ID
无法读取本机任务|Cannot read local project
未知指令|Unknown command
未知角色|Unknown role
来源对象需要先建立节点材质|Source needs a node material
校验失败|Verification failed
检测到手动编辑，已脱离控制|Edit detected. Detached
模式无效|Invalid mode
此版本尚未保存|Version not saved yet
步骤字段不正确|Invalid step fields
每步需要至少一个操作|At least one operation per step
版本校验失败，请恢复更早版本|Damaged file. Restore earlier step
端面应为 ±X、±Y 或 ±Z|Use ±X, ±Y or ±Z
端面过大或过小，请调整收放比例|Cap out of range. Adjust taper
观看保护未启动|Protection unavailable
视点过近|Viewpoint too close
请先停止制作并关闭观察|Stop writer and close viewer first
请先创建这盏灯|Create this light first
请先打开观察窗口|Open the viewer first
请先新建任务|Create a project first
请在方体或圆柱的端面上操作|Use a box or cylinder cap
请明确选择恢复存档|Select Recover saved step
身份或制作锁不匹配|Identity or writer lock mismatch
需有节点材质和调节参数|Provide a node material and parameters
需要至少一个步骤|At least one step required
需要三维数组|Expected three components
需要唯一平整的端面，请检查挤出方向|Choose one flat end face
需要指定 blender.exe 的完整路径|Use the full path to blender.exe
预览需为 solid 或 rendered|Choose solid or rendered
颜色应为六位十六进制|Use a six-digit hex color
""".strip().splitlines())
