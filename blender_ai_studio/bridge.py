# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Single-user Windows mailbox. No server, shell commands or PID-based termination."""
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import secrets
import subprocess
import time
from contextlib import contextmanager

from . import plan

def profile_root(version, base=None):
    # V0.1 used one shared directory, including possible newer .blend files.
    root = Path(base or os.environ["LOCALAPPDATA"]) / "EVEING" / "BlenderAIStudio"
    return root / version


def binary_version(binary):
    candidates = [p.name for p in Path(binary).parent.glob("[0-9]*.[0-9]*")
                  if (p / "python" / "bin" / "python.exe").is_file()]
    if len(candidates) != 1:
        raise ValueError("无法确定 Blender 版本，请指定含单一版本资源目录的 blender.exe")
    return candidates[0]


ROOT = profile_root("4.5")
HERE = Path(__file__).resolve().parent
ROLES = ("writer", "viewer")
MODES = ("front", "back")


def log(s, message):
    s["events"] = (s["events"] + [time.strftime("%H:%M:%S ") + message])[-40:]


def acquire(name, wait=0):
    f = (ROOT / (name + ".lock")).open("a+b")
    end = time.monotonic() + wait
    while True:
        try:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            return f
        except OSError:
            if time.monotonic() >= end:
                f.close()
                return None
            time.sleep(.01)


def live(role):
    f = acquire(role)
    if not f:
        return True
    f.close()
    return False


@contextmanager
def transaction(wait=3):
    ROOT.mkdir(parents=True, exist_ok=True)
    lock = acquire("control", wait)
    if not lock:
        raise TimeoutError("控制端忙，请重试")
    with lock:
        path = ROOT / "state.json"
        content = path.read_text("utf-8") if path.exists() else "{}"
        s = json.loads(content)
        for role in ROLES:
            p = s.get(role)
            if p and not live(role) and (p["ready"] or time.time() - p["beat"] > 30):
                s[role] = None
                if role == "writer":
                    s["error"] = "制作中断，请从存档恢复"
                    log(s, s["error"])
                else:
                    log(s, "观察窗口已离线")
        yield s
        updated = json.dumps(s, ensure_ascii=False)
        if content != updated:
            tmp = path.with_suffix(".tmp")
            with tmp.open("w", encoding="utf-8") as out:
                out.write(updated)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, path)


def folder(s):
    key = s["id"]
    if len(key) != 16 or any(c not in "0123456789abcdef" for c in key):
        raise ValueError("无效任务编号")
    return ROOT / "jobs" / key


def snapshot(s, step=None):
    n = len(s["versions"]) if step is None else step
    if not 1 <= n <= len(s["versions"]):
        raise ValueError("此版本尚未保存")
    digest = s["versions"][n - 1]
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("无效版本编号")
    return folder(s) / f"v{n:03d}-{digest[:12]}.blend"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_plan(s):
    if "plan_sha" not in s:  # Existing v0.2 jobs store the entire plan inline.
        return plan.validate(s["plan"])
    path = folder(s) / "plan.json"
    with path.open("rb") as stream:
        data = stream.read(plan.MAX_BYTES + 1)
    if len(data) > plan.MAX_BYTES or hashlib.sha256(data).hexdigest() != s["plan_sha"]:
        raise ValueError("任务定义已改动，已脱离控制")
    return plan.validate(json.loads(data))


def status(wait=3):
    with transaction(wait) as s:
        if not s:
            return {"phase": "idle"}
        n = len(s["versions"])
        p = s["writer"]
        steps = s["plan"]["steps"]
        if s["error"]:
            phase = "error"
        elif p and not p["ready"]:
            phase = "starting"
        elif p and p["stop"]:
            phase = "stopping"
        elif p and p["mode"] != s["target"]:
            phase = "switching"
        elif n == len(steps):
            phase = "done"
        elif not p:
            phase = "stopped"
        elif s["paused"]:
            phase = "paused" if p["paused"] else "pausing"
        else:
            phase = "running"
        info = dict(phase=phase, id=s["id"], name=s["plan"]["name"], step=n, total=len(steps),
                    label=steps[n-1]["label"] if n else "", objects=s["objects"],
                    latest=str(snapshot(s)) if n else "", error=s["error"], events=s["events"],
                    active_label=steps[n]["label"] if n < len(steps) and p else "",
                    target=s["target"], paused=s["paused"], live=p.get("live") if p else None)
        for role in ROLES:
            proc = s[role]
            info[role] = None
            if proc:
                info[role] = {k: proc[k] for k in ("mode", "pid", "ready", "step", "stop")}
                info[role]["protected"] = proc.get("protected", False)
                info[role]["responsive"] = proc["ready"] and time.time() - proc["beat"] < 6
        return info


