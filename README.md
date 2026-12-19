# Blender AI Studio

[**下载安装包**](https://github.com/0399199-stack/blender-ai-studio/raw/refs/heads/main/downloads/BlenderAIStudio-0.1.0.zip) · [**图文使用教程**](docs/tutorial.md) · [English](README.en.md) · [任务示例](examples/desk.json) · [测试记录](TESTING.md) · [贡献说明](CONTRIBUTING.md)

**Windows x64 · Blender 4.5 LTS · v0.1.0** · [GPL-3.0-or-later](LICENSE)

© 2026 EVEING · 作者与维护者 [@0399199-stack](https://github.com/0399199-stack)

让 Codex 写一份建模任务，在 Blender 中看着它逐步成形。需要用电脑时切到后台，想看进度时只打开一份独立副本。每步保存一份可重开的 .blend。插件和控制桥接本身不需要 API 密钥、付费服务或网络连接。

![Blender AI Studio 的独立观察窗口，海盐相机已保存 15 步](docs/images/viewer_done.png)

**第一次用 Codex？** 打开[图文教程里的对话示例](docs/tutorial.md#3-在-codex-里怎么说)，复制第一段给同一台电脑上的 Codex，就能先检查任务，再用中文控制制作。

## 安装与第一次使用

1. 下载 [BlenderAIStudio-0.1.0.zip](https://github.com/0399199-stack/blender-ai-studio/raw/refs/heads/main/downloads/BlenderAIStudio-0.1.0.zip)，无需解压。源码包供开发和命令行使用。若只有源码，可按下节设置 Python，再运行 `& $py -B package.py`。
2. 在 Blender 4.5 的 **编辑 → 偏好设置 → 插件** 中，打开右上角菜单，选 **从磁盘安装**，选择安装 ZIP，再勾选 **Blender AI Studio**。[Blender 安装说明](https://docs.blender.org/manual/en/4.5/editors/preferences/addons.html)
3. 鼠标放在 3D 视图上，按 **N**，选 **AI Studio**。点击 **制作海盐相机**。约每两秒完成一步，完整演示共 15 步。也可以选 **载入 JSON 任务**，打开源码内的 [desk.json](examples/desk.json)。
4. 原窗口作为控制面板，建模在新窗口中进行。可以自由旋转和缩放，任务中的 `view` 步骤会重新取景。按 **暂停制作**，看到“已暂停”后切到后台，在原面板点 **继续制作**。
5. 至少有一份存档时可点 **打开观察副本**。顶部显示观察版本，进度条显示制作进度。点击 **刷新观察副本** 读取新的完整存档。关闭观察不停止制作。可从原面板切回前台。
6. 点 **查看版本文件**。要接手编辑，请复制目标 .blend 到自己的工程目录后再打开。制作和观察窗口使用独立工作副本。误改时请先另存，勿覆盖版本文件。

卸载前先停止制作、关闭观察，确认实例已退出，再到偏好设置取消勾选、展开插件并移除。禁用面板不会自动结束受管实例。存档保留在本机，卸载不会删除。

## 让 Codex 从本机调用

在源码根目录打开 PowerShell。下例让你自选可信的 blender.exe，并复用随附 Python 3.11。指令也可从已安装的 `blender_ai_studio` 文件夹的**上一级**运行。命令行和面板需使用同一个 Windows 账户与本地数据目录。

```powershell
$env:BAS_BLENDER = (Resolve-Path (Read-Host '输入 blender.exe 完整路径，不加引号')).Path
$py = Join-Path (Split-Path $env:BAS_BLENDER) '4.5\python\bin\python.exe'
& $py -B -X utf8 -m blender_ai_studio status
& $py -B -X utf8 -m blender_ai_studio new --mode front
```

已从面板开始时跳过最后一行。把下列后缀接到 `& $py -B -X utf8 -m blender_ai_studio` 后。可让 Codex 按表执行并轮询 `status`，每次先匹配当前任务。插件不监听自然语言，Codex 负责生成 JSON 和发命令。

| 需要什么 | 后缀 | 成功判据 |
|---|---|---|
| 开始自定义后台任务 | `new examples/desk.json --mode back` | 有新 id，首步提交后 step 大于 0 |
| 切换前台建模 | `front` | writer.mode 为 front 且 ready 为 true |
| 切换后台建模 | `back` | writer.mode 为 back 且 ready 为 true，后台做完会退出 |
| 打开给我看看 | `watch` | viewer.ready 为 true，已有窗口时请求刷新 |
| 更新或关掉观察窗口 | `refresh` 或 `close` | viewer.step 更新或 viewer 为空 |
| 暂停或继续 | `pause` 或 `resume` | phase 变为 paused 或已继续执行 |
| 看状态与日志 | `status` | 读取 step、total、objects、latest、error、events |
| 停止制作 | `stop` | writer 为空，保留存档与观察窗口 |
| 中断后恢复 | `recover --mode back` | 从最后提交步骤继续，清除暂停 |
| 从第 4 步重做后续 | `recover --version 4 --mode front` | 先停止制作并关闭观察，当前进度退回第 4 步 |

退出码 0 表示命令被接受，异步结果以状态为准。失败会在标准错误输出 JSON 并返回 2。若出现 `error`，检查最近事件及任务目录内 `sessions/*/blender.log`，勿反复发起新任务。为避免误控新任务，可绑定任务编号。

```powershell
$s = & $py -B -X utf8 -m blender_ai_studio status | ConvertFrom-Json
& $py -B -X utf8 -m blender_ai_studio --job $s.id pause
```

## 任务格式

参照[相机](blender_ai_studio/camera.json)和[小桌](examples/desk.json)。UTF-8 JSON 上限 256 KiB。顶层使用 `name`、`interval` 和 `steps`。间隔为每次存档后的等待秒数，范围 0.25 到 60。允许 1 到 80 步，每步包含 `label` 和 1 到 16 个 `ops`，总共至多创建 200 个对象。

每个操作都要写 `op`，除 `view` 外还要有 `name`。新对象名不可重复。名称限 1 至 32 字符且不超过 60 个 UTF-8 字节，可用汉字、字母、数字、空格、下划线、点、连字符和中点。

| op | 其他字段 |
|---|---|
| box、sphere、cylinder、torus | at、size、color，可选 rot。box 可选 bevel，最大为最短边的一半 |
| paint | color，作用于已有几何体 |
| move | at，可选 rot，作用于已有几何体 |
| light | at、target、power（0–5000）、width（0.01–50），创建面光 |
| camera | at、target、lens（10–200 mm），最后创建的相机成为场景相机 |
| view | at、target，调整前台视角，重开时恢复最近一次任务取景 |

坐标均为三元数组，范围 −100 至 100，视点与目标相距至少 0.01。size 三轴范围 0.001 至 100，圆柱沿本地 Z 轴，圆环第三项是截面缩放基准。rot 为 XYZ 欧拉角，单位度，范围 −360 至 360。颜色使用不带井号的六位 sRGB 值。

## 存档与安全边界

- 只管理由本工具创建的分步任务。同一账户当前只控制一个任务，最多一个制作端和一个观察端。后台进程无法原地变成 GUI。交接会在步骤边界另启实例，核验版本再继续。现有渲染、任意脚本和外部工程不参与。
- 状态与日志在 `%LOCALAPPDATA%\EVEING\BlenderAIStudio`。每个任务有 `jobs/<id>/plan.json`、逐步存档、独立的会话目录。每步生成快照，再原子替换状态索引。只认索引中校验通过的版本。强制中断可能留下未提交文件。回退会重置当前索引并重做后续，原文件可能仍在目录中，按 `latest` 找当前存档。开始新任务会切换当前索引，旧文件需自行打开。没有自动清理，请留意磁盘空间。
- 本机文件锁、随机实例令牌与进程号约束写入。无监听端口、远程执行、脚本入口、任务指定文件路径或进程扫描。桥接信任同一账户和它的私有本地目录，无法防御已控制该账户的程序。不要共享状态目录，不要将日志、状态或工作副本提交到 Git。只使用可信源码及 Blender 程序。
- 暂停、切换和停止在安全步骤边界生效。启动超过 30 秒且没有实例锁可标记为中断。已连接后 6 秒无心跳会提示等待响应，持锁时不会强行抢占。关闭制作窗口后可显式恢复。手动编辑检测覆盖 Blender 脏标记、编辑模式、文件及常用对象属性，无法保证识别所有第三方脚本或底层数据修改。恢复不会合并改动。
- 受管实例使用独立配置、离线模式、禁用自动脚本、较低进程优先级和 `-t 1`。前台及观察仍需要显卡显示。未提供 GPU 限额、渲染队列、任意 Python 执行、单对象回滚或自由文本生成模型。

[验证范围和重跑步骤](TESTING.md) · [打包与校验](PACKAGING.md) · [版权声明](COPYRIGHT.md) · [第三方声明](THIRD_PARTY.md)
