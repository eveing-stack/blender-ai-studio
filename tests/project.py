# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run an external JSON via the packaged CLI on a disposable desktop."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from unittest.mock import patch
from zipfile import ZipFile

import sandbox

test = sandbox.setup("project-")
sys.stdout = sys.stderr = (test / "result.log").open("w", encoding="utf-8", buffering=1)
binary, archive = sys.argv[1:3]
planfile = Path(sys.argv[3]).resolve()
with ZipFile(archive) as zipfile:
    zipfile.extractall(test / "addons")
sys.path.insert(0, str(test / "addons"))
from blender_ai_studio import bridge, __main__

capture = "1" if "--capture" in sys.argv else "0"
original = subprocess.Popen
children = []


def record(args, **kwargs):
    kwargs["env"].update(TEST_DIR=str(test), CAPTURE=capture)
    proc = original([args[0], "-p", "30", "30", "1600", "1000", *args[1:],
                     "-P", str(Path(__file__).with_name("inspect_project.py").resolve())], **kwargs)
    children.append(proc)
    return proc


try:
    with patch.object(subprocess, "Popen", record), patch.object(
            sys, "argv", ["blender_ai_studio", "--blender", binary, "new", str(planfile)]), redirect_stdout(StringIO()):
        __main__.main()
    end = time.monotonic() + 480
    n = -1
    while time.monotonic() < end:
        s = bridge.status()
        if s["error"] or children[0].poll() is not None:
            raise RuntimeError(s["error"] or "Window closed")
        if s["step"] != n:
            n = s["step"]
            print(n, s["label"], s["objects"], s["phase"])
        if (test / "done").exists() and s["phase"] == "done":
            break
        time.sleep(.2)
    else:
        raise TimeoutError(s["phase"])
    samples = [json.loads(x) for x in (test / "samples.jsonl").read_text("utf-8").splitlines()]
    print("SAMPLES", len(samples))
    for op in ("stretch", "extrude", "inset", "bevel", "rotate", "move", "material", "light", "relight"):
        assert len({frame["fraction"] for frame in samples if frame["op"] == op}) >= 2, op
    assert {row["links"] for row in samples if row["links"]} >= {1, 2, 3}
    assert any(row["shading"] == "RENDERED" for row in samples)
    assert any(0 < row["glass"] < 1 for row in samples)
    assert any(0 < row["metal"] < 1 for row in samples)
    assert s["writer"]["protected"] and s["objects"] == 52 and n == 27
    bridge.command("stop", job=s["id"])
    assert children[0].wait(timeout=35) == 0
    (test / "evidence.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), "utf-8")
    print("PASS project")
except BaseException:
    traceback.print_exc()
    sys.exit(1)
