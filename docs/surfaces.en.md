# Modeling precise surfaces in Blender AI Studio v0.3.1

[中文](surfaces.md) · [Walkthrough](tutorial.en.md) · [Ceramic vessel](../examples/surfaces.json) · [Plan reference](../README.en.md#plan-reference)

## Start with the vessel

Choose **Load JSON project** and open `examples/surfaces.json` from the extracted guide or source archive. Watch the body grow from the base, then follow the rim, handle and badge. Pause during the loft to inspect the intermediate mesh. To control the same example from the source folder in PowerShell, first check for an unfinished job.

```powershell
.\studio.ps1 status
.\studio.ps1 validate .\examples\surfaces.json
.\studio.ps1 new .\examples\surfaces.json --mode front
```

Use only one starting method. Once the project has started, use its ID to control it. Opening a completed file displays the result without recreating its construction history.

## Build a panel from measured sections

Align all reference views to the same height and ground plane. Sample centers, widths and depths along the height. Add sections near tight changes in curvature. Each row in a grid must have the same number of points in the same order. For a closed row, omit the duplicate endpoint and enable `cyclic`.

Run this one-time generator with Python **outside** Blender. It writes a JSON plan in a new file in the current folder. Only the resulting JSON is passed to the add-on.

```python
import json
from math import sin, cos, pi

rows = []
for j in range(65):
    z = j / 64
    r = .15 + .027 * sin(pi*z)
    angles = [(i/128-.5) * 1.8 for i in range(129)]
    rows.append([[r*sin(a), -.83*r*cos(a), .24*z] for a in angles])
ops = [
    dict(op="view", at=[.18,-.63,.26], target=[0,0,.12]),
    dict(op="grid", name="Panel", at=[0,0,0], color="CDD3DB", rows=rows, duration=6),
    dict(op="wall", name="Panel", thickness=.002, duration=1.5),
    dict(op="bevel", name="Panel", width=.00032, segments=4, duration=1.8),
]
plan = dict(name="Panel study", interval=.35, steps=[dict(label="Shell", ops=ops)])
with open("panel.json", "x", encoding="utf-8") as file:
    json.dump(plan, file, ensure_ascii=False)
```

Validate `panel.json` before starting the job. To change the shape, edit the section formula and save to a new file. Use meters, degrees, XYZ triples and six-digit sRGB colors without a leading hash. Group related operations in steps. Each finished step saves the entire scene.

## Choose an operation

| Operation | Required geometry | Useful options |
|---|---|---|
| `grid` | `rows` of XYZ points | `cyclic`, `cap`, `flip`, `smooth`, `subdivisions`, `uv` |
| `loft` | `sections` of [center X, center Y, Z, radius X, radius Y] | Positive radii, `segments` 3–8192, `subdivisions` 1–64, `cap`, `flip` |
| `lathe` | `profile` of [Z, radius] | Same sampling options as a loft |
| `tube` | `path` of XYZ control points and `radius` | `bezier`, `cyclic`, `resolution` 0–12 |
| `mesh` | `vertices` and zero-based `faces` in construction order | `uv` per vertex, `smooth` |
| `wall` | Existing mesh name and `thickness` | `offset`, `even` |

For each new surface supply a unique `name`, `at` and `color`. Set `collection`, `rot` and `parent` as needed. A parent must be a previously defined `group`. Child coordinates are relative to that group. Use `duration` of 0.12–15 seconds for a visible operation.

For shared finishes, use material `targets`. Optional fields include `coat`, `coat_roughness`, `glow`, `emission`, `texture` and `grain`. Texture RGB data is base64-encoded raw sRGB8 in bottom-to-top row order. The plan accepts data only. Leave Python, file paths and network requests out of it.

Each plan can contain up to 128 MiB of UTF-8 JSON. Each mesh can have up to one million samples. Validate individual sections before assembling a large model. Monitor disk space as checkpoints accumulate.

© 2026 EVEING · [GPL-3.0-or-later](../LICENSE)
