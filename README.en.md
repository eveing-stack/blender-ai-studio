# Blender AI Studio

**V0.3.0 · Windows x64 · Steam Blender 5.3.1 / Blender 4.5.3 LTS**

[**Download add-on v0.3.0**](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.0/BlenderAIStudio-0.3.0.zip) · [Offline guides and examples](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.0/BlenderAIStudio-0.3.0-guide.zip) · [Source and CLI](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.0/BlenderAIStudio-0.3.0-source.zip) · [Changelog](CHANGELOG.md)

[English walkthrough](docs/tutorial.en.md) · [简体中文](README.md) · [External project](examples/studio-radio.json) · [Tests](TESTING.md) · [Build](PACKAGING.md) · [Contributing](CONTRIBUTING.md)

© 2026 EVEING · Author and maintainer [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](LICENSE)

Inspect a mesh as its faces move, follow live material node edits and watch the lighting develop. Continue in a separate background process or open the latest completed checkpoint in a viewer. The panel and command line share a local mailbox. They require no network service or paid API.

![Final viewport of the external Cove R1 project in Steam Blender](docs/images/final.png)

**Upgrading from 0.2**  Read the [migration notes](CHANGELOG.md) and try the [vessel](examples/surfaces.json). The 200-object limit has been lifted. See the [surface guide](docs/surfaces.en.md) for the new operations.

## Getting started

