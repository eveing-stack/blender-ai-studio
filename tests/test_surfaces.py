# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from blender_ai_studio import bridge, plan


def project(*ops):
    return dict(name="Bench", interval=.3, steps=[dict(label="Shell", ops=list(ops))])


def shape(kind, **fields):
    return dict(op=kind, name="Panel", at=[0, 0, 0], color="FFFFFF", **fields)


class SurfaceTests(unittest.TestCase):
    def test_large_project(self):
        ops = [dict(shape("box", size=[1, 2, 3]), name=f"A{i}") for i in range(4096)]
        data = project(*ops)
        data["steps"].extend(dict(label="Hold", ops=[dict(op="preview", mode="solid")])
                             for _ in range(81))
        with TemporaryDirectory(dir="work") as d, patch.object(bridge, "ROOT", Path(d)), \
                patch.object(bridge, "spawn"):
            bridge.command("new", task=data)
            state = json.loads((Path(d) / "state.json").read_text("utf8"))
            path = bridge.folder(state) / "plan.json"
            self.assertGreater(path.stat().st_size, 262144)
            self.assertLess((Path(d) / "state.json").stat().st_size, 4096)
            self.assertEqual(data, bridge.load_plan(state))
            path.write_text("{}", "utf8")
            with self.assertRaises(ValueError):
                bridge.load_plan(state)

    def test_reject_bad_geometry(self):
        row = [[1, 2, 3], [1, 3, 3]]
        for op in (shape("grid", rows=[row, row[:1]]), shape("grid", rows=[row, row], cap=True),
                   shape("grid", rows=[row, row], uv=row), shape("grid", rows=[row, row], cyclic=1),
                   shape("lathe", profile=[[0, 1], [1, -1]]),
                   shape("loft", sections=[[0, 0, 0, 1, 1]] * 5, segments=8192, subdivisions=64),
                   shape("mesh", vertices=row * 2, faces=[[0, 1, 2, 1]]),
                   shape("mesh", vertices=row * 2, faces=[[0, 1, 4]]),
                   shape("mesh", vertices=row * 2, faces=[[0, 1, True]]),
                   shape("tube", path=row, radius=.1, parent="Missing"),
                   shape("tube", path=row, radius=.1, filepath="../other"),
                   shape("tube", path=row, radius=float("inf"))):
            with self.subTest(kind=op["op"]), self.assertRaises(ValueError):
                plan.validate(project(op))
        for extra in [dict(targets=["Missing"]), dict(texture={"width": 2, "height": 1, "rgb": "bad"}),
                      dict(texture={"file": "test.png"})]:
            with self.assertRaises(ValueError):
                plan.validate(project(shape("grid", rows=[row, row]),
                              dict(op="material", name="Panel", color="FFFFFF", finish="metal", **extra)))
