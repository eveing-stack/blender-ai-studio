# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""End-to-end CLI using the unmodified add-on ZIP installed into a new profile."""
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

test = sandbox.setup("accept-")
sys.stdout = sys.stderr = (test / "result.log").open("w", encoding="utf-8", buffering=1)
sys.path.insert(0, str(Path.cwd()))
from blender_ai_studio import bridge as b

exe = os.environ["BAS_BLENDER"]
archive = Path(sys.argv[2]).resolve()
env = b.isolated_env(test / "profile")
env.update(BAS_BLENDER=exe, PYTHONUTF8="1")
installed = Path(env["BLENDER_USER_SCRIPTS"]) / "addons"
b.ROOT = b.profile_root(b.binary_version(exe), env["LOCALAPPDATA"])
b.HERE = installed / "blender_ai_studio"
flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
records = []


def blender(op, *extra):
    options = ["-p", "20", "20", "1120", "800"] if op == "uninstall" else ["-b", "--factory-startup"]
    if op == "language":
        options = ["-b"]
    with (test / f"{op}.log").open("wb") as out:
        subprocess.run([exe, *options, "--disable-autoexec", "--offline-mode", "-t", "1",
                        "--python-exit-code", "1", "-P", str(Path(__file__).with_name("addon.py").resolve()),
                        "--", op, *map(str, extra)], env=env, cwd=test, creationflags=flags,
                       stdout=out, stderr=subprocess.STDOUT, check=True, timeout=90)
    assert "OK " + op in (test / f"{op}.log").read_text(errors="replace")
    print("PASS", op)


def cli(*args, bad=False):
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "blender_ai_studio", *args],
                          env=env, cwd=installed, creationflags=flags,
                          capture_output=True, encoding="utf-8", timeout=15)
    if bad:
        assert proc.returncode == 2, proc
        print("DENIED", args[0], json.loads(proc.stderr)["error"])
        return
    assert proc.returncode == 0, proc
    return json.loads(proc.stdout)


def wait(label, check, seconds=120):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        s = b.status()
        if check(s):
            line = dict(event=label, phase=s["phase"], step=s["step"], objects=s["objects"],
                        writer=(s["writer"] or {}).get("mode"), observed=(s["viewer"] or {}).get("step"))
            print(json.dumps(line))
            records.append(line)
            return s
        if s["error"]:
            raise RuntimeError(s["error"])
        time.sleep(.12)
    raise TimeoutError(str(s))


def verify():
    names = []
    checks = []
    with b.transaction() as s:
        for i, step in enumerate(b.load_plan(s)["steps"], 1):
            names += [o["name"] for o in step["ops"] if o["op"] in (*b.plan.SHAPES, "light", "camera")]
            path = b.snapshot(s, i)
            assert b.sha(path) == s["versions"][i-1]
            checks.append((str(path), sorted(names), s["id"]))
    path = test / "checks.json"
    path.write_text(json.dumps(checks), "utf-8")
    blender("verify", path)


