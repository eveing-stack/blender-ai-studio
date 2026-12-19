# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Bounded modeling vocabulary shared by the CLI, panel and worker."""
import base64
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
SURFACES = ("grid", "loft", "lathe", "mesh", "tube")
GEOMETRY = SHAPES + SURFACES
PLACING = "rot parent collection"
PBR = "roughness metallic specular transmission ior coat coat_roughness emission glow"
MAX_BYTES = 128 * 1024 * 1024
FIELDS = {
    **{shape: ("at size color", "rot bevel" if shape == "box" else "rot") for shape in SHAPES},
    "group": ("at", PLACING),
    "grid": ("at color rows", PLACING + " cyclic cap flip subdivisions smooth uv"),
    "loft": ("at color sections", PLACING + " segments cap flip subdivisions"),
    "lathe": ("at color profile", PLACING + " segments cap flip subdivisions"),
    "mesh": ("at color vertices faces", PLACING + " smooth uv"),
    "tube": ("at color path radius", PLACING + " cyclic bezier resolution"),
    "wall": ("thickness", "offset even"),
    "paint": ("color", ""), "move": ("at", "rot"), "rotate": ("rot", ""),
    "stretch": ("size", "anchor"), "extrude": ("face distance", "taper"),
    "inset": ("face factor", ""), "bevel": ("width", "segments angle clamp weighted"),
    "material": ("finish color", PBR + " targets texture grain"), "tune": ("", "color " + PBR),
    "assign": ("source", ""),
    "light": ("at target power width", "color height shape"), "relight": ("at target power width", "color"),
    "camera": ("at target lens", "ortho"), "view": ("at target", ""),
    "focus": ("", "direction distance"), "preview": ("mode", "strength"),
}


def count(value, low, high):
    require(type(value) is int and low <= value <= high, "曲面采样数量无效")


def points(rows, size=3):
    require(isinstance(rows, list) and len(rows) >= 2, "需要至少两个采样点")
    for p in rows:
        require(isinstance(p, list) and len(p) == size, "采样点维数不符")
        for x in p:
            number(x, -100, 100)


def surface(op):
    kind = op["op"]
    if kind == "tube":
        points(op["path"])
        number(op["radius"], .000001, 10)
        count(op.get("resolution", 3), 0, 12)
        require(len(op["path"]) * (10 if op.get("bezier") else 1) *
                (4 + 2 * op.get("resolution", 3)) <= 2000000, "曲面采样数量无效")
        return
    if kind == "mesh":
        points(op["vertices"])
        n = len(op["vertices"])
        require(isinstance(op["faces"], list) and op["faces"], "需要有效的面索引")
        for face in op["faces"]:
            require(isinstance(face, list) and 3 <= len(face) <= 8192
                    and all(type(i) is int and 0 <= i < n for i in face)
                    and len(set(face)) == len(face), "需要有效的面索引")
    else:
        if kind == "grid":
            rows = op["rows"]
            require(isinstance(rows, list) and len(rows) >= 2, "需要至少两个截面")
            for row in rows:
                points(row)
                require(len(row) == len(rows[0]), "截面点数不一致")
            cols = len(rows[0])
            if op.get("cyclic"):
                count(cols, 3, 8192)
            require(not op.get("cap") or op.get("cyclic"), "仅闭合截面可封口")
        else:
            rows = op["sections" if kind == "loft" else "profile"]
            points(rows, 5 if kind == "loft" else 2)
            require(all(min(r[3:] if kind == "loft" else r[1:]) > 0 for r in rows),
                    "截面半径需为正数")
            cols = op.get("segments", 96)
            count(cols, 3, 8192)
        sub = op.get("subdivisions", 1)
        count(sub, 1, 64)
        n = ((len(rows) - 1) * sub + 1) * cols
    count(n, 3, 1000000)
    if "uv" in op:
        points(op["uv"], 2)
        require(len(op["uv"]) == n, "UV 与顶点数量不一致")


