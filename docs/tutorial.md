# 在 Blender 里看 Codex 制作项目

**v0.3.1** · [安装包](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1.zip) · [离线图文教程与示例](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-guide.zip) · [源码与桥接](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-source.zip) · [升级说明](../CHANGELOG.md)

[项目首页](../README.md) · [English guide](tutorial.en.md) · [操作参数](../README.md#任务格式) · [验收记录](../TESTING.md)

## 1. 在 Steam 版找到面板

已经启用插件时，新开一个 Steam Blender 5.3 窗口即可。鼠标放在 **3D 视图**，按 **N** 展开右侧栏，点 **AI Studio**。保持正在渲染的 Blender 窗口原样。打开旧窗口不会自动重新加载磁盘上的新代码。

首次安装时，在 **编辑 → 偏好设置 → 插件 → 右上角菜单 → 从磁盘安装** 选 `BlenderAIStudio-0.3.1.zip`。勾选 **Blender AI Studio** 并保存偏好。4.5 LTS 需要在自己的插件列表里单独启用。不要把源码 ZIP 当成安装包。

展开 **AI Studio → 关于**，确认版本号为 **0.3.1**。点击 **@eveing-stack** 打开维护者主页，点击 **项目仓库** 打开 [eveing-stack/blender-ai-studio](https://github.com/eveing-stack/blender-ai-studio)。

![Steam Blender 中文面板展开「关于」，显示 0.3.1、@eveing-stack 和「项目仓库」](images/start.png)

顶部语言选项默认 **跟随 Blender**。选择 **简体中文** 或 **English** 时，插件立即切换，同版本的制作和观察窗口会在下一次刷新时同步。重启保留选择。切回自动后跟随主控制窗口。若单独从命令行启动，沿用最近记录的主窗口语言，尚无记录时用当前实例语言。项目名、对象名和自定义步骤文字以任务原文为准。

## 2. 看第一次连续制作

点击 **体验实时建模（演示）**。原窗口保留当前工程，插件另开受管窗口制作海盐相机。第一次启动要等 Blender 加载工作区。相机有 15 份完整存档。

- 开始时看同一个机身逐渐拉宽，橙色轮廓是正在移动的端面。挤出后，倒角修改器宽度逐渐增大。后续的小配件也在同一窗口逐件制作。
- 上方进度描述当前动作及对象。**已保存** 只在一整步完成、写入 .blend 并校验后增加。前台刚开始时显示 0 份存档是正常的。
- 按中键旋转、Shift 加中键平移、滚轮缩放。**观看保护** 在制作端和观察端默认开启。手动转动视角会暂停自动取景，制作继续。点 **恢复跟随** 看当前制作位置。
- 试着在挤出中途点 **暂停制作**。已暂停时可以继续旋转检查。**继续制作** 会从当前动作续作。后台直接计算动作的终点。大步骤会在指令之间检查暂停请求，只有整步做完才存档。

![在受管窗口暂停制作](images/writer_paused.png)

## 3. 在 Codex 里怎么说

**通过插件前台制作**。第一次向新会话提供源码包里的 `studio.ps1` 路径。制作时看面板上的项目名、前台制作中和实时操作。已保存 0 份表示第一步还没有完成。若显示「本机暂无任务」，先检查当前版本和账户下的 `status`。打开侧栏不会让普通 Python 进程加入插件任务。

> 用 Blender AI Studio V0.3.1 插件前台建模。桥接脚本在我提供的源码目录下。按参考图制作本项目的 JSON，先查 status，再 validate，用 new 加计划路径和 --mode front 启动，确认任务 ID、前台已连接和 live 动作。逐步展示曲面、材质和灯光。

**通过插件后台制作**。同样先提交项目计划，用 `--mode back` 开始。已在制作时用任务编号切换。点「切换到后台」后受管制作窗口会关闭，主控制窗口留在原处。点「切换到前台」可接着看。若只有命令行，直接用第 5 节的指令。

**完全独立的 Blender Python 制作**。不使用桥接或任务面板时，可以这样说。

> 使用 Blender 自带 Python 和 bpy，独立新开一个实例，全程不调用 AI Studio。前台用 bpy.app.timers 拆成多个短步骤，每次只新增几圈网格或调整少量参数，刷新视口后交还控制权。最后将新文件另存到项目目录。

原生脚本可用 `blender.exe --factory-startup --disable-autoexec --python build.py` 启动独立前台。后台用 `blender.exe --background --factory-startup --disable-autoexec --python build.py`，脚本里通过 `bpy.app.background` 判断模式，后台循环执行到完成并主动保存。普通脚本没有插件的暂停、观察或交接按钮。若需切换，脚本要先保存工程和进度，再由另一进程从检查点继续。仅有启动参数不能把一次性脚本改成连续建模。

下面是一条完整的插件制作指令。

> 用 Steam Blender 5.3 和本机 Blender AI Studio V0.3.1 帮我做一台复古桌面收音机。先检查现有任务，不覆盖进行中的工作。参考 examples/studio-radio.json 写一份独立 JSON，先搭白模，再做格栅、旋钮和天线，展示塑料、金属和玻璃节点，依次加主光、补光和轮廓光，最后拉远。先 validate，通过后前台启动。保留观看保护，用同一个任务 ID 控制，别动其他 Blender 或渲染任务。

后续可以直接用短句。

| 给 Codex 的指令 | 实际操作 |
|---|---|
| 切换后台建模，继续做 | 发 `back`，等后台就绪。若仍暂停，再发 `resume` |
| 打开给我看看，后台别停 | 有完整版本后发 `watch`，核对 `viewer.step` |
| 刷新到最新存档 | 发 `refresh`，确认观察版本更新 |
| 只关观察窗口 | 发 `close`，确认 `viewer` 已清空 |
| 切回前台，我要看接下来的操作 | 发 `front`，检查 `writer.ready` 和 `writer.mode` |
| 暂停在这里、继续制作 | 分别发 `pause`、`resume`，检查 `phase` |
| 告诉我在做什么、已经存了几版 | 查看 `live`、`step`、`total`、`latest` 和 `events` |
| 从最后一份完整存档恢复到前台 | 先检查错误，再发 `recover --mode front` |

前后台切换会新开独立进程。正常交接会记录当前动作，在最新完整版本上重建本步未提交的部分。暂停状态随交接保留。后台会直接计算最终动作，短任务可能在观察窗口启动前完成。**打开观察副本** 只读取已保存版本。关闭观察不影响制作。

![独立观察窗口中的完成版本](images/viewer_done.png)

## 4. 运行实际项目

用 **载入 JSON 任务** 打开[曲面器皿](../examples/surfaces.json)。先看器身从下往上放样，再看口沿旋转成形、把手铺管和标牌加厚。橙色边线只在制作时显示。要把自己的参考图做成模型，按[高精度曲面指南](surfaces.md)准备截面数据与动作。已有工程可以提取尺寸、控制点和分件信息，另建受管任务。过去没有记录下来的操作无法从成品文件中还原。

从源码包取出 [studio-radio.json](../examples/studio-radio.json)，点击 **载入 JSON 任务** 选择它。这个项目文件与插件分开，沿用同一套命令行和面板入口。它包含 27 步、158 条操作，完成时有 48 个网格、3 盏面光和 1 台相机。

![材质节点正在连线和调参](images/project.png)

1. 建模时用 `box` 和 `cylinder` 拉出底面，用 `stretch`、`inset`、`extrude` 和 `bevel` 做细节，`move`、`rotate` 装配配件。球体和圆环逐圈生成。
2. 使用 `preview` 并将 `mode` 设置为 `rendered`，让视口使用 Cycles CPU。`material` 会建立表面节点，增加颜色和数值节点，再连接和调参。`tune` 调节反射、透射、金属度和粗糙度，`assign` 复用同一材质。
3. `light` 逐盏加灯，`relight` 同时调节位置、方向、宽度、颜色和功率。`focus` 根据对象边界取景，`view` 设定整体构图。`camera` 创建场景相机。
4. 动态预览使用较低分辨率和 CPU 降噪。暂停、观察及成品停留时使用原生分辨率，预览上限 32 次采样。画面需要一点时间稳定，缩放或旋转会触发重新计算。显示和交互仍需显卡。`solid` 模式可查看网格和基础色。

![补光逐步增加，节点区域已还给 3D 视图](images/lighting.png)

成品停留后会继续细化。下图是这次 Steam 版验收中，在最后一版保存约 18 秒后的视口。

![停留后显示出格栅、刻度和玻璃细节](images/final.png)

**已有自己的制作脚本时**，让 Codex 先把受支持的部分拆成上述操作，再通过正式项目入口运行。插件无法追溯一次性脚本之前的建模过程，也无法接管任意已打开的 .blend、旧动画或渲染。未覆盖的雕刻、模拟和自定义节点请留到接管后的独立文件处理。

## 5. 直接调用本机入口

从解压后的源码根目录执行。`validate` 只检查文件，不启动 Blender。

```powershell
.\studio.ps1 status
.\studio.ps1 validate .\examples\studio-radio.json
.\studio.ps1 new .\examples\studio-radio.json --mode front
$s = .\studio.ps1 status | ConvertFrom-Json
.\studio.ps1 --job $s.id back
.\studio.ps1 status
```

从面板开过任务时跳过 `new`。默认定位 Steam 主库。若 Blender 装在其他库，设置 `$env:BAS_BLENDER` 为该库真实的 `blender.exe` 路径。若只安装了插件，也可以直接调用随附 Python。

```powershell
$exe = (Resolve-Path -LiteralPath (Read-Host '请输入可信的 blender.exe 完整路径，不加引号')).Path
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

使用 4.5 时把 `$version` 改成 `'4.5'`。在同一目录将 `status` 替换成 `validate "项目完整路径.json"`、`new "项目完整路径.json" --mode front` 或 `--job 任务编号 pause`。每次控制前确认当前 ID，完成后查询实际状态。

## 6. 保存、接管和恢复

- **拿成品**。点 **查看版本文件**，按 `latest` 指示复制目标 .blend。不要覆盖原版本。回退过的任务可能留有相同编号的旧文件。
- **接管编辑**。制作端先暂停，将当前实际画面中的几何、材质和灯光保存为 `editable.blend`，再生成 `checkpoint.blend` 并核对字节摘要。确认后脱离控制并解除保护。点 **打开副本目录** 找到两份文件。验证失败时仍保持保护。观察端的 **编辑观察副本** 只分离观察版本，制作端继续。
- **误改或意外关闭**。观看保护拦截常见键盘、鼠标编辑，无法保证拦截 Python 数据写入或第三方插件。检测到冲突后先把修改另存，再从主控制面板选择 **从存档恢复**。关闭制作端、接管或崩溃后，自动制作从最近完整版本继续，未提交部分会重做。编辑副本不会回写。
- **版本损坏**。停止制作、关闭观察，备份需要的版本。用 `recover --version 4 --mode front` 可回到第 4 版之后续作。无完整版本时，从计划开头恢复。
- **目录**。新版分别使用 `%LOCALAPPDATA%\EVEING\BlenderAIStudio\5.3` 和 `4.5`。旧版共享存档留在 `%LOCALAPPDATA%\EVEING\BlenderAIStudio\jobs`。不自动迁移旧任务。提交问题时请删除本机路径、令牌和项目隐私信息。

![程序检测到外部编辑，保留修改并停止写入](images/writer_error.png)

## 7. 看不到任务或只看到成品时

| 看到的情况 | 检查方法 |
|---|---|
| 本机暂无任务 | 确认插件已启用，启动任务和打开面板使用同一 Windows 账户、同一 Blender 主次版本。`status` 显示 `idle` 时，先载入示例 JSON 或通过桥接提交计划。 |
| 已保存 0 份 | 观察项目名、当前动作和对象。第一步写完后才会有可观察的版本。 |
| 部件整块出现 | 检查是否在受管前台制作。观察窗口按存档更新，后台直接计算结果。一次性脚本要主动拆分几何更新，打开成品无法还原操作。 |
| 切回来不动 | 查看任务是否已暂停或已完成。暂停时点 **继续制作**，完成时用 **查看版本文件** 找到最终工程。 |
| 安装后仍显示旧版 | 在新的 Blender 实例检查插件版本和 **关于**。确认命令行也来自相同版本的源码目录。请保留其他正在渲染的窗口。 |

**要运行示例**　解压教程包，从 `examples` 文件夹选择 JSON。若要使用 `studio.ps1`，请解压同版本的源码包，在包含脚本的根目录打开 PowerShell。只在可信的本机环境运行脚本。

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](../LICENSE)
