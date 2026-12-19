# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

import os
from pathlib import Path
import shutil
import time
import traceback

import bpy

from . import bridge as b, guard, modeling, scene, studio


class Conflict(Exception):
    pass


class Session:
    def __init__(self, role, token):
        self.role, self.token = role, token
        self.view = role == "viewer"
        self.lease = None
        self.path = Path.cwd() / "working.blend"
        self.next_step = 0
        self.beat = 0
        self.baseline = None
        self.plan = None
        self.step = None
        self.last = None
        self.report = 0
        self.loaded = False
        self.mark()

    def check(self, full=False):
        names = None
        if not full and time.monotonic() < self.scan and len(self.objects) > 128:
            names = self.step.affected() if self.step else set()
        stamp, objects = self.stamp(names)
        expected = self.objects if names is None else {k: self.objects[k] for k in names if k in self.objects}
        if (bpy.context.mode != "OBJECT" or (bpy.data.is_dirty and not self.dirty)
                or self.baseline != stamp or objects != expected):
            raise Conflict("检测到手动编辑，已脱离控制")
        if names is None:
            self.scan = time.monotonic() + 1

    def stamp(self, names):
        *meta, objects = scene.signature(names)
        return (bpy.data.filepath, self.path.stat().st_mtime_ns if self.path.is_file() else None,
                meta), objects

    def mark(self, names=None):
        self.dirty = bpy.data.is_dirty
        self.baseline, changed = self.stamp(names)
        if names is None:
            self.objects = changed
            self.scan = time.monotonic() + 1
        else:
            self.objects.update(changed)

    def load(self, s, p):
        n = len(s["versions"])
        if n:
            shutil.copyfile(b.snapshot(s), self.path)
            if b.sha(self.path) != s["versions"][-1]:
                raise ValueError("版本校验失败，请恢复更早版本")
            guard.disable()
            bpy.ops.wm.open_mainfile(filepath=str(self.path), load_ui=False, use_scripts=False)
            data = bpy.context.scene
            if data.get("bas_step") != n or data.get("bas_job") != s["id"]:
                raise ValueError("存档与任务不一致")
        else:
            for obj in list(bpy.data.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
        if not bpy.app.background:
            studio.quality(self.view or s["paused"] or n == len(self.plan["steps"]))
        self.mark()
        self.loaded = True
        if not bpy.app.background:
            guard.enable()
            # open_mainfile temporarily clears context.window. Defer workspace writes.
            steps = self.plan["steps"][:n]
            if n:
                bpy.app.timers.register(lambda: scene.setup(steps), first_interval=.1)
            else:
                scene.setup(steps)
        p.update(step=n, refresh=False, ready=not p.get("cursor"), beat=time.time(),
                 protected=guard.active)
        if not self.view:
            s["objects"] = len(bpy.context.scene.objects)
        log_label = "观察副本" if self.view else ("后台" if bpy.app.background else "前台")
        b.log(s, f"{log_label}已连接 · {n}")

    def takeover(self, s, p):
        # Editable files and their verified backups never enter the version chain.
        if not self.view:
            s["paused"] = p["paused"] = True
            self.last = None
        try:
            folder = b.folder(s) / "edits" / b.secrets.token_hex(6)
            folder.mkdir(parents=True)
            path, backup = folder / "editable.blend", folder / "checkpoint.blend"
            saved = bpy.ops.wm.save_as_mainfile(filepath=str(path), check_existing=False,
                                                relative_remap=False, compress=False)
            if "FINISHED" not in saved or not path.stat().st_size:
                raise OSError("保存失败")
            shutil.copyfile(path, backup)
            if b.sha(path) != b.sha(backup):
                raise OSError("校验失败")
        except (OSError, RuntimeError):
            guard.request = False
            guard.warning = "接管存档失败，仍受保护"
            self.mark()
            b.log(s, guard.warning)
            return True
        guard.editing = True
        s[self.role] = None
        b.log(s, "已分离观察副本" if self.view else "已暂停并接管独立副本")
        return False

    def save(self, s, p):
        n = len(s["versions"]) + 1
        step = self.plan["steps"][n-1]
        data = bpy.context.scene
        data["bas_job"], data["bas_step"] = s["id"], n
        if n == len(self.plan["steps"]):
            studio.close_nodes()
            studio.quality(True)
        bpy.context.view_layer.update()
        result = bpy.ops.wm.save_as_mainfile(filepath=str(self.path), check_existing=False,
                                             relative_remap=False, compress=False)
        if "FINISHED" not in result:
            raise OSError("保存失败")
        digest = b.sha(self.path)
        s["versions"].append(digest)
        target = b.snapshot(s)
        tmp = target.with_suffix(".part")
        shutil.copyfile(self.path, tmp)
        if b.sha(tmp) != digest:
            raise OSError("副本校验失败")
        os.replace(tmp, target)
        self.mark()
        p.update(step=n, beat=time.time(), live=None)
        s["objects"] = len(data.objects)
        b.log(s, f"{n:02d}  " + step["label"])
        self.next_step = time.monotonic() + self.plan["interval"]

    def advance(self, s, p, now):
        if self.step is None:
            self.step = modeling.Step(self.plan["steps"][p["step"]])
        interval = .22 if bpy.context.scene.get("bas_preview") == "rendered" else .08
        elapsed = min(interval, now - self.last) if self.last is not None else 0
        self.last = now
        changed = set()
        while True:
            changed.update(self.step.affected())
            if self.step.advance(elapsed, finish=bpy.app.background):
                break
            if bpy.app.background and time.monotonic() - now < .15:
                continue
            bpy.context.view_layer.update()
            self.mark(changed)
            if not bpy.app.background:
                if now >= self.report or (p.get("live") or {}).get("index") != self.step.index+1:
                    p.update(live=self.step.info(), beat=time.time())
                    self.report = now + .12
                for area in scene.viewports():
                    area.tag_redraw()
            else:
                p.update(live=self.step.info(), beat=time.time())
            return
        bpy.context.view_layer.update()
        self.mark(changed)
        self.check(full=True)
        self.step = self.last = None
        self.report = 0
        self.save(s, p)

    def tick(self):
        if self.plan is None:
            with b.transaction(wait=0) as snapshot:
                if not b.owned(snapshot, self.role, self.token):
                    raise Conflict("实例身份已失效")
                self.definition = (snapshot["id"], snapshot.get("plan_sha"), snapshot["plan"])
            self.plan = b.load_plan(snapshot)
        with b.transaction(wait=0) as s:
            if not b.owned(s, self.role, self.token):
                raise Conflict("实例身份已失效")
            p = s[self.role]
            if not self.lease:
                self.lease = b.acquire(self.role)
                if not self.lease or (p["mode"] == "back") != bpy.app.background:
                    raise RuntimeError("身份或制作锁不匹配")
            if self.definition != (s["id"], s.get("plan_sha"), s["plan"]):
                raise Conflict("任务定义已改动，已脱离控制")
            self.check(full=bool(p["stop"] or p["refresh"] or p["mode"] != s["target"] or
                                 guard.request or p["paused"] != s["paused"]))
            if not bpy.app.background:
                scene.watch_view()
                if guard.request and p["ready"] and not p["stop"]:
                    return self.takeover(s, p)
            if p["stop"]:
                s[self.role] = None
                b.log(s, "已关闭观察" if self.view else "制作已停止")
                return False
            if not self.view and p["mode"] != s["target"]:
                b.spawn(s, self.role, s["target"], bpy.app.binary_path)
                if self.step:
                    s[self.role]["cursor"] = [self.step.index, self.step.fraction]
                elif p.get("cursor"):
                    s[self.role]["cursor"] = p["cursor"]
                self.lease.close()
                return False
            if not self.loaded or p["refresh"]:
                self.load(s, p)
                if p["step"] and not p.get("cursor"):
                    self.next_step = time.monotonic() + self.plan["interval"]
                if not bpy.app.background:
                    return True
            if p.get("cursor"):
                # Rebuild only the unfinished step on top of an immutable checkpoint.
                self.step = modeling.Step(self.plan["steps"][p["step"]], p.pop("cursor"))
                bpy.context.view_layer.update()
                self.mark()
                p.update(ready=True, live=self.step.info())
            now = time.monotonic()
            if now - self.beat > 1:
                p["beat"] = time.time()
                self.beat = now
            if not self.view:
                if s["paused"] != p["paused"]:
                    p["paused"] = s["paused"]
                    self.last = None
                    if not bpy.app.background:
                        studio.quality(p["paused"])
                        self.mark()
                    if self.step:
                        p["live"] = self.step.info()
                    b.log(s, "已暂停" if p["paused"] else "已继续")
                total = len(self.plan["steps"])
                if not p["paused"] and p["step"] < total and now >= self.next_step:
                    self.advance(s, p, now)
                if p["step"] == total and bpy.app.background:
                    s[self.role] = None
                    b.log(s, "后台制作完成")
                    return False
        return True

    def poll(self):
        quit_clean = True
        try:
            if self.tick():
                if self.last is not None and bpy.context.scene.get("bas_preview") == "rendered":
                    # Let the CPU preview resolve before the next material edit.
                    return .24
                return 1 / 30 if self.last is not None else .15
        except TimeoutError:
            return .05
        except Exception as exc:
            if not isinstance(exc, Conflict):
                traceback.print_exc()
            quit_clean = False
            message = str(exc) if isinstance(exc, (Conflict, ValueError)) else "操作失败，请检查实例日志"
            with b.transaction() as s:
                if b.owned(s, self.role, self.token):
                    s[self.role] = None
                    if not self.view:
                        s["error"] = message
                    b.log(s, ("观察 · " if self.view else "") + message)
        if self.lease:
            self.lease.close()
        if not bpy.app.background:
            scene.outline()
            guard.disable()
            if guard.editing:
                from . import ui
                ui.update()
            elif quit_clean:
                bpy.ops.wm.quit_blender()
            else:
                from . import ui
                ui.detached = message
                ui.update()
        return None


def start(role, token):
    if role not in b.ROLES:
        raise ValueError("未知角色")
    bpy.context.preferences.view.show_splash = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.use_auto_save_temporary_files = False
    session = Session(role, token)
    if bpy.app.background:
        while (delay := session.poll()) is not None:
            time.sleep(delay)
    else:
        from . import ui
        ui.role = role
        ui.register()
        guard.enable()
        bpy.app.timers.register(session.poll, first_interval=.25, persistent=True)
