# Blender AI Studio

[**Download add-on**](https://github.com/0399199-stack/blender-ai-studio/raw/refs/heads/main/downloads/BlenderAIStudio-0.1.0.zip) · [**Illustrated guide**](docs/tutorial.en.md) · [中文](README.md) · [Example](examples/desk.json) · [Verification](TESTING.md) · [Contributing](CONTRIBUTING.md)

**Windows x64 · Blender 4.5 LTS · v0.1.0** · [GPL-3.0-or-later](LICENSE)

© 2026 EVEING · Author and maintainer [@0399199-stack](https://github.com/0399199-stack)

Watch a model take shape, hand off to a background Blender process, or inspect an independent copy of the latest completed step. Codex can prepare a bounded JSON plan and invoke the local CLI. The Chinese sidebar and CLI share one local task. The add-on requires no API key, paid service, network listener or external Python packages.

![Camera demo at step 15 in the independent observer](docs/images/viewer_done.png)

**New to Codex?** Copy the [first prompt in the guide](docs/tutorial.en.md#3-what-to-say-to-codex) into a Codex session on the same PC to check the current task before switching modes.

## Install and try the camera demo

1. In Blender 4.5, go to **Edit → Preferences → Add-ons → top-right menu → Install from Disk**. Pick [BlenderAIStudio-0.1.0.zip](https://github.com/0399199-stack/blender-ai-studio/raw/refs/heads/main/downloads/BlenderAIStudio-0.1.0.zip) without extracting it and enable **Blender AI Studio**. Keep the separate source archive for development. [Blender instructions](https://docs.blender.org/manual/en/4.5/editors/preferences/addons.html)
2. In a 3D View, press **N → AI Studio → 制作海盐相机**. A separate window builds a camera in 15 steps, waiting two seconds after each save. Orbit or zoom freely between scripted views. The original window is a controller. To use a different plan choose **载入 JSON 任务** and select [desk.json](examples/desk.json).
3. Click **暂停制作** to pause and wait for **已暂停**. Click **切换到后台** and then **继续制作** in the original panel. Choose **打开观察副本** after the first save. **刷新观察副本** reloads the latest committed step. The observer version and writer progress can differ. **关闭观察** closes the copy independently. **切换到前台** returns to a new foreground window.
4. Use **查看版本文件** to find snapshots. Copy a .blend into a separate working directory before editing it. The managed windows work on disposable copies. Save manual edits separately if the window detaches.
5. Before uninstalling, stop the writer and close the observer. Verify both are offline. Disable the add-on, expand its preferences entry and remove it. Disabling the controller does not stop existing workers or delete local projects.

## Local CLI for Codex

Open PowerShell at the extracted source root or the parent of the installed `blender_ai_studio` package. Use the same Windows account and local app data as the panel. The example uses Blender's bundled Python 3.11 and asks for a trusted executable. If building from source, run `& $py -B package.py` after setting the two variables.

```powershell
$env:BAS_BLENDER = (Resolve-Path (Read-Host 'Full path to blender.exe without quotes')).Path
$py = Join-Path (Split-Path $env:BAS_BLENDER) '4.5\python\bin\python.exe'
& $py -B -X utf8 -m blender_ai_studio status
& $py -B -X utf8 -m blender_ai_studio new --mode front
```

Skip the last line if the panel already started a task. Append one of the following commands to `& $py -B -X utf8 -m blender_ai_studio`. Codex translates requests into these explicit commands. The add-on does not listen for natural language.

| Intent | Command | Check |
|---|---|---|
| Start custom task | `new examples/desk.json --mode back` | New id, then step above zero |
| Switch mode | `front` or `back` | writer.mode and writer.ready, or a finished background job |
| Inspect | `watch` | viewer.ready, an existing viewer refreshes |
| Refresh or close viewer | `refresh` or `close` | viewer.step advances or viewer becomes null |
| Pause or resume | `pause` or `resume` | phase becomes paused or processing continues |
| Inspect progress | `status` | step, total, objects, latest, error, events |
| Stop writer only | `stop` | writer becomes null, checkpoints remain |
| Recover | `recover --mode back` | Restarts from the last commit with pause cleared |
| Roll back | `recover --version 4 --mode front` | Stop the writer and close the viewer first. Resume after step 4 |

Exit code 0 indicates command acceptance. Poll status for the actual result. Rejected commands return 2 and a JSON error on stderr. Check events and `sessions/*/blender.log` on failure. Bind mutations to the current job to avoid controlling a later one.

```powershell
$s = & $py -B -X utf8 -m blender_ai_studio status | ConvertFrom-Json
& $py -B -X utf8 -m blender_ai_studio --job $s.id pause
```

## Plan vocabulary

A UTF-8 JSON plan up to 256 KiB contains `name`, `interval` (0.25–60 seconds after a checkpoint), and 1–80 `steps`. Each step contains a `label` and 1–16 `ops`. A plan can create up to 200 objects. Each operation needs `op` and, except for `view`, a `name`. Names are unique on creation, 1–32 characters and up to 60 UTF-8 bytes. Use letters, numbers, spaces, underscores, periods, hyphens or middle dots.

| Operation | Additional fields |
|---|---|
| box, sphere, cylinder, torus | at, size, color, optional rot. A box can have bevel up to half the shortest edge |
| paint | color for a previous shape |
| move | at, optional rot for a previous shape |
| light | at, target, power (0–5000), width (0.01–50) for an area light |
| camera | at, target, lens (10–200 mm). Last camera becomes active |
| view | at, target. Sets the viewport and replays the latest plan view on reload |

Coordinates are XYZ arrays in the range −100 to 100, with at least 0.01 between eye and target. Size components are 0.001–100. Cylinders use local Z. The third torus size scales its cross section along Z. Rotation uses XYZ Euler degrees from −360 to 360. Use six sRGB hex digits without a leading hash. See the [camera plan](blender_ai_studio/camera.json).

## Boundaries and storage

- One current task per Windows profile, one writer and one independent observer. A background process cannot turn into a GUI in place. Switching starts a new managed process at a step boundary. Existing renders, external projects and arbitrary scripts cannot join this workflow.
- State resides under `%LOCALAPPDATA%\EVEING\BlenderAIStudio`. Each `jobs/<id>` contains the plan, snapshots and isolated sessions. Each successful step creates a snapshot before atomically replacing the state index. A crash may leave uncommitted files. Rollback resets the active history and redoes later steps. Use `latest` to locate the current file. A new job replaces the active index. Older files remain available for manual opening. Monitor disk space, as there is no automatic cleanup.
- Local file locks, random instance tokens and process IDs control ownership. No network listener, process scan or plan-supplied code or file paths. The Windows account, its local directory, the Blender executable and the installed code must be trusted. Keep state files, logs and working copies private.
- Pause, handoff and stop apply between steps. A missing startup lease can be reported after 30 seconds. A missing heartbeat after six seconds indicates a delayed response. A live lock prevents forced takeover. Manual edits are checked through Blender's dirty flag, mode, file identity and common object properties. Some low-level or third-party changes can escape detection. Recovery never merges manual edits.
- Managed processes use isolated settings, offline mode, disabled automatic scripts, below-normal priority and `-t 1`. GUI windows still use graphics resources. No GPU quota, render queue, per-object rollback, arbitrary Python execution or built-in AI model is included.

[Verification](TESTING.md) · [Packaging](PACKAGING.md) · [Copyright](COPYRIGHT.md) · [Third-party notices](THIRD_PARTY.md)
