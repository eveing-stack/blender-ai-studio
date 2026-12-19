# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build install and source ZIPs using explicit file lists. No publishing step."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from hashlib import sha256
import sys

BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
MOD = "blender_ai_studio"
NAME = "BlenderAIStudio-0.1.0"
PLUGIN = [f"{MOD}/{x}" for x in ("__init__.py", "__main__.py", "boot.py", "bridge.py",
                                 "plan.py", "scene.py", "worker.py", "ui.py", "camera.json")]
NOTICES = ["LICENSE", "COPYRIGHT.md", "THIRD_PARTY.md"]
SOURCE = PLUGIN + NOTICES + [
    ".gitignore", ".gitattributes", "README.md", "README.en.md", "CONTRIBUTING.md", "PACKAGING.md",
    "package.py", "TESTING.md", "examples/desk.json", "docs/tutorial.md", "docs/tutorial.en.md",
    "docs/images/start.png", "docs/images/writer_paused.png",
    "docs/images/viewer_done.png", "docs/images/writer_error.png",
    *["tests/" + name + ".py" for name in (
        "desktop", "sandbox", "addon", "accept", "gui", "inspect_gui", "test_bridge")],
]


def build(filename, entries):
    path = OUT / filename
    with ZipFile(path, "w") as z:
        for src, dest in sorted(entries.items()):
            data = (BASE / src).read_bytes()
            if not src.endswith(".png"):
                data.decode("utf-8")
            z.writestr(ZipInfo(dest, (2026, 1, 1, 0, 0, 0)), data, compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        assert z.testzip() is None
        assert set(z.namelist()) == set(entries.values())
        for src, dest in entries.items():
            assert z.read(dest) == (BASE / src).read_bytes()
    return sha256(path.read_bytes()).hexdigest() + "  " + filename


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    results = [build(NAME + ".zip",
                     {**{f: f for f in PLUGIN}, **{f: MOD + "/" + f for f in NOTICES}})]
    if "--plugin-only" not in sys.argv:
        results.append(build(NAME + "-source.zip", {f: "blender-ai-studio/" + f for f in SOURCE}))
        (OUT / "SHA256SUMS.txt").write_text("\n".join(results) + "\n", "utf-8")
    print(*results, sep="\n")
