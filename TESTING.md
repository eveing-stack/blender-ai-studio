# V0.3.1 验收记录 / Verification

Windows x64 · 2026-12-20 · © 2026 EVEING

## V0.3.1 维护者和仓库 / Maintainer and repository

Steam Blender 5.3.1 和 4.5.3 LTS 均通过 12 项单元测试、隔离安装、重启和卸载。安装测试检查「关于」绘制时的版本、维护者和两个按钮的实际目标地址。另在隔离桌面展开「关于」核对界面，见[中文截图](docs/images/start.png)和[英文截图](docs/images/english.png)。

Both Blender versions passed 12 unit tests, installation into fresh profiles, restart and removal. The install test checks both languages, the displayed version and the two link targets without opening a browser. Screenshots show the expanded About panel on a private desktop. The modeling and handoff code is unchanged from v0.3.0. The project results below are from that release.

SHA-256 · `BlenderAIStudio-0.3.1.zip`

`b3cc0fc3a457f8e731c1adf4f491ab50e6fe55d6f306189b6990f2f2721489ea`

## V0.3.0 建模与交接基线 / Modeling and handoff baseline

| Blender | 单元测试 / Unit | 曲面几何 / Surfaces | 保护与交接 / Handoff | 全新安装、重启与卸载 / Installation |
|---|---|---|---|---|
| Steam 5.3.1 | 12/12 | PASS | PASS | PASS |
| 4.5.3 LTS | 12/12 | PASS | PASS | PASS |

GitHub 发布包 SHA-256 / Published add-on SHA-256

`e562328d4c6ba9b32212f470d62cc7b7f5d31b812f1dea2990d38c22785480d4`

发布版将维护者资料和项目链接更新为 `@eveing-stack`，并更新了版权文件。下文的项目与视口记录来自相同建模代码的验收构建。发布包另行验证安装、重启、语言切换、几何操作和卸载。

The release updates the maintainer handle, URLs and copyright notice. The project and viewport evidence below uses the same modeling code. The release ZIP was checked separately for installation, restart, language switching, geometry and removal.

验收构建 SHA-256 / Original test build SHA-256

`bbbd014af315a3adcf084e47a474d106381e40b4c1dec2d085b38f4f28db8ec8`

- 4,096 个对象、82 个步骤的任务通过解析与计划存储测试。篡改任务文件会阻止重新加载。该项仅测试桥接与文件读写。两套 Blender 中均实测截面放样、旋转成形、开放曲面、壁厚、任意面片和闭合贝塞尔管线的中途与完成状态。
- 在 Steam 5.3.1 上用一份本地项目进行 24 步、6,520 条操作的前后台交接测试。生成曲面时暂停，切后台、回前台再转后台，动作进度与统计数保持不变。恢复后从第一个检查点一路保存到第 24 版。重开末版对象共 3,338 个，含 3,002 个主体网格、281 条曲线、36 个组件、1 个地台、10 台相机和 8 盏灯。逐件对比局部顶点及控制点、面绕序、父子层级、世界矩阵和修改器参数，主体计算后为 3,801,412 个三角面。没有将参考图对象、客户文件、测试录像或该任务计划加入分发包。
- 部分大型步骤在指令之间响应后台暂停，只有整步完成才写入版本。交接会重建未保存步骤，耗时与步骤大小有关。大场景每帧核查当前操作涉及的对象，约每秒复核全场景，并在交接和存档前核查。工作区关闭、硬件中断和人为编辑仍需从完整检查点恢复。
- 两套版本均在不同的干净进程里复核了插件加载和启用状态、语言设置和其他插件列表。个人偏好文件在此次从 V0.2.0 升级前后字节一致。

The 4,096-object test exercises plan validation and storage. The Blender tests check real intermediate topology and modifier values. A separate private 24-step, 6,520-operation project ran in Steam 5.3.1. Its first growing surface survived three transfers while paused. The final background save reopened with 3,338 objects and 3,801,412 evaluated model triangles. Local coordinates, transforms, topology, parent relationships and modifier parameters were compared with the project reference. The private plan and creative assets are excluded. Large scenes receive scoped object checks during edits and full checks periodically and at handoff and save. Only completed steps are durable.

## 复现 / Reproduce

在短路径且可写的源码根目录运行。需要支持独立桌面和图形驱动的 Windows 交互会话。使用可信的 Blender。测试按顺序执行，临时用户配置、日志、存档和截图保留在 `work/` 的随机子目录，无需在日用配置安装插件。4.5 测试把 `$version` 改为 `'4.5'`。

