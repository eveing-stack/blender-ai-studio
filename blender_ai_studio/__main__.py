# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run from the package parent with python -m blender_ai_studio."""
import argparse
import json
import os
from pathlib import Path
import sys

from . import bridge, plan


def main():
    parser = argparse.ArgumentParser(description="Blender AI Studio · 本机任务控制")
    parser.add_argument("--blender", default=os.getenv("BAS_BLENDER"),
                        help="absolute path to blender.exe (or BAS_BLENDER)")
    parser.add_argument("--job", help="only control this current job ID")
    sub = parser.add_subparsers(dest="action", required=True)
    check = sub.add_parser("validate", help="check a plan without starting Blender")
    check.add_argument("plan", type=Path)
    for action in ("new", "recover"):
        op = sub.add_parser(action)
        op.add_argument("--mode", choices=bridge.MODES, default="front")
        if action == "new":
            op.add_argument("plan", type=Path, nargs="?", default=bridge.HERE / "camera.json")
        else:
            op.add_argument("--version", type=int, help="roll back to saved step")
    for action in ("front", "back", "watch", "refresh", "close", "pause", "resume", "stop", "status"):
        sub.add_parser(action)
    args = parser.parse_args()
    if args.action == "validate":
        task = plan.read(args.plan)
        print(json.dumps(dict(valid=True, name=task["name"], steps=len(task["steps"]),
                              operations=sum(len(step["ops"]) for step in task["steps"])),
                         ensure_ascii=False))
        return
    binary = args.blender or Path(sys.executable).parent.parent.parent.parent / "blender.exe"
    bridge.ROOT = bridge.profile_root(bridge.binary_version(binary))
    if args.action != "status":
        task = plan.read(args.plan) if args.action == "new" else None
        bridge.command(args.action, binary, task=task, mode=getattr(args, "mode", "front"),
                       version=getattr(args, "version", None), job=args.job)
    print(json.dumps(bridge.status(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
