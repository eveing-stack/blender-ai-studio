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
NAME = "BlenderAIStudio-0.3.0"
PLUGIN = [f"{MOD}/{x}" for x in ("__init__.py", "__main__.py", "boot.py", "bridge.py",
                                 "plan.py", "surfaces.py", "scene.py", "modeling.py", "studio.py", "worker.py", "ui.py",
                                 "guard.py", "language.py", "camera.json", "lamp.json")]
NOTICES = ["LICENSE", "COPYRIGHT.md", "THIRD_PARTY.md"]
SOURCE = PLUGIN + NOTICES + [
    ".gitignore", ".gitattributes", "README.md", "README.en.md", "CONTRIBUTING.md", "PACKAGING.md", "CHANGELOG.md",
    "package.py", "studio.ps1", "TESTING.md", "examples/desk.json", "examples/studio-radio.json",
    "docs/tutorial.md", "docs/tutorial.en.md", "examples/surfaces.json",
    "docs/surfaces.md", "docs/surfaces.en.md",
    *["docs/images/" + name + ".png" for name in (
        "start", "english", "writer_paused", "viewer_done", "writer_error", "project", "lighting", "final")],
    *["tests/" + name + ".py" for name in (
        "desktop", "sandbox", "addon", "accept", "geometry", "gui", "inspect_gui", "test_bridge",
        "protection", "inspect_protection", "test_surfaces", "project", "inspect_project")],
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