Run from a short, writable source path in an interactive Windows session with desktop creation rights and a graphics driver. Choose a trusted Blender executable. Tests run sequentially in fresh folders under `work/` with their own profiles and logs. Change `$version` to `'4.5'` for the LTS run.

```powershell
$blender = (Resolve-Path -LiteralPath (Read-Host 'Full path to blender.exe without quotes')).Path
$version = '5.3'
$py = Join-Path (Split-Path -Parent $blender) "$version\python\bin\python.exe"
$zip = 'outputs/BlenderAIStudio-0.3.1.zip'
& $py -B -X utf8 -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Unit tests failed' }
& $py -B -X utf8 package.py
if ($LASTEXITCODE) { throw 'Build failed' }
& $py -B -X utf8 tests/desktop.py tests/project.py $blender $zip examples/studio-radio.json
if ($LASTEXITCODE) { throw 'Project failed' }
& $py -B -X utf8 tests/desktop.py tests/protection.py $blender $zip
if ($LASTEXITCODE) { throw 'Protection failed' }
& $py -B -X utf8 tests/desktop.py tests/accept.py $blender $zip
if ($LASTEXITCODE) { throw 'Acceptance failed' }
& $py -B -X utf8 tests/desktop.py tests/gui.py $blender
if ($LASTEXITCODE) { throw 'GUI failed' }
Get-ChildItem -Path work -Filter result.log -Recurse |
    Sort-Object LastWriteTime -Descending | Select-Object -First 4 |
    ForEach-Object { Get-Content -Encoding UTF8 $_.FullName -Tail 1 }
```

使用 `tests/desktop.py` 启动集成测试。它建立从不激活的私有桌面。测试的 Windows Job Object 仅管理这次测试进程及其后代。请勿单独执行内部脚本。所有命令应返回 0。四个结果文件分别以 `PASS project`、`PASS protection and handoff`、`PASS all`、`PASS` 结束。项目测试可在行尾附加 `--capture` 来提高截图频率，需留出数 GB 空间。此开关只用于测试。

Use `tests/desktop.py` to create a private desktop that is never activated. The Windows Job Object scopes cleanup to the test process and its descendants. Do not run the helper scripts directly. Expect exit code zero and the four markers listed above. Append `--capture` to the project test for dense window captures. Allow several GB of disk space. No capture or input injection tools ship in the installer.

## V0.2.0 历史验收与预览基线 / Previous release and preview baseline

以下收音机样本、帧数和预览质量对照记录来自 V0.2.0。The radio timings, samples and visual comparisons below were recorded for V0.2.0.

1. **安装与语言**。在全新配置中调用 Blender 原生安装、启用、保存偏好、重开、禁用及移除，核对安装文件、面板注册与计时器注销。分别验证简体中文和英文自动跟随、手动覆盖、重启记忆、恢复自动，以及制作与观察同步。测试切换插件选项时断言 Blender 的语言保持不变。
2. **几何与控制权**。检查六个局部方向的锚定拉伸、内插、挤出、倒角求值后网格、正体积、流形、圆柱封口、球体和圆环逐圈生成。拒绝重复新建、错误任务编号、已有制作端时强行恢复、错误身份和第二把写锁。
3. **接续与恢复**。海盐相机前台暂停后交给后台，打开观察，继续并刷新，关闭观察后仍可前进。暂停后切回前台完成 15 步。逐个重开存档，检查编号、任务归属及对象集合，最后为 51 个对象。在自己的测试子进程上模拟中断，显式恢复。故意损坏测试副本时出现预期的版本校验错误，回退到完整版本继续成功。基础桌面示例 5 步、6 对象。
4. **观看保护**。受管窗口默认开启，程序改变视图旋转、位置与距离，自动跟随暂停，制作继续，恢复跟随有效。挤出中暂停后前台 → 后台 → 前台，比较 16 个顶点坐标、边面数量、灯光、相机和基础色。交接前后通过 Blender 自带事件接口发出 G、R、S、Delete、X、Tab 和 H，状态及场景签名保持不变。制作和观察可各自接管独立文件，解锁前校验两份文件相同。直接写入对象位置的冲突测试保留改动，原快照摘要不变。
5. **外部项目**。用安装包的 CLI 读取 [Cove R1](examples/studio-radio.json)。27 步、158 条计划操作，最终 48 个网格、3 盏面光、1 台相机。Steam 采集 2,691 条状态样本，4.5 采集 2,770 条。动作进度含多个中间值，节点连线经历 1、2、3 条，金属度和透射均观察到 0 和 1 之间的值。两版 Blender 分别重开各自的最终副本，确认 5 套节点材质、全部基础网格封闭、主补轮廓光分别为 790、390、840 W，相机焦距 56 mm。