1. Download **BlenderAIStudio-0.3.0.zip** from [Releases](https://github.com/eveing-stack/blender-ai-studio/releases/tag/v0.3.0) and keep it compressed for installation. Extract the guide or source ZIP separately. GitHub’s automatic source archives are for [building from source](PACKAGING.md).
2. In the target Blender version, choose **Edit → Preferences → Add-ons → menu → Install from Disk**. Select the add-on ZIP, enable **Blender AI Studio** and save preferences. Stop managed workers before upgrading. Existing render processes can stay open.
3. Open a new Blender window. In the 3D View press **N → AI Studio**. Choose **Follow Blender**, **简体中文** or **English**. Start with **Try live modeling (demo)** or **Load JSON project** and the [radio plan](examples/studio-radio.json).
4. Orbit with the middle mouse button, pan with Shift and middle mouse, and zoom with the wheel. Moving the view suspends automatic framing. **Resume following** returns to the current shot. **Take over editing** pauses the writer and verifies an independent editable copy.
5. Before removing the add-on, stop the writer and close its viewer. Disable and remove it in Preferences. Disabling a panel leaves independent workers and saved files intact.

## Drive a real project from Codex

In a new conversation, ask for foreground modeling with the Blender AI Studio add-on and provide the path to `studio.ps1` in your source folder. The controller needs a project submitted through the bridge. Independent Python scripts have their own lifecycle. See [the walkthrough](docs/tutorial.en.md).

> Use the installed Steam version of Blender AI Studio V0.3.0. Check status first. Write a new JSON plan for my project, including blockout, details, material nodes, three-point lighting and a final shot. Validate it before starting in the foreground. Respect any unfinished job and bind subsequent commands to the new job ID. Leave other Blender projects and renders alone.

In PowerShell from the source root, use the default Steam library or set `$env:BAS_BLENDER` to a trusted `blender.exe`. The local script uses Blender's bundled Python. File arguments are relative to the source root.

```powershell
.\studio.ps1 status
.\studio.ps1 validate .\examples\studio-radio.json
.\studio.ps1 new .\examples\studio-radio.json --mode front
$s = .\studio.ps1 status | ConvertFrom-Json
.\studio.ps1 --job $s.id pause
.\studio.ps1 status
```

The [walkthrough](docs/tutorial.en.md) also shows direct Python invocation. Codex writes the plan and issues commands. The add-on has no access to chat. A successful exit acknowledges the request. Read `status` until the expected change appears. Invalid requests return exit code 2.

| Intent | Command | Verify |
|---|---|---|
| Continue in background | `back`, then `resume` if paused | Ready background writer or completed project |
| Bring back the live window | `front` | Ready foreground writer |
| Check the latest save | `watch` | `viewer.ready` and `viewer.step` |
| Refresh or close viewer | `refresh` or `close` | New viewer step or empty viewer |
| Pause or resume | `pause` or `resume` | `phase` and `live` |
| Stop and retain versions | `stop` | Empty writer |
| Recover | `recover --mode front` | Writer restarts at the last committed step |
| Redo work after version 4 | `recover --version 4 --mode back` | Stop the writer and close the viewer first |

## Plan reference

Use UTF-8 JSON up to 128 MiB. Top-level fields are `name`, `interval` (0.25–60 seconds between saved steps) and `steps`. Each nonempty plan contains steps with a `label` and one or more `ops`. Object, step and operation counts have no separate cap. Each surface allows up to one million sampled points. Use unique names and save checkpoints per assembly. Memory, storage and viewport performance constrain large projects. Names accept 1–32 word characters, spaces, dots, hyphens or middle dots, up to 60 UTF-8 bytes.

Every action has `op` and, except for `view` and `preview`, a `name`. Optional `duration` controls nominal foreground motion from 0.12 to 15 seconds, except for `preview` and `assign`. Node setup, connections and inline box bevels take additional time. Slow viewports can extend the duration. Brackets mark optional fields.

| Operation | Parameters | Effect |
|---|---|---|
| `group` | `at [rot parent collection]` | Create an assembly transform |
| `grid` | `at color rows [cyclic cap flip smooth subdivisions uv]` | Sweep equal length profiles with optional cubic interpolation |
| `loft`, `lathe` | `at color` and `sections` or `profile` | Loft ellipses or revolve a profile with optional `segments cap flip subdivisions` |
| `tube` | `at color path radius [bezier cyclic resolution]` | Extend an editable polyline or Bézier path |
| `mesh` | `at color vertices faces [smooth uv]` | Build arbitrary topology in face order |
| `wall` | `thickness [offset even]` | Gradually thicken a mesh shell |
| `box`, `cylinder`, `sphere`, `torus` | `at size color [rot]` | Extrude a base or sweep a profile. A box allows `bevel` up to half the shortest edge |
| `stretch` | `size [anchor]` | Resize the local bounding box with an optional fixed side |
| `extrude` | `face distance [taper]` | Extrude along a local normal by 0.001–100 and scale the end by 0.1–3 |
| `inset` | `face factor` | Retain 0.05–0.98 of the original edge length |
| `bevel` | `width [segments angle clamp weighted]` | Animate a bevel modifier, width 0.000001–10 and 1–12 segments. Overlap clamping defaults to on |
| `move`, `rotate` | `at [rot]`, `rot` | Move or rotate existing geometry |
| `paint` | `color` | Replace the surface with a basic color |
| `preview` | `mode [strength]` | Choose `solid` or `rendered`. Rendered mode uses Cycles CPU with environment strength 0–3 |
| `material` | `finish color` plus optional parameters | Choose `metal`, `plastic` or `glass`. Build and link RGB, roughness, Principled BSDF and output nodes |
| `tune`, `assign` | Color or physical parameters, `source` | Tune or share a node material. Shared objects update together |
| `light`, `relight` | `at target power width [color]` | Create or adjust an area light, 0–5000 W and width 0.01–50 |
| `view`, `focus` | `at target`, `[direction] [distance]` | Frame a shot or an object's bounds. Add `duration` for smooth view changes after the first shot |
| `camera` | `at target lens [ortho]` | Create a 10–500 mm scene camera. The last one becomes active |

Vectors have three components. `at`, `target` and `direction` use −100 through 100. Each `size` component is 0.001–100. Cylinders run along local Z and the third torus dimension scales the tube height. `rot` is XYZ Euler rotation in degrees, ±360. Signed local axes `+X`, `-X`, `+Y`, `-Y`, `+Z` and `-Z` specify `face` or `anchor`. Extrude and inset require a unique flat box end or a cylinder cap. Colors are six-digit sRGB hex without a hash. `roughness`, `metallic`, `specular` and `transmission` range from 0 to 1. `ior` ranges from 1 to 3. Validation checks syntax and references. Blender checks actual geometry during execution.

Use `rot`, `parent` and `collection` on custom geometry. Loft sections use [cx, cy, z, rx, ry] and lathe profiles use [z, radius]. Both radii must be positive. Grid and mesh UVs use a pair per vertex. Use 1–64 subdivisions and 3–8192 segments for profiles. See the [ceramic vessel example](examples/surfaces.json).

A material can specify additional `targets`, `coat`, `coat_roughness`, `glow`, `emission` and a procedural `grain` with scale, depth, strength, low and high roughness. A `texture` embeds width, height and raw bottom-up sRGB8 pixels as Base64 in `rgb`. New lights support `shape` and `height`. A camera accepts `ortho` for orthographic width.

## Scope and storage

Each Windows account and Blender major/minor version has an independent current job with one writer and one viewer. Mode changes launch another process, verify saved data and reconstruct only the unfinished step. The foreground pauses within an action. The background commits whole steps. Recovery, explicit stops and editing handoffs return to complete checkpoints. A viewer can only load committed files.

Data lives under `%LOCALAPPDATA%\EVEING\BlenderAIStudio\<version>`. Older shared jobs remain in place. Each `jobs\<id>` contains a plan, versions, sessions and any editing copies. New jobs replace the current index. Rollbacks can leave multiple files with the same step number. Follow `latest` and manage disk space manually.

Protection filters common inputs in managed windows. Direct Python writes, other add-ons and low-level changes can bypass it. Detected edits detach the session. Save edits separately before recovering. Manual changes are never merged automatically.

The local bridge trusts the current account and its private directory. File locks, random tokens and process identity constrain writes. Plans cannot supply Python, arbitrary output paths or remote commands. Keep tokens, logs and working folders private.

Existing scripts, arbitrary .blend files and renders cannot join a managed task in place. Workers use isolated settings, offline mode, disabled auto-execution and low priority. The background writer uses one thread. For Cycles CPU previews, each foreground writer or viewer uses two threads on systems with at least 16 logical processors, otherwise one. GUI drawing still uses graphics resources. GPU quotas, render queues and partial version merges are outside this release.

[Copyright](COPYRIGHT.md) · [Third-party notices](THIRD_PARTY.md)
