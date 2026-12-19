# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Contain the test process and its own descendants, never search a process list."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import os
import sys
import tempfile
import desktop


def setup(prefix):
    desktop.check()
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = w.HANDLE
    job = w.HANDLE(kernel.CreateJobObjectW(None, None))
    limits = c.create_string_buffer(144)  # x64 JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    w.DWORD.from_buffer(limits, 16).value = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (job and kernel.SetInformationJobObject(job, 9, limits, len(limits))
            and kernel.AssignProcessToJobObject(job, w.HANDLE(-1))):
        raise c.WinError(c.get_last_error())
    root = Path("work").resolve()
    root.mkdir(exist_ok=True)
    test = Path(tempfile.mkdtemp(prefix=prefix, dir=root))
    os.environ["LOCALAPPDATA"] = str(test)
    os.environ["BAS_BLENDER"] = str(Path(sys.argv[1]).resolve())
    return test
