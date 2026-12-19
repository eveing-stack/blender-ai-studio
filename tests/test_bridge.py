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

    def test_live_geometry(self):
        body = dict(op="box", name="Body", size=[1, 1, 1], at=[0, 0, 0], color="ABCDEF")
        ops = [body,
               dict(op="stretch", name="Body", size=[2, 1, .5], anchor="-Z"),
               dict(op="inset", name="Body", face="+Z", factor=.5),
               dict(op="extrude", name="Body", face="+Z", distance=1, taper=.8, duration=1.5),
               dict(op="bevel", name="Body", width=.05, segments=5)]
        task = dict(name="Live", interval=.5, steps=[dict(label="Test", ops=ops)])
        plan.validate(task)
        for index, props in [(1, dict(anchor="X")), (2, dict(factor=1)),
                             (3, dict(distance=-1)), (3, dict(taper=0)),
                             (3, dict(face="all")), (3, dict(duration=float("inf"))),
                             (3, dict(name="lost")), (4, dict(segments=True)),
                             (4, dict(segments=13)), (4, dict(width=0)),
                             (0, dict(op="sphere")), (0, dict(duration=.01))]:
            changed = copy.deepcopy(task)
            changed["steps"][0]["ops"][index].update(props)
            with self.subTest(index=index, props=props), self.assertRaises(ValueError):
                plan.validate(changed)

    def test_limits(self):
        for value in (True, -1, 0, 61, float("inf")):
            with self.assertRaises(ValueError):
                plan.validate(dict(self.demo, interval=value))
        for steps in ([], self.demo["steps"] * 10, self.demo["steps"][:1] * 2,
                      self.demo["steps"][1:]):
            with self.assertRaises(ValueError):
                plan.validate(dict(self.demo, steps=steps))
        large = b.ROOT / "large.json"
        large.write_bytes(json.dumps(self.demo).encode())
        with patch.object(plan, "MAX_BYTES", large.stat().st_size - 1), self.assertRaises(ValueError):
            plan.read(large)

    def test_studio_workflow(self):
        ops = [dict(op="box", name="A", at=[0, 0, 0], size=[2, 1, 1], color="EEEEEE"),
               dict(op="rotate", name="A", rot=[0, 0, 30]),
               dict(op="focus", name="A", direction=[2, -5, 1]),
               dict(op="preview", mode="rendered", strength=.4),
               dict(op="material", name="A", finish="metal", color="EAB479", roughness=.25),
               dict(op="tune", name="A", specular=.7, transmission=.1),
               dict(op="light", name="B", at=[3, 2, 4], target=[0, 0, 0], power=140, width=1),
               dict(op="relight", name="B", at=[1, 3, 2], target=[0, 0, 1], power=100, width=2)]
        task = dict(name="Project", interval=.3, steps=[dict(label="Test", ops=ops)])
        plan.validate(task)
        for index, props in [(1, dict(name="Z")), (2, dict(direction=[0, 0, 0])),
                             (3, dict(mode="gpu")), (3, dict(strength=-1)),
                             (4, dict(finish="script")), (4, dict(ior=.9)),
                             (4, dict(roughness=True)), (5, dict(transmission=2)),
                             (5, dict(node="untrusted")), (7, dict(name="A")), (7, dict(power=-5))]:
            changed = copy.deepcopy(task)
            changed["steps"][0]["ops"][index].update(props)
            with self.subTest(index=index, props=props), self.assertRaises(ValueError):
                plan.validate(changed)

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

    def test_profiles(self):
        legacy = b.ROOT / "EVEING" / "BlenderAIStudio"
        self.assertEqual(b.profile_root("5.3", b.ROOT), legacy / "5.3")
        self.assertEqual(b.profile_root("4.5", b.ROOT), legacy / "4.5")
        for version in ("4.5", "5.3"):
            binary = b.ROOT / version / "blender.exe"
            python = binary.parent / version / "python/bin/python.exe"
            python.parent.mkdir(parents=True)
            python.touch()
            self.assertEqual(b.binary_version(binary), version)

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
