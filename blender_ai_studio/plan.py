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
FIELDS = {
    **{shape: ("at size color", "rot bevel" if shape == "box" else "rot") for shape in SHAPES},
    "paint": ("color", ""), "move": ("at", "rot"),
    "light": ("at target power width", ""), "camera": ("at target lens", ""),
    "view": ("at target", ""),
}


def validate(plan):
    require(isinstance(plan, dict) and set(plan) == {"name", "interval", "steps"}, "任务字段不正确")
    label(plan["name"])
    number(plan["interval"], 0.25, 60)
    steps = plan["steps"]
    require(isinstance(steps, list) and 1 <= len(steps) <= 80, "需要 1 到 80 个步骤")
    known = {}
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
            if kind != "view":
                keys.add("name")
                name = op.get("name")
                label(name)
                if kind in ("paint", "move"):
                    require(name in known and known[name] in SHAPES, "只能修改已有几何体")
                else:
                    require(name not in known, "对象名称重复")
                    known[name] = kind
            require(keys <= op.keys() <= keys.union(optional.split()), f"{kind} 字段不正确")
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
            if kind == "light":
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