def relay():
    task = b.plan.read(b.HERE / "camera.json")
    task["interval"] = .95
    path = test / "demo.json"
    path.write_text(json.dumps(task), "utf-8")
    assert cli("validate", str(path))["steps"] == 15
    assert cli("status")["phase"] == "idle"
    cli("new", str(path))
    front = wait("front", lambda s: s["step"] >= 2)
    assert front["writer"]["mode"] == "front"
    cli("pause")
    paused = wait("pause", lambda s: s["phase"] == "paused")
    cli("new", bad=True)
    cli("recover", bad=True)
    cli("--job", "stale", "resume", bad=True)
    with b.transaction() as s:
        token = s["writer"]["token"]
        assert not b.owned(s, "writer", token)
        assert not b.owned(s, "writer", "wrong")
        assert b.acquire("writer") is None
    print("PASS peer PID and writer lock")
    cli("back")
    switched = wait("handoff", lambda s: s["phase"] == "paused" and s["writer"]["mode"] == "back")
    assert paused["step"] == switched["step"] and paused["objects"] == switched["objects"]
    assert paused["writer"]["pid"] != switched["writer"]["pid"]
    cli("back")
    assert cli("status")["writer"]["pid"] == switched["writer"]["pid"]
    cli("resume")
    wait("continued", lambda s: s["step"] > paused["step"])
    # First GPU initialization on a fresh Steam profile may outlast the entire demo.
    cli("pause")
    wait("before-watch", lambda s: s["phase"] == "paused")
    cli("watch")
    first = wait("observer", lambda s: s["viewer"] and s["viewer"]["ready"])
    cli("resume")
    wait("advanced", lambda s: s["step"] > first["step"])
    cli("refresh")
    latest = wait("refreshed", lambda s: s["viewer"]["step"] > first["viewer"]["step"])
    cli("close")
    more = wait("independent", lambda s: s["viewer"] is None and s["step"] > latest["step"])
    assert more["writer"]["pid"] == switched["writer"]["pid"]
    cli("pause")
    saved = wait("pause-back", lambda s: s["phase"] == "paused")
    cli("front")
    front = wait("return", lambda s: s["phase"] == "paused" and s["writer"]["mode"] == "front")
    assert saved["latest"] == front["latest"] and saved["objects"] == front["objects"]
    cli("resume")
    done = wait("complete", lambda s: s["phase"] == "done")
    assert done["step"] == 15 and done["objects"] == 51
    cli("stop")
    wait("closed", lambda s: not s["writer"])
    verify()


def interrupt():
    children = []
    original = subprocess.Popen

    def capture(*args, **kwargs):
        children.append(original(*args, **kwargs))
        return children[-1]

    task = b.plan.read(b.HERE / "camera.json")
    task["steps"] = task["steps"][:5]
    task["interval"] = .6
    with patch.object(subprocess, "Popen", capture):
        b.command("new", exe, mode="back", task=task)
    wait("started", lambda s: s["step"] >= 2)
    cli("pause")
    before = wait("before-loss", lambda s: s["phase"] == "paused")
    assert len(children) == 1 and before["writer"]["pid"] == children[0].pid
    children[0].kill()  # Only the exact child handle returned to this test.
    children[0].wait(timeout=10)
    wait("lost", lambda s: s["phase"] == "error")
    cli("back", bad=True)
    cli("recover", "--mode", "back")
    done = wait("recovered", lambda s: s["phase"] == "done" and not s["writer"])
    assert done["objects"] == 12
    with b.transaction() as s:
        assert str(b.snapshot(s, before["step"])) == before["latest"]
        assert len(s["versions"]) == 5
    Path(done["latest"]).write_bytes(b"INTENTIONALLY DAMAGED TEST CHECKPOINT")
    cli("recover", "--mode", "back")
    broken = wait("tamper-blocked", lambda s: s["phase"] == "error")
    assert "校验" in broken["error"]
    cli("recover", "--version", "4", "--mode", "back")
    again = wait("rollback", lambda s: s["phase"] == "done" and not s["writer"])
    assert again["objects"] == done["objects"]
    with b.transaction() as s:
        assert b.sha(b.snapshot(s)) == s["versions"][-1]


try:
    blender("install", archive)
    with ZipFile(archive) as z:
        for name in z.namelist():
            assert (installed / name).read_bytes() == z.read(name)
    print("PASS installed bytes")
    blender("language")
    blender("geometry")
    relay()
    interrupt()
    custom = b.plan.read(Path("examples/desk.json"))
    custom["interval"] = .25
    path = test / "desk.json"
    path.write_text(json.dumps(custom), "utf-8")
    cli("new", str(path), "--mode", "back")
    done = wait("custom", lambda s: s["phase"] == "done" and not s["writer"])
    assert done["step"] == 5 and done["objects"] == 6
    blender("desk", done["latest"])
    blender("uninstall")
    (test / "evidence.json").write_text(json.dumps(records, indent=2), "utf-8")
    print("PASS all")
except Exception:
    traceback.print_exc()
    sys.exit(1)
