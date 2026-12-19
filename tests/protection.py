# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Real mid-extrusion handoff and editing safety on a never-activated desktop."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile

import sandbox

test = sandbox.setup("guard-")
sys.stdout = sys.stderr = (test / "result.log").open("w", encoding="utf-8", buffering=1)
binary = os.environ["BAS_BLENDER"]
with ZipFile(sys.argv[2]) as archive:
    archive.extractall(test / "addons")
sys.path.insert(0, str(test / "addons"))
from blender_ai_studio import bridge as b
b.ROOT = b.profile_root(b.binary_version(binary))
original = subprocess.Popen


def instrument(args, **kwargs):
    if "--background" in args:
        return original(args, **kwargs)
    kwargs["env"]["TEST_DIR"] = str(test)
    return original([args[0], "--enable-event-simulate", "-p", "10", "10", "1430", "930",
                     *args[1:], "-P", str(Path(__file__).with_name("inspect_protection.py").resolve())],
                    **kwargs)


def wait(label, check, timeout=90):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        s = b.status()
        if s["error"] or (test / "failed").exists():
            raise RuntimeError(s["error"] or "probe failed")
        if check(s):
            print("PASS", label, s["phase"], s["step"], s["live"])
            return s
        time.sleep(.05)
    raise TimeoutError(label)


def signal(action):
    (test / action).touch()
    return wait(action, lambda s: (test / (action + ".ok")).exists())


def run():
    subprocess.Popen = instrument
    task = dict(name="Shield", interval=.4, steps=[
        dict(label="Base", ops=[
            dict(op="view", at=[3, -6, 4], target=[0, 0, 1]),
            dict(op="box", name="Body", at=[0, 0, .25], size=[1, 1, .5], color="A7C6C9"),
            dict(op="light", name="Key", at=[1, 2, 3], target=[0, 0, 0], power=170, width=3),
            dict(op="camera", name="Lens", at=[2, -5, 4], target=[0, 0, 1], lens=55)]),
        dict(label="Model", ops=[
            dict(op="stretch", name="Body", size=[3, 2, .5], anchor="-Z", duration=2),
            dict(op="inset", name="Body", face="+Z", factor=.8, duration=1.5),
            dict(op="extrude", name="Body", face="+Z", distance=2, taper=.72, duration=6),
            dict(op="bevel", name="Body", width=.1, duration=2)]),
        dict(label="Finish", ops=[dict(op="rotate", name="Body", rot=[0, 0, 35], duration=5)])])
    b.command("new", binary, task=task)
    start = wait("guard", lambda s: s["step"] == 1 and s["writer"]["protected"])
    signal("navigate")
    signal("follow")
    wait("work continues", lambda s: (s["live"] or {}).get("op") == "extrude" and
         .25 < s["live"]["fraction"] < .85)
    b.command("pause")
    paused = wait("pause", lambda s: s["phase"] == "paused")
    assert paused["live"]["op"] == "extrude"
    signal("probe")
    assert b.status()["live"] == paused["live"]
    b.command("back", binary)
    back = wait("back", lambda s: s["phase"] == "paused" and s["writer"]["mode"] == "back")
    assert back["live"] == paused["live"] and back["latest"] == start["latest"]
    assert not back["writer"]["protected"]
    b.command("front", binary)
    front = wait("return", lambda s: s["phase"] == "paused" and s["writer"]["mode"] == "front")
    assert front["writer"]["protected"] and front["live"] == back["live"]
    signal("compare")
    signal("zh")
    b.command("watch", binary)
    wait("viewer", lambda s: s["viewer"] and s["viewer"]["ready"] and s["viewer"]["protected"])
    signal("viewer-zh")
    signal("en")
    signal("viewer-en")
    signal("viewer-take")
    assert b.status()["viewer"] is None and b.status()["writer"]["protected"]
    b.command("resume")
    saved = wait("same mesh", lambda s: s["step"] == 2 and (s["live"] or {}).get("op") == "rotate")
    signal("take")
    stopped = wait("detached", lambda s: not s["writer"])
    assert stopped["paused"] and stopped["step"] == 2 and stopped["latest"] == saved["latest"]
    with b.transaction() as s:
        assert b.sha(b.snapshot(s)) == s["versions"][-1]
        assert len(list(b.folder(s).glob("edits/*/checkpoint.blend"))) == 2
    b.command("recover", binary, mode="back")
    done = wait("recover", lambda s: s["phase"] == "done" and not s["writer"])
    assert done["objects"] == 3 and done["step"] == 3
    print("PASS protection and handoff")


try:
    run()
except Exception:
    traceback.print_exc()
    sys.exit(1)
