# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Offline tests with no Blender launches."""
import copy
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from blender_ai_studio import bridge as b, plan
from package import PLUGIN, SOURCE, NOTICES


class Tests(unittest.TestCase):
    def setUp(self):
        Path("work").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir="work")
        self.addCleanup(tmp.cleanup)
        root = patch.object(b, "ROOT", Path(tmp.name).resolve())
        root.start()
        self.addCleanup(root.stop)
        self.demo = plan.read(b.HERE / "camera.json")

    def test_whitelist(self):
        for attack in [dict(op="python"), dict(filepath="unknown"), dict(name="../A"),
                       dict(at=[False, 0, 0]), dict(size=[0, 0, 1]), dict(color="blue"),
                       dict(rot=[0, float("nan"), 0]), dict(bevel=20)]:
            task = copy.deepcopy(self.demo)
            task["steps"][0]["ops"][1].update(attack)
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                plan.validate(task)
        self.assertFalse((b.ROOT / "state.json").exists())

    def test_limits(self):
        for value in (True, -1, 0, 61, float("inf")):
            with self.assertRaises(ValueError):
                plan.validate(dict(self.demo, interval=value))
        for steps in ([], self.demo["steps"] * 10, self.demo["steps"][:1] * 2,
                      self.demo["steps"][1:]):
            with self.assertRaises(ValueError):
                plan.validate(dict(self.demo, steps=steps))
        large = b.ROOT / "large.json"
        large.write_bytes(b"x" * 262145)
        with self.assertRaises(ValueError):
            plan.read(large)

    def test_lock_and_ownership(self):
        with b.transaction() as s:
            with self.assertRaises(TimeoutError):
                b.status(0)
            s["writer"] = dict(pid=os.getpid(), token="local")
            self.assertTrue(b.owned(s, "writer", "local"))
            self.assertFalse(b.owned(s, "writer", "wrong"))
            s["writer"]["pid"] += 1
            self.assertFalse(b.owned(s, "writer", "local"))
            s.clear()
        with b.acquire("writer"):
            self.assertTrue(b.live("writer"))
            with self.assertRaises(ValueError):
                b.command("new", task=self.demo)
        self.assertFalse(b.live("writer"))

    def test_rollback(self):
        with self.assertRaises(ValueError):
            b.command("new", "missing.exe", task=self.demo)
        self.assertEqual(b.status(), {"phase": "idle"})
        for action in ("watch", "pause", "resume", "recover", "close", "front", "refresh"):
            with self.assertRaises(ValueError):
                b.command(action)

    def test_dead_start(self):
        with b.transaction() as s:
            s.update(id="1" * 16, plan=self.demo, versions=[], objects=0, error="", events=[],
                     writer=dict(ready=False, beat=time.time()-40), viewer=None, paused=False, target="front")
        self.assertEqual(b.status()["phase"], "error")
        self.assertIsNone(b.status()["writer"])
        with self.assertRaises(ValueError):
            b.command("back")

    def test_path_guard(self):
        with self.assertRaises(ValueError):
            b.folder({"id": "../" + "a" * 13})
        with self.assertRaises(ValueError):
            b.snapshot(dict(id="a" * 16, versions=["../" + "a" * 61]))
        with self.assertRaises(ValueError):
            b.snapshot(dict(id="a" * 16, versions=[]), -1)

    def test_package(self):
        self.assertEqual(len(SOURCE), len(set(SOURCE)))
        self.assertTrue(set(PLUGIN + NOTICES) <= set(SOURCE))
        for name in SOURCE:
            self.assertNotIn("..", Path(name).parts)
            self.assertFalse(Path(name).is_absolute())
            self.assertNotIn(Path(name).parts[0], ("work", "outputs", ".git"))
        self.assertEqual(json.loads((b.HERE / "camera.json").read_text("utf-8")), self.demo)


if __name__ == "__main__":
    unittest.main()
