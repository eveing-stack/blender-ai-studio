# Blender AI Studio

**V0.3.1 · Windows x64 · Steam Blender 5.3.1 / Blender 4.5.3 LTS**

[**下载安装包 v0.3.1**](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1.zip) · [离线教程和示例](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-guide.zip) · [源码与命令行桥接](https://github.com/eveing-stack/blender-ai-studio/releases/download/v0.3.1/BlenderAIStudio-0.3.1-source.zip) · [更新记录](CHANGELOG.md)

[中文图文教程](docs/tutorial.md) · [English](README.en.md) · [真实项目 JSON](examples/studio-radio.json) · [测试记录](TESTING.md) · [构建](PACKAGING.md) · [贡献](CONTRIBUTING.md)

© 2026 EVEING · 作者与维护者 [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](LICENSE)

在前台看网格逐面成形、材质节点连线和灯光调整。需要桌面时将制作交给独立后台进程，随时打开已保存的观察副本。面板和命令行共用本机文件桥接，无需网络服务或付费 API。

![Steam Blender 5.3.1 中的收音机成品视口](docs/images/final.png)

**从 0.2 升级**　新版本移除了 200 个对象的限制。可以直接安装这一版。先看[升级说明](CHANGELOG.md)，再用[曲面器皿](examples/surfaces.json)试一下放样、旋转成形和管线。

## 第一次使用

1. 从[发布页](https://github.com/eveing-stack/blender-ai-studio/releases/tag/v0.3.1)下载 **BlenderAIStudio-0.3.1.zip**，保持压缩状态。`-guide.zip` 和 `-source.zip` 请解压使用。GitHub 自动生成的 Source code 压缩包只用于查看或[构建源码](PACKAGING.md)。
2. 在目标版本的 **编辑 → 偏好设置 → 插件 → 右上角菜单 → 从磁盘安装** 选择安装包，勾选 **Blender AI Studio** 并保存偏好。升级前先结束本插件的受管任务。无需重启其他渲染窗口。
3. 新开该版本的 Blender，在 3D 视图按 **N → AI Studio**。语言默认跟随 Blender，可选简体中文或 English。点 **体验实时建模（演示）** 开始海盐相机，或点 **载入 JSON 任务** 选择 [Cove R1 收音机](examples/studio-radio.json)。
4. 在制作窗口用中键旋转、Shift 加中键平移、滚轮缩放。手动调整会暂停自动跟随，点 **恢复跟随** 回到制作视角。保护默认开启，点 **接管编辑** 可暂停并取得独立可编辑文件。
5. 关闭或卸载前，先停止受管制作、关闭观察。到偏好设置取消勾选后移除插件。禁用面板不会终止其他进程或删除存档。

## 用 Codex 做自己的项目

在新会话明确说「用 Blender AI Studio 插件前台建模」，并告诉 Codex 源码目录中的 `studio.ps1` 路径。调用方需通过桥接提交项目计划。独立 Python 脚本不出现在插件任务列表中。参见[三种使用方式](docs/tutorial.md#3-在-codex-里怎么说)。

> 用我本机 Steam 版 Blender AI Studio V0.3.1 做这个项目，先检查状态。按真实操作写一份新的 JSON 任务，白模、配件、材质节点、三点布光和成品取景都要能看到。先校验，通过后在没有其他未完成任务时从前台开始。只控制这个任务，绑定任务 ID，别动其他工程和渲染。

在源码根目录用 PowerShell。脚本默认定位 Steam 主库，也可以设置 `$env:BAS_BLENDER` 指向可信的 `blender.exe`。使用 Blender 自带 Python，无需安装第三方包。脚本路径参数相对于源码根目录。

```powershell
.\studio.ps1 status
.\studio.ps1 validate .\examples\studio-radio.json
.\studio.ps1 new .\examples\studio-radio.json --mode front
$s = .\studio.ps1 status | ConvertFrom-Json
.\studio.ps1 --job $s.id pause
.\studio.ps1 status
```

若脚本执行受限，按[教程](docs/tutorial.md)使用本机 Python 入口。Codex 负责写计划并发起命令，插件不会读取聊天。退出码 0 表示已接受，异步结果请再查 `status`。参数错误返回 2。无活动任务时 `phase` 为 `idle`。

| 发给 Codex | 命令 | 确认 |
|---|---|---|
| 切换后台，继续制作 | `back`，已暂停时再 `resume` | `writer.mode=back` 且 `ready`，或已完成 |
| 切回前台 | `front` | `writer.mode=front` 且 `ready` |
| 打开给我看看 | `watch` | `viewer.ready` 和 `viewer.step` |
| 刷新观察、关掉观察 | `refresh`、`close` | 观察版本更新、`viewer` 为空 |
| 暂停、继续 | `pause`、`resume` | `phase` 和 `live` |
| 停止并保留存档 | `stop` | `writer` 为空 |
| 从完整存档恢复 | `recover --mode front` | 新制作端从最近完整版本续作 |
| 从第 4 版重做后续 | `recover --version 4 --mode back` | 先停止制作并关闭观察 |

## 任务格式

UTF-8 JSON 不超过 128 MiB。顶层 `name`、`interval`、`steps`。每次存档后等待 0.25–60 秒，至少一步，每步有 `label` 和至少一条 `ops`。对象、步骤和每步操作数不再单独设上限。单片曲面最多 100 万个采样点，实际容量受内存、磁盘和视口性能影响。建议按组件保存检查点。名称使用 1–32 个汉字、字母、数字、空格、下划线、点、连字符或中点，不超过 60 个 UTF-8 字节。对象名唯一。

每条操作有 `op`。除 `view` 和 `preview` 外需要 `name`。除 `assign` 和 `preview` 外可用 `duration` 设置前台动作时长 0.12–15 秒。材质的建图、连线与旧式方体的附加倒角各自占用时间。视口繁忙时实际时长会增加。方括号表示可选字段。

| 操作 | 参数 | 效果 |
|---|---|---|
| `group` | `at [rot parent collection]` | 建立可变换的组件层级 |
| `grid` | `at color rows [cyclic cap flip smooth subdivisions uv]` | 从等长截面点阵铺面，可封口、翻面、沿截面方向插值 |
| `loft`、`lathe` | `at color` 加 `sections` 或 `profile` | 椭圆截面放样或旋转轮廓。可选 `segments cap flip subdivisions` |
| `tube` | `at color path radius [bezier cyclic resolution]` | 逐段创建多段线或贝塞尔曲线，保留可编辑的控制点 |
| `mesh` | `at color vertices faces [smooth uv]` | 按面索引顺序生成任意拓扑的面片 |
| `wall` | `thickness [offset even]` | 逐渐增加网格壁厚 |
| `box`、`cylinder`、`sphere`、`torus` | `at size color [rot]` | 从底面拉出或逐圈扫出。方体可加 `bevel`，不得超过最短边一半 |
| `stretch` | `size [anchor]` | 改变局部包围盒尺寸，可固定一侧 |
| `extrude` | `face distance [taper]` | 沿端面法线挤出 0.001–100，可将新端面缩放 0.1–3 倍 |
| `inset` | `face factor` | 同平面内插，保留原边长的 0.05–0.98 |
| `bevel` | `width [segments angle clamp weighted]` | 连续调节倒角，宽 0.000001–10，1–12 段，默认限制交叠 |
| `move`、`rotate` | `at [rot]`、`rot` | 平移、旋转已有几何体 |
| `paint` | `color` | 替换为基础色材质 |
| `preview` | `mode [strength]` | `solid` 或 `rendered`。后者启用 Cycles CPU 和环境照明，强度 0–3 |
| `material` | `finish color`、可选物理参数 | `metal`、`plastic`、`glass`，逐步创建并连接颜色、粗糙度、Principled BSDF 和输出节点 |
| `tune`、`assign` | 至少一项颜色或物理参数、`source` | 调节或共享已有节点材质。共享对象会一起变化 |
| `light`、`relight` | `at target power width [color]` | 新建或调整面光，0–5000 W，宽 0.01–50 |
| `view`、`focus` | `at target`、`[direction] [distance]` | 整体取景、跟随对象包围盒。`view` 加 `duration` 平滑运镜，首次定位直接就位 |
| `camera` | `at target lens [ortho]` | 创建 10–500 mm 场景相机，最后一台生效 |

`at`、`target`、`direction` 是三维数组，每项在 −100 至 100 之间。`size` 每项 0.001–100，圆柱沿局部 Z 轴，圆环第三项控制截面高度比例。`rot` 为 XYZ 欧拉角，单位度，范围 ±360。`face` 和 `anchor` 使用局部 `+X`、`-X`、`+Y`、`-Y`、`+Z`、`-Z`。挤出与内插支持方体唯一平整端面和圆柱两端。`color` 为六位 sRGB 十六进制，不含井号。物理参数 `roughness`、`metallic`、`specular`、`transmission` 各 0–1，`ior` 为 1–3。`validate` 检查语法与引用，实际几何仍由 Blender 验证。

曲面可设置 `rot`、`parent` 和 `collection`。材质可用 `targets` 共享，支持清漆、发光、原始 RGB 纹理和凹凸微纹理。面光可选 `shape` 和 `height`。参见[曲面示例](examples/surfaces.json)及[截面与材质参数](docs/surfaces.md)。

## 存档与边界

- 每个 Windows 账户、每个 Blender 主次版本独立管理一个任务、一个制作端和一个观察端。前后台交接会启动新进程，读回已校验的完整存档并重建当前未完成动作。前台可在动作中暂停，后台可在指令之间响应暂停。意外中断、停止或接管后只能从完整存档恢复。观察只读取已提交版本。
- 状态在 `%LOCALAPPDATA%\EVEING\BlenderAIStudio\<版本>`。计划独立存放并校验，状态文件保留步骤摘要。旧版共享目录原样保留。`jobs\<id>` 包含计划、版本、独立会话和接管副本。新任务只替换当前索引。回退后同一编号可能有多份文件，按 `latest` 查找当前存档。无自动清理。
- 观看保护只过滤受管窗口的常见输入。Python 直接写入、其他插件、系统操作及所有底层改动无法一概拦截。检测到编辑后会脱离控制，先另存再恢复。手动修改不会合并回任务。
- 计划采用允许列表，不接受 Python、任意读写路径或远程命令。文件锁、随机令牌和进程身份限制写入。信任当前 Windows 账户及本地目录。不要共享状态、令牌或个人日志。
- 仅支持插件管理的任务。无法把任意运行中的脚本、渲染或 .blend 工程原地转成受管任务。后台无法直接变成 GUI。受管实例采用独立配置、离线模式、禁止自动执行、较低优先级和 Cycles CPU 预览。后台使用单线程。前台和观察窗口在 16 个及以上逻辑处理器的机器上各使用两条预览线程，其余各用一条。窗口仍需图形显示资源，不提供 GPU 配额、渲染队列或局部版本合并。

[版权声明](COPYRIGHT.md) · [第三方声明](THIRD_PARTY.md)