def validate(plan):
    require(isinstance(plan, dict) and set(plan) == {"name", "interval", "steps"}, "任务字段不正确")
    label(plan["name"])
    number(plan["interval"], 0.25, 60)
    steps = plan["steps"]
    require(isinstance(steps, list) and steps, "需要至少一个步骤")
    known = {}
    materials = set()
    for step in steps:
        require(isinstance(step, dict) and set(step) == {"label", "ops"}, "步骤字段不正确")
        label(step["label"])
        ops = step["ops"]
        require(isinstance(ops, list) and ops, "每步需要至少一个操作")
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
                if "parent" in op:
                    label(op["parent"])
                    require(known.get(op["parent"]) == "group", "父级组不存在")
                if "collection" in op:
                    label(op["collection"])
                if kind == "relight":
                    require(known.get(name) == "light", "请先创建这盏灯")
                elif kind not in (*GEOMETRY, "group", "light", "camera"):
                    require(name in known and known[name] in GEOMETRY, "只能修改已有几何体")
                else:
                    require(name not in known, "对象名称重复")
                    known[name] = kind
            allowed = keys.union(optional.split())
            if kind not in ("preview", "assign"):
                allowed.add("duration")
            require(keys <= op.keys() <= allowed, f"{kind} 字段不正确")
            for key in ("cyclic", "cap", "flip", "smooth", "bezier", "clamp", "weighted", "even"):
                if key in op:
                    require(type(op[key]) is bool, "选项需为布尔值")
            if kind in SURFACES:
                surface(op)
            if kind == "wall":
                number(op["thickness"], .000001, 10)
                number(op.get("offset", -1), -1, 1)
            if kind in ("wall", "stretch", "bevel"):
                require(known[name] != "tube", "曲线不支持此网格操作")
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
                targets = op.get("targets", [])
                require(isinstance(targets, list) and all(isinstance(t, str) and
                        known.get(t) in GEOMETRY for t in targets), "材质目标不存在")
                if "grain" in op:
                    grain = op["grain"]
                    require(isinstance(grain, dict) and
                            set(grain) == {"scale", "depth", "strength", "low", "high"}, "微纹理参数无效")
                    number(grain["scale"], .01, 10000)
                    number(grain["depth"], 0, 1)
                    number(grain["strength"], 0, 1)
                    number(grain["low"], 0, 1)
                    number(grain["high"], grain["low"], 1)
                if "texture" in op:
                    tex = op["texture"]
                    require(isinstance(tex, dict) and set(tex) == {"width", "height", "rgb"},
                            "纹理格式无效")
                    for dim in ("width", "height"):
                        count(tex[dim], 1, 4096)
                    size = tex["width"] * tex["height"] * 3
                    require(isinstance(tex["rgb"], str) and len(tex["rgb"]) == 4 * ((size + 2) // 3)
                            and len(base64.b64decode(tex["rgb"], validate=True)) == size, "纹理格式无效")
                materials.update(targets)
                materials.add(name)
            if kind == "assign":
                label(op["source"])
                require(op["source"] in materials, "来源对象需要先建立节点材质")
                materials.add(name)
            if kind == "tune":
                require(name in materials and op.keys() & set(optional.split()), "需有节点材质和调节参数")
            if kind == "paint":
                materials.discard(name)
            for key in ("roughness", "metallic", "specular", "transmission", "coat", "coat_roughness"):
                if key in op:
                    number(op[key], 0, 1)
            if "emission" in op:
                number(op["emission"], 0, 100)
            if "glow" in op:
                require(isinstance(op["glow"], str) and re.fullmatch("[0-9a-fA-F]{6}", op["glow"]),
                        "颜色应为六位十六进制")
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
                number(op["width"], .000001, 10)
                number(op.get("angle", 30), 0, 180)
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
                require(op.get("shape", "SQUARE") in ("RECTANGLE", "SQUARE", "DISK", "ELLIPSE"),
                        "灯光形状无效")
                number(op.get("height", 1), .001, 50)
                number(op["power"], 0, 5000)
                number(op["width"], .01, 50)
            if kind == "camera":
                number(op["lens"], 10, 500)
                number(op.get("ortho", 1), .001, 200)
    return plan


def read(path):
    with path.open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    require(len(payload) <= MAX_BYTES, "JSON 超过 128 MiB")
    return validate(json.loads(payload.decode("utf-8-sig")))
