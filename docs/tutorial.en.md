# Watch a Blender project take shape

**v0.3.1** · [Add-on](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1.zip) · [Offline guides and examples](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-guide.zip) · [Source and CLI](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-source.zip) · [Upgrade notes](../CHANGELOG.md)

[Home](../README.en.md) · [中文图文教程](tutorial.md) · [Plan reference](../README.en.md#plan-reference) · [Tests](../TESTING.md)

## 1. Find the sidebar

If the add-on is enabled, start a **fresh instance** of Steam Blender 5.3. Move the pointer over the 3D Viewport, press **N** and select **AI Studio**. Existing instances keep their loaded Python code. Leave any ongoing render alone.

For first-time installation, choose **Edit → Preferences → Add-ons → menu → Install from Disk**. Select `BlenderAIStudio-0.3.1.zip`, enable **Blender AI Studio** and save preferences. Repeat in Blender 4.5 if needed. The source ZIP is for development.

Expand **AI Studio → About** and check for version **0.3.1**. Select **@eveing-stack** for the maintainer profile or **Project repository** for [eveing-stack/blender-ai-studio](https://github.com/eveing-stack/blender-ai-studio).

![The English About panel shows version 0.3.1, @eveing-stack and Project repository](images/english.png)

The language menu starts at **Follow Blender**. Choose **简体中文** or **English** to override it. The panel switches immediately. The writer and viewer for this Blender version follow on their next refresh. The choice persists across restarts. Return to **Follow Blender** to track the controller's UI language. A CLI-only launch uses the most recently recorded controller language, falling back to the instance language. Custom project names, object names and step labels retain the text in the plan.

## 2. Try the live workflow

Click **Try live modeling (demo)** to build the Sea Salt camera in a separate window. It has 15 saved steps. The host scene stays in its own window.

- Watch the camera body stretch. An orange outline marks the moving face during extrusion. Watch the bevel modifier widen, followed by the details on the lens, grip and controls.
- The live readout tracks the current object and action. **Saved** advances only when a complete step has been written and verified. Zero saves during the first operation is expected.
- Orbit with the middle mouse button, pan with Shift and middle mouse, and zoom with the wheel. Manual navigation pauses automatic framing while construction continues. Use **Resume following** to return to the current shot.
- Click **Pause** during an extrusion and orbit to inspect the intermediate mesh. **Resume** continues from that position. The background process computes each action directly and checks pause requests between instructions in long steps.

![Paused writer after changing the viewing angle](images/writer_paused.png)

## 3. Ask Codex to control this project

**With the add-on**, explicitly request Blender AI Studio and give Codex the absolute path to the source folder's `studio.ps1`. Check `status`, validate the plan, submit it using `new <plan> --mode front` and verify the job ID, a ready foreground writer and a changing `live` operation. Changing the mode of an existing project uses its current job ID. A controller showing no project has no managed job in its account and Blender version.

**With native Python**, request a new Blender instance using only bpy. For interactive work, launch `blender.exe --factory-startup --disable-autoexec --python build.py`. Return control from short `bpy.app.timers` callbacks after updating each small mesh section. For background execution, add `--background` before `--python`. Check `bpy.app.background` in the script, run the full loop in background mode and save explicitly. An external script must implement its own checkpoint and resume logic if you want to change modes. The add-on has no control over these processes.

> Use Steam Blender 5.3 and the local Blender AI Studio V0.3.1. Check the current job and preserve unfinished work. Write an independent JSON plan for a tabletop radio using examples/studio-radio.json as a reference. Show the blockout, grille, knobs and antenna, then plastic, metal and glass nodes. Add key, fill and rim lights in sequence and pull back to the complete product. Validate the plan before starting in the foreground. Keep viewing protection on. Bind all control commands to this job ID. Leave my other Blender instances and renders alone.

| Follow-up request | Command and expected result |
|---|---|
| Continue in the background | Send `back`, wait for a ready background writer and send `resume` if paused |
| Show me the latest save without interrupting work | After the first save, send `watch` and confirm `viewer.step` |
| Update the viewer | Send `refresh` and confirm the new saved step |
| Close the viewer only | Send `close` and check that `viewer` is empty |
| Bring back the live process | Send `front` and check `writer.ready` and `writer.mode` |
| Pause here or resume | Send `pause` or `resume` and check `phase` |
| What is happening now? | Read `live`, `step`, `total`, `latest` and `events` |
| Recover the last complete version | Check the error, then send `recover --mode front` |

Switching modes starts a new process. A normal handoff preserves the current operation and pause state. The new process verifies the latest complete file and reconstructs the unfinished step. Background processing skips intermediate samples and can finish before a viewer opens. The viewer displays committed saves only. Closing it leaves the writer running.

![Viewer with a completed checkpoint](images/viewer_done.png)

## 4. Run a project outside the add-on

See the [surface guide](surfaces.en.md) for a panel generator and operation reference. Load the [ceramic vessel](../examples/surfaces.json) to see the body loft, a revolved rim, a curved handle and a thickened badge. The orange working edge exists only during the operation. Custom surfaces use section data or an ordered list of faces. You can measure a prior model and create a new task from its profiles. The original modeling history cannot be inferred from a finished file.

Extract [studio-radio.json](../examples/studio-radio.json) from the source ZIP. Use **Load JSON project** to select it. This external file uses the same plan interface as any custom project, with 27 steps and 158 instructions. The result contains 48 meshes, three area lights and one camera.

![Physical material parameters and linked shader nodes in a real viewport](images/project.png)

1. Use `box` or `cylinder` to grow a solid from its base. Use `stretch`, `inset`, `extrude` and `bevel` to shape it. Assemble components with `move` and `rotate`. Spheres and tori are swept progressively.
2. Set `preview` to `rendered` for a Cycles CPU view. A `material` action builds the surface, adds RGB and Value nodes, connects them and changes physical parameters. Use `tune` to adjust reflections, transmission, metallic weight or roughness and `assign` to share the material.
3. Use `light` for each area light and `relight` to animate position, aim, size, color and power. Use `focus` to frame an object's bounds and `view` to compose a wider shot. Use `camera` to create the scene camera.
4. Moving previews trade some resolution for interactive CPU denoising. Pause, open a viewer or leave the finished shot still for native resolution with up to 32 samples. Orbiting and zooming restart sampling. GPU resources are still used for display. Choose `solid` for a geometry and base-color preview.

![Fill lighting with the viewport restored to full height](images/lighting.png)

In this Steam run the viewport below was captured about 18 seconds after the last save.

![Refined product view showing the tuning scale and speaker grille](images/final.png)

If you have a one-shot script, ask Codex to translate the supported work into a plan first. There is no historical reconstruction of edits from an arbitrary script, open .blend file, animation or render. Use a separate editing copy for sculpting, simulations or custom node graphs outside the operation set.

## 5. Run local commands

In PowerShell from the extracted source root, check for an active project first. `validate` does not launch Blender.

```powershell
.\studio.ps1 status
.\studio.ps1 validate .\examples\studio-radio.json
.\studio.ps1 new .\examples\studio-radio.json --mode front
$s = .\studio.ps1 status | ConvertFrom-Json
.\studio.ps1 --job $s.id back
.\studio.ps1 status
```

Skip `new` if the panel has already started the job. The wrapper searches the main Steam library. Set `$env:BAS_BLENDER` to a trusted `blender.exe` to select another installation. With only the installed add-on, you can invoke its module using Blender's Python.

```powershell
$exe = (Resolve-Path -LiteralPath (Read-Host 'Full path to a trusted blender.exe without quotes')).Path
$version = '5.3'
$py = Join-Path (Split-Path -Parent $exe) "$version\python\bin\python.exe"
$addons = Join-Path $env:APPDATA "Blender Foundation\Blender\$version\scripts\addons"
Push-Location -LiteralPath $addons
try {
    & $py -B -X utf8 -m blender_ai_studio --blender $exe status
} finally {
    Pop-Location
}
```

For 4.5 change `$version` to `'4.5'`. Replace `status` with `validate "full-path-to-plan.json"`, `new "full-path-to-plan.json" --mode front` or `--job YOUR_JOB_ID pause`. Check the job ID before issuing controls and read status again to confirm completion.

## 6. Save an editable version and recover

- **Find the product.** Choose **Show saved files**, identify the exact .blend from `latest` and copy it to your project folder. Avoid overwriting the original. Rollbacks may leave multiple files with the same step number.
- **Take over editing.** The writer pauses and saves the current geometry, materials and lighting as `editable.blend`. It creates `checkpoint.blend` and verifies matching digests before unlocking. Find both files with **Show copy folder**. A failed check leaves protection enabled. **Edit a separate copy** in the viewer detaches only that copy.
- **Handle a conflict.** Viewing protection intercepts common input events. Direct Python changes or other add-ons can bypass it. If a conflict is detected, save edits to a new file and use **Recover saved step** in the controller. After a crash, stop or editing handoff, recovery restarts at the latest complete step. Manual edits remain separate.
- **Recover a damaged version.** Stop the writer, close the viewer and back up needed versions. `recover --version 4 --mode front` restarts after version 4. If no step has been saved, recovery begins at the start of the plan.
- **Storage.** Versioned folders live in `%LOCALAPPDATA%\EVEING\BlenderAIStudio\5.3` and `4.5`. Prior shared jobs remain in `%LOCALAPPDATA%\EVEING\BlenderAIStudio\jobs` without automatic migration. Redact machine paths, tokens and private work before filing an issue.

![A detected external edit detaches the worker and keeps the user's changes](images/writer_error.png)

## 7. Troubleshooting

| Symptom | What to check |
|---|---|
| No active project | Use the same Windows account and Blender major/minor version for the panel and bridge. If `status` returns `idle`, load an example JSON file or submit a new plan. |
| Zero saves | Check the project name and live operation. The first viewer checkpoint becomes available after the entire first step is saved. |
| A whole part appears at once | Check for a foreground writer. Viewers refresh by checkpoint and background jobs skip in-between samples. Opening a finished file cannot replay its construction. |
| A returned writer is still | If paused, choose **Resume**. If done, use **Show saved files** to find the finished project. |
| The old add-on is still visible | Check **About** in a fresh instance and use the matching CLI source folder. Leave any existing renders alone. |

**Examples**  Extract the guide archive and load JSON files from its `examples` folder. For `studio.ps1`, extract the corresponding source archive and open PowerShell in the directory that contains the script.

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](../LICENSE)