def isolated_env(base):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("BLENDER_", "BAS_", "PYTHON"))}
    for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "USERPROFILE", "XDG_CACHE_HOME",
                "BLENDER_USER_CONFIG", "BLENDER_USER_SCRIPTS", "BLENDER_USER_DATAFILES",
                "BLENDER_USER_EXTENSIONS", "BLENDER_USER_RESOURCES"):
        sub = base / key
        sub.mkdir(parents=True, exist_ok=True)
        env[key] = str(sub)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def preview_threads():
    return 2 if (os.cpu_count() or 1) >= 16 else 1


def spawn(s, role, mode, binary):
    exe = Path(binary or "")
    if exe.name.lower() != "blender.exe" or not exe.is_absolute() or not exe.is_file():
        raise ValueError("需要指定 blender.exe 的完整路径")
    token = secrets.token_hex(16)
    base = folder(s) / "sessions" / token[:12]
    base.mkdir(parents=True)
    env = isolated_env(base)
    env.update(BAS_TOKEN=token, BAS_ROOT=str(ROOT), BAS_ROLE=role)
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
    args = [str(exe)]
    if mode == "back":
        args.append("--background")
    threads = 1 if mode == "back" else preview_threads()
    args += ["--factory-startup", "--disable-autoexec", "--offline-mode", "-t", str(threads),
             "--python-exit-code", "1", "--python", str(HERE / "boot.py")]
    with (base / "blender.log").open("wb") as out:
        proc = subprocess.Popen(args, cwd=base, env=env, creationflags=flags,
                                stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
    s[role] = dict(mode=mode, pid=proc.pid, token=token, beat=time.time(), ready=False,
                   stop=False, refresh=False, step=0, paused=False)
    log(s, {"back": "启动后台", "front": "启动前台", "view": "打开观察副本"}[mode])


def owned(s, role, token):
    p = s.get(role)
    return p and p["pid"] == os.getpid() and secrets.compare_digest(p["token"], token)


def command(action, binary=None, *, task=None, mode="front", version=None, job=None):
    if mode not in MODES:
        raise ValueError("模式无效")
    if action == "new":
        plan.validate(task)
        payload = json.dumps(task, separators=(",", ":"), ensure_ascii=False).encode()
        plan.require(len(payload) <= plan.MAX_BYTES, "JSON 超过 128 MiB")
        summary = dict(name=task["name"], steps=[dict(label=x["label"]) for x in task["steps"]])
    with transaction() as s:
        if job is not None and s.get("id") != job:
            raise ValueError("当前任务已变化")
        if action == "new":
            if any(s.get(r) or live(r) for r in ROLES):
                raise ValueError("请先停止制作并关闭观察")
            s.clear()
            s.update(id=secrets.token_hex(8), plan=summary, plan_sha=hashlib.sha256(payload).hexdigest(),
                     versions=[], objects=0,
                     events=[], writer=None, viewer=None, error="", paused=False, target=mode)
            folder(s).mkdir(parents=True)
            (folder(s) / "plan.json").write_bytes(payload)
            spawn(s, "writer", mode, binary)
            return s["id"]
        if not s:
            raise ValueError("请先新建任务")
        p, v = s["writer"], s["viewer"]
        if action == "stop":
            if p:
                p["stop"] = True
        elif action == "close":
            if v:
                v["stop"] = True
        elif action == "watch":
            snapshot(s)
            if v:
                v["refresh"] = True
            else:
                spawn(s, "viewer", "view", binary)
        elif action == "refresh":
            if not v or v["stop"]:
                raise ValueError("请先打开观察窗口")
            v["refresh"] = True
        elif action in ("pause", "resume"):
            if not p or p["stop"] or len(s["versions"]) == len(s["plan"]["steps"]):
                raise ValueError("当前没有可暂停或继续的制作")
            s["paused"] = action == "pause"
        elif action in MODES or action == "recover":
            if p and (action == "recover" or p["stop"]):
                raise ValueError("制作实例仍在运行")
            if s["error"] and action != "recover":
                raise ValueError("请明确选择恢复存档")
            if action == "recover":
                if version is not None:
                    snapshot(s, version)
                    if v:
                        raise ValueError("回退前请先关闭观察窗口")
                    s["versions"] = s["versions"][:version]
                    s["objects"] = None
                    log(s, f"恢复到版本 {version}")
                s["error"] = ""
                s["paused"] = False
            s["target"] = mode if action == "recover" else action
            if not p:
                if live("writer"):
                    raise ValueError("制作锁尚未释放")
                spawn(s, "writer", s["target"], binary)
        else:
            raise ValueError("未知指令")