另用两套已安装的插件在隔离目录抽取收音机的第 1、2、16、24、27 步做交接复核。将材质调节和调光动作各设为 4 秒，在约三分之一处暂停，各自经历前台 → 后台 → 前台。比较前后颜色、粗糙度、高光、灯光位置、方向、功率和宽度，完全一致。在两个版本的 1430 × 930 受管测试窗口中，额外使用 Blender 内部鼠标事件模拟中键旋转、Shift 加中键平移、滚轮缩放及点击恢复跟随和暂停。手动调整期间制作进度继续，点击物体可见性及拖动变换值时数据未变。上述本机复核独立于上方四项可重复测试。

Both versions passed fresh ZIP install, enable, preference reload, language overrides and reset, removal, six-axis geometry tests, writer ownership, interruption and rollback. The camera run reopened all 15 saves and checked object sets. The 51-object result survived a foreground to background to foreground handoff. The intentionally damaged test file was rejected. The independent desk plan produced six objects in five steps.

Protection was exercised using Blender's simulated input events, direct viewport changes and panel operators. Sixteen mid-extrusion vertex positions matched across the handoff. Separate editable and backup files matched before unlocking. Direct object edits triggered conflict handling and left the saved checkpoint intact.

An additional isolated run of the installed modules paused a five-step excerpt during material tuning and light adjustment. Color, roughness, specular level and light parameters matched across both transfers. This local check was separate from the four reproducible test runs above.

The external radio plan ran through the packaged CLI on both versions. Intermediate values were observed for geometry, node links, metallic weight and transmission. In both versions, a local mouse simulation tested orbit, pan, zoom, follow, pause and blocked edits. Each version reopened its own final file with 48 closed base meshes, five linked PBR materials, three area lights and a 56 mm camera.

## 实时画质 / Live preview

同一外部项目，Steam 5.3.1，1600 × 1000 窗口。取两次运行的真实视口截图，未做后期降噪。以下读数描述左侧平坦背景的局部亮度起伏。单位为 0–255 亮度标度，越低越平滑。

| 位置 / Stage | 优化前 / Before | V0.2.0 | 对齐条件 / Alignment |
|---|---:|---:|---|
| [黄铜材质 / Metal](docs/images/project.png) | 24.16 | 0.52 | 40.1% 和 39.3% 动作进度 |
| [补光 / Fill](docs/images/lighting.png) | 4.52 | 0.54 | 41.4% 和 38.0% 动作进度 |
| 成品 / Final | 4.53 | 0.53 | 两次均停留 3.04 秒 |

取 x=128…255、y=310…405 的背景。新版补光和成品在节点区收起后整体下移 142 像素，取 y=452…547。令 Y=0.2126R+0.7152G+0.0722B，计算 Y(x)−[Y(x−6)+Y(x+6)]/2 的均方根。两次使用相同取景目标，预览策略及环境光有改动。不能外推为整张画面的降噪比例。[成品示意图](docs/images/final.png) 是继续停留约 18 秒后的真实视口。

The figures are local background luminance residuals in actual Steam viewport captures, using the horizontal six-pixel offsets above. Both the preview policy and the studio environment changed. These local readings cannot establish a whole-image noise reduction rate. The linked final screenshot is a separate 18-second hold.

## 范围 / Limits

- 仅覆盖本机 Windows x64 两个指定版本。未验证其他系统、显卡驱动、所有输入设备、物理鼠标连续手感或全部第三方插件。模拟按键和程序修改视角不等于真实人员的逐项操作。
- 预览使用 Cycles 与 CPU 降噪，动态时会偏软。静止后的清晰时间受硬件和负载影响。画面显示仍需图形资源。未对生产渲染做占用率、吞吐或零影响测试。
- 正常交接可重建未完成操作。崩溃、接管及主动停止只保证恢复完整步骤。测试没有打开或迁移任何外部渲染、私人项目或任意脚本。
- Results cover these two Windows installations. Other platforms, devices, add-ons and physical interaction are unverified. CPU viewport sampling still needs a graphics display. Timing varies with load. Production rendering performance was never benchmarked. Crash recovery covers committed steps, and existing scripts or renders cannot be adopted in place.
