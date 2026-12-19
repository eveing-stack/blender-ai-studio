# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bounded modeling vocabulary shared by the CLI, panel and worker."""
import json
import math
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value, low, high):
    require(type(value) in (float, int) and low <= value <= high and math.isfinite(value),
            f"数值需在 {low} 到 {high} 之间")


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[\w .\-·]{1,32}", value)
            and value.strip() and len(value.encode()) <= 60, "名称为空、过长或含特殊字符")


def vector(value, low=-100, high=100):
    require(isinstance(value, list) and len(value) == 3, "需要三维数组")
    for component in value:
        number(component, low, high)


SHAPES = ("box", "cylinder", "sphere", "torus")
FACES = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")
PBR = "roughness metallic specular transmission ior"
FIELDS = {
    **{shape: ("at size color", "rot bevel" if shape == "box" else "rot") for shape in SHAPES},
    "paint": ("color", ""), "move": ("at", "rot"), "rotate": ("rot", ""),
    "stretch": ("size", "anchor"), "extrude": ("face distance", "taper"),
    "inset": ("face factor", ""), "bevel": ("width", "segments"),
    "material": ("finish color", PBR), "tune": ("", "color " + PBR),
    "assign": ("source", ""),
    "light": ("at target power width", "color"), "relight": ("at target power width", "color"),
    "camera": ("at target lens", ""), "view": ("at target", ""),
    "focus": ("", "direction distance"), "preview": ("mode", "strength"),
}


def validate(plan):
    require(isinstance(plan, dict) and set(plan) == {"name", "interval", "steps"}, "任务字段不正确")
    label(plan["name"])
    number(plan["interval"], 0.25, 60)
    steps = plan["steps"]
    require(isinstance(steps, list) and 1 <= len(steps) <= 80, "需要 1 到 80 个步骤")
    known = {}
    materials = set()
    for step in steps:
        require(isinstance(step, dict) and set(step) == {"label", "ops"}, "步骤字段不正确")
        label(step["label"])
        ops = step["ops"]
        require(isinstance(ops, list) and 1 <= len(ops) <= 16, "每步需要 1 到 16 个操作")
        for op in ops:
            require(isinstance(op, dict) and isinstance(op.get("op"), str)
                    and op["op"] in FIELDS, "操作未获允许")
            kind = op["op"]
            fields, optional = FIELDS[kind]
            keys = {"op", *fields.split()}
            if kind not in ("view", "preview"):
                keys.add("name")
                name = op.get("name")
                label(name)
                if kind == "relight":
                    require(known.get(name) == "light", "请先创建这盏灯")
                elif kind not in (*SHAPES, "light", "camera"):
                    require(name in known and known[name] in SHAPES, "只能修改已有几何体")
                else:
                    require(name not in known, "对象名称重复")
                    known[name] = kind
            allowed = keys.union(optional.split())
            if kind not in ("preview", "assign"):
                allowed.add("duration")
            require(keys <= op.keys() <= allowed, f"{kind} 字段不正确")
            if "duration" in op:
                number(op["duration"], .12, 15)
            if kind == "preview":
                require(op["mode"] in ("solid", "rendered"), "预览需为 solid 或 rendered")
                number(op.get("strength", .45), 0, 3)
            if kind == "focus":
                direction = op.get("direction", [1, -3, 1])
                vector(direction)
                require(math.hypot(*direction) > .01, "取景方向不能为零")
                number(op.get("distance", 1), .05, 200)
            if kind == "material":
                require(op["finish"] in ("plastic", "metal", "glass"), "只支持塑料、金属和玻璃")
                materials.add(name)
            if kind == "assign":
                label(op["source"])
                require(op["source"] in materials, "来源对象需要先建立节点材质")
                materials.add(name)
            if kind == "tune":
                require(name in materials and op.keys() & set(optional.split()), "需有节点材质和调节参数")
            if kind == "paint":
                materials.discard(name)
            for key in ("roughness", "metallic", "specular", "transmission"):
                if key in op:
                    number(op[key], 0, 1)
            if "ior" in op:
                number(op["ior"], 1, 3)
            if "anchor" in op:
                require(op["anchor"] in FACES, "固定端应为局部坐标轴的正面或负面")
            if kind in ("extrude", "inset"):
                require(known[name] in ("box", "cylinder"), "请在方体或圆柱的端面上操作")
                require(op["face"] in FACES, "端面应为 ±X、±Y 或 ±Z")
                if known[name] == "cylinder":
                    require(op["face"] in ("+Z", "-Z"), "圆柱只能操作局部 ±Z 端面")
            if kind == "inset":
                number(op["factor"], .05, .98)
            if kind == "extrude":
                number(op["distance"], .001, 100)
                number(op.get("taper", 1), .1, 3)
            if kind == "bevel":
                number(op["width"], .0001, 10)
                segments = op.get("segments", 6)
                require(type(segments) is int and 1 <= segments <= 12, "倒角段数应为 1 到 12")
            if "at" in op:
                vector(op["at"])
            if "rot" in op:
                vector(op["rot"], -360, 360)
            if "target" in op:
                vector(op["target"])
                require(math.dist(op["at"], op["target"]) >= .01, "视点过近")
            if "size" in op:
                vector(op["size"], .001, 100)
            if "color" in op:
                require(isinstance(op["color"], str) and re.fullmatch("[0-9a-fA-F]{6}", op["color"]),
                        "颜色应为六位十六进制")
            if "bevel" in op:
                number(op["bevel"], 0, min(op["size"]) / 2)
            if kind in ("light", "relight"):
                number(op["power"], 0, 5000)
                number(op["width"], .01, 50)
            if kind == "camera":
                number(op["lens"], 10, 200)
    require(len(known) <= 200, "每个任务最多 200 个对象")
    return plan


def read(path):
    with path.open("rb") as stream:
        payload = stream.read(262145)
    require(len(payload) <= 262144, "JSON 超过 256 KiB")
    return validate(json.loads(payload.decode("utf-8-sig")))
