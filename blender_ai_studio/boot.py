# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Entry point used only with --factory-startup in a new Blender process."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from blender_ai_studio import bridge

bridge.ROOT = Path(os.environ.pop("BAS_ROOT"))
from blender_ai_studio import worker

worker.start(os.environ.pop("BAS_ROLE"), os.environ.pop("BAS_TOKEN"))
