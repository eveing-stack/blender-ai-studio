# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
from unittest.mock import patch
import os
import subprocess
import sys
import time
import traceback

import sandbox

test = sandbox.setup("gui-")
sys.stdout = sys.stderr = (test / "result.log").open("w", encoding="utf-8", buffering=1)
sys.path.insert(0, str(Path.cwd()))
from blender_ai_studio import bridge as b

original = subprocess.Popen
b.ROOT = b.profile_root(b.binary_version(sys.argv[1]))


def instrument(args, **kwargs):
    kwargs["env"]["TEST_DIR"] = str(test)
    size = ("1260", "850") if kwargs["env"]["BAS_ROLE"] == "viewer" else ("1430", "930")
    return original([*args[:1], "-p", "25", "25", *size, *args[1:],
                     "-P", str(Path(__file__).with_name("inspect_gui.py").resolve())], **kwargs)


def wait(check, seconds=120):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        s = b.status()
        if check(s):
            print(s["phase"], s["step"], s["objects"], s["events"][-1])
            return s
        if s["error"]:
            raise RuntimeError(s["error"])
        time.sleep(.2)
    raise TimeoutError(str(s))


def run():
    task = b.plan.read(b.HERE / "camera.json")
    task["interval"] = .5
    with patch.object(subprocess, "Popen", instrument):
        b.command("new", sys.argv[1], task=task)
        wait(lambda s: s["step"] >= 8)
        (test / "pause").touch()
        paused = wait(lambda s: s["phase"] == "paused")
        time.sleep(1.8)
        b.command("watch", sys.argv[1])
        wait(lambda s: s["viewer"] and s["viewer"]["ready"])
        time.sleep(3)
        assert b.status()["step"] == paused["step"]
        (test / "resume").touch()
        last = wait(lambda s: s["phase"] == "done")
        b.command("refresh")
        wait(lambda s: s["viewer"]["step"] == last["total"])
        wait(lambda s: (test / "viewer_done.png").exists(), seconds=35)
        b.command("close")
        wait(lambda s: not s["viewer"])
        b.command("stop")
        wait(lambda s: not s["writer"])
        (test / "pause").unlink()
        (test / "resume").unlink()
        task["interval"] = 2
        b.command("new", sys.argv[1], task=task)
        active = wait(lambda s: s["step"] == 2)
        before = b.sha(Path(active["latest"]))
        (test / "edit").touch()
        blocked = wait(lambda s: s["phase"] == "error")
        assert blocked["step"] == 2 and not blocked["writer"]
        time.sleep(1)
        assert before == b.sha(Path(b.status()["latest"]))
        assert "手动编辑" in b.status()["error"] and (test / "edit-kept").exists()
        print("PASS")


try:
    run()
except BaseException:
    traceback.print_exc()
    sys.exit(1)
