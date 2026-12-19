# Use Codex with Blender AI Studio

[Home](../README.en.md) · [中文教程](tutorial.md) · [Download the add-on](https://github.com/0399199-stack/blender-ai-studio/raw/refs/heads/main/downloads/BlenderAIStudio-0.1.0.zip)

Try the built-in camera first. Watch it take shape, leave it working in the background, then open a separate copy to check progress. No API key is needed for this exercise. The add-on uses Chinese labels, shown below alongside their English meanings.

## 1. Open the panel

Already installed? Start at step 3. Use Blender 4.5 LTS for Windows x64. Testing used Blender 4.5.3.

1. Download **BlenderAIStudio-0.1.0.zip** and leave it zipped. GitHub's **Code → Download ZIP** contains the entire repository and cannot be installed directly.
2. Open **Edit → Preferences → Add-ons → top-right dropdown → Install from Disk**. Choose the add-on ZIP. Search for **Blender AI Studio** and enable the checkbox. Save Preferences if auto-save is off.
3. Open a fresh Blender 4.5 window. Move the pointer over the **3D Viewport**, press **N** to open the sidebar if needed and select the vertical **AI Studio** tab.
4. If the panel says **本机暂无任务** (no current task), click **制作海盐相机** (build camera). If an unfinished task is shown, decide whether to continue that task first. A new task replaces the active index.

![AI Studio tab with the camera demo and JSON import buttons in a clean Blender window](images/start.png)

## 2. Try the three modes

Keep the first window open as the controller. A separate foreground window builds the camera. The default cube in the original window stays in place.

| Goal | Action | What to expect |
|---|---|---|
| Watch | Orbit with the middle mouse button or zoom with the wheel in the new window | Progress advances on saves. A scripted view step may reframe the model |
| Pause | Click **暂停制作** early in the demo | Wait for **已暂停** and note the saved step |
| Free the desktop | Click **切换到后台** and go back to the controller | The managed window closes. The panel shows **后台** and stays paused |
| Continue | Click **继续制作** | The saved step advances. You can also switch modes without pausing first |
| Inspect | Click **打开观察副本** after at least one checkpoint | You can orbit and zoom in a separate copy |
| Catch up | Click **刷新观察副本** | The displayed version advances to the newest complete snapshot available at refresh time |
| Return | Click **关闭观察**, then **切换到前台** in the controller | A new window continues the unfinished job from its checkpoint |

![Camera paused at step 8 with controls for resume, background mode and inspection](images/writer_paused.png)

The demo has 15 steps and a two-second delay after each save. If it finishes before you switch, open the observer to see the result. To try again, close the observer and the completed writer, then start the demo from the controller.

**观察副本 · 版本** is the copy you are looking at. **已保存** counts committed steps in the actual task. If the copy shows version 6 and progress reads 8/15, two more steps are ready. Refresh the copy. Closing it leaves the background job running.

![Observer showing version 15 of the completed camera](images/viewer_done.png)

## 3. What to say to Codex

Use a Codex session with permission to run local commands on the same Windows PC. The add-on does not read chats. For a new conversation, start with this request.

> Use my installed Blender AI Studio add-on for Blender 4.5. Locate the trusted Blender 4.5 executable and the installed blender_ai_studio package. From the package's parent directory, run its bundled Python with `-B -X utf8 -m blender_ai_studio status`. For now, only tell me the task name, saved progress, writer mode and observer version. Before changing anything later, check the task ID, pass it with `--job` and verify the result with status. Leave all other Blender windows, scripts and renders alone.

If the controller is idle, try this.

> Start the camera demo in the foreground. Pause around step 3 and tell me how many steps were saved.

Once a task exists, each row below works as a separate request.

| Say this to Codex | CLI action |
|---|---|
| Move this task to the background and resume it if paused. | `back`, wait for readiness, then `resume` if paused |
| Show me a copy while it keeps working in the background. | `watch` |
| Refresh the copy and tell me which version I am looking at. | `refresh`, check `viewer.step` |
| Close only the observer. | `close` |
| Bring the writer back into a window so I can watch. | `front`, check `writer.mode` and `writer.ready` |
| Pause after this step and keep the window open. | `pause`, wait for `phase` to become `paused` |
| Continue the paused task. | `resume` |
| Stop the writer and keep the saved versions. | `stop`, confirm that `writer` is null |
| Recover the interrupted job from its last checkpoint in the background. | Inspect the error, then `recover --mode back` |

For manual commands, see the [CLI guide](../README.en.md#local-cli-for-codex). Starting, switching and closing are asynchronous. Confirm the updated status after each request.

## 4. Make a different model

Open the [oak desk JSON](../examples/desk.json) on GitHub, use **Download raw file** and choose **载入 JSON 任务** in the controller. The example creates a tabletop and legs, moves and repaints a vase, then adds a light and camera.

You can also ask Codex for an original plan.

> Use examples/desk.json as a reference. Build a pale oak desk with a dark green vase on the right and a brass lamp on the left. Use eight Blender AI Studio JSON steps three seconds apart. Validate the plan and start it in the foreground only if there is no other unfinished task.

See the [plan vocabulary](../README.en.md#plan-vocabulary). Mode switching applies to managed plans. It cannot take over existing .blend projects, independent scripts or renders.

## 5. Save a copy or recover

- **Editable file.** Click **查看版本文件** and copy the file identified by `status.latest` into your project folder. After a rollback, older files can have the same step number.
- **Manual edits.** Save a separate file first. A detached window keeps your edits for you to save. Restoring a checkpoint does not merge those changes.
- **Interruption or corruption.** Check status. Use **从存档恢复** after an interruption. If the latest snapshot fails verification, stop the writer, close the observer and back up any files you need. For example, `recover --version 4 --mode front` redoes the steps after version 4.
- **Missing panel.** Check the Blender version and open a new window to load the installed add-on. An existing render can stay open.
- **Missing task.** Confirm that Codex and Blender share the same PC, Windows account and local data directory. The panel runs locally. Generating a plan from chat requires a Codex session with local command access.

![The writer stops after a manual edit and reminds the user to save a separate file](images/writer_error.png)

When reporting issues, share only the relevant error summary. Keep state.json, raw logs, private paths and project files out of public reports.

© 2026 EVEING · [@0399199-stack](https://github.com/0399199-stack) · [GPL-3.0-or-later](../LICENSE)
