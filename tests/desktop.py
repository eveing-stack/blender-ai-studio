# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run tests on a disposable, never activated Windows desktop."""
import ctypes as c
import os
import subprocess
import sys
import uuid
from ctypes import wintypes as w

u = c.WinDLL("user32", use_last_error=True)
k = c.WinDLL("kernel32", use_last_error=True)


def check():
    buf = c.create_unicode_buffer(256)
    u.GetThreadDesktop.restype = w.HANDLE
    desk = u.GetThreadDesktop(k.GetCurrentThreadId())
    if not u.GetUserObjectInformationW(w.HANDLE(desk), 2, buf, 512, c.byref(w.DWORD())):
        raise c.WinError(c.get_last_error())
    if buf.value != os.environ["TEST_DESKTOP"] or not buf.value.startswith("BAS_"):
        raise RuntimeError("Not on test desktop")
    print("Private desktop confirmed", flush=True)


def run():
    class Startup(c.Structure):
        _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR),
                    ("title", w.LPWSTR), ("fields", w.DWORD * 8),
                    ("show", w.WORD), ("reserved_size", w.WORD), ("handles", w.HANDLE * 4)]

    class Process(c.Structure):
        _fields_ = [("proc", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]

    name = "BAS_" + uuid.uuid4().hex
    u.CreateDesktopW.restype = w.HANDLE
    desktop = u.CreateDesktopW(name, None, None, 0, 0x1FF, None)
    if not desktop:
        raise c.WinError(c.get_last_error())
    os.environ["TEST_DESKTOP"] = name
    startup, proc = Startup(c.sizeof(Startup), None, name), Process()
    cmd = subprocess.list2cmdline([sys.executable, "-B", "-X", "utf8", *sys.argv[1:]])
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS
    if not k.CreateProcessW(sys.executable, c.create_unicode_buffer(cmd), None, None, False,
                            flags, None, None, c.byref(startup), c.byref(proc)):
        raise c.WinError(c.get_last_error())
    k.WaitForSingleObject(w.HANDLE(proc.proc), -1)
    code = w.DWORD()
    k.GetExitCodeProcess(w.HANDLE(proc.proc), c.byref(code))
    k.CloseHandle(w.HANDLE(proc.thread))
    k.CloseHandle(w.HANDLE(proc.proc))
    u.CloseDesktop(w.HANDLE(desktop))
    raise SystemExit(code.value)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run()
    else:
        check()
