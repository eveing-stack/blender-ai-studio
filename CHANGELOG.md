# Blender AI Studio · 更新记录 / Changelog

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](LICENSE)

## v0.3.1 · 关于页面与项目链接 / About and project links

[发布与下载 / Release](https://github.com/eveing-stack/blender-ai-studio/releases/tag/v0.3.1) · [中文图文教程](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.1/docs/tutorial.md) · [English guide](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.1/docs/tutorial.en.md) · [测试记录 / Tests](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.1/TESTING.md)

- 「关于」现在从插件信息读取版本号和 GitHub 地址。点击 **@eveing-stack** 查看维护者主页，点击 **项目仓库** 直接打开 [eveing-stack/blender-ai-studio](https://github.com/eveing-stack/blender-ai-studio)。
- 已打开的 Blender 会继续使用加载时的代码。升级后可新开一个实例，在 **N → AI Studio → 关于** 核对版本。建模、存档和前后台切换逻辑保持不变。

The About panel now reads its version and GitHub links from the add-on metadata. Select **@eveing-stack** for the maintainer profile or **Project repository** for the repository. Start a fresh Blender instance after upgrading to see the change. Modeling, checkpoints and handoff behavior are unchanged.

## v0.3.0 · 高精度曲面与大型项目 / Precision surfaces and large projects

[发布与下载 / Release](https://github.com/eveing-stack/blender-ai-studio/releases/tag/v0.3.0) · [中文图文教程](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/docs/tutorial.md) · [English guide](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/docs/tutorial.en.md) · [测试记录 / Tests](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/TESTING.md)

- 移除 200 个对象、80 步及每步 16 条操作的固定限制。计划上限为 128 MiB，单片网格最多 100 万个采样点。实际容量还受可用内存、磁盘和视口性能影响。
- 新增截面放样、旋转成形、点阵曲面、管线、按面构建网格和壁厚。用 [陶瓷器皿示例](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/examples/surfaces.json) 观察器身、口沿、把手和标牌逐步形成。
- 支持组件层级、集合、逐顶点 UV、共享材质、清漆、发光、纹理、不同形状的面光和正交相机。查看[曲面参数](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/docs/surfaces.md)。
- 新任务单独保存计划并校验摘要。大型场景分阶段核对编辑冲突，交接与存档前复核全场景。后台在操作之间检查暂停请求，完整步骤结束后才写入检查点。
- 在 Steam Blender 5.3.1 上完成 3,338 个对象、24 个存档的大型项目交接及重开核对。4,096 个对象的测试范围为计划解析与存储。

**从 v0.2.0 升级**　可直接安装 v0.3.0，并改用同版本源码中的 `studio.ps1`。新版可读取 v0.2.0 的内嵌计划。升级前请备份完整存档并结束受管任务。若要退回旧版，请保留新版本的独立备份，使用升级前的任务数据。旧版无法执行新增的曲面指令。

**English**

The fixed caps on objects, steps and operations per step are removed. Plans are limited to 128 MiB and each mesh to one million samples. Memory, disk space and viewport speed still matter. The [surface guide](https://github.com/eveing-stack/blender-ai-studio/blob/v0.3.0/docs/surfaces.en.md) covers lofts, revolved profiles, grids, editable tubes, face lists and wall thickness. The release adds groups, collections, UVs, shared materials, clear coat, emission, textures, shaped area lights and orthographic cameras.

New plans are stored separately and checked by digest. Large scenes receive full conflict checks before saves and handoffs. The background worker checks pause requests between operations. Checkpoints commit only at step boundaries. A Steam Blender 5.3.1 project reopened with 3,338 objects after 24 steps and multiple mode changes. The 4,096-object test covers parsing and storage.

**Upgrading from v0.2.0**

Back up completed saves and finish managed work first. Use the matching v0.3.0 bridge. The new reader understands inline v0.2.0 plans. For a rollback, keep newer saves separately and restore the data backed up before upgrading. Earlier versions cannot execute new surface operations.

## v0.2.0 · 实时建模与观看保护 / Live modeling and protected viewing

[发布与下载 / Release](https://github.com/eveing-stack/blender-ai-studio/releases/tag/v0.2.0) · [中文图文教程](https://github.com/eveing-stack/blender-ai-studio/blob/v0.2.0/docs/tutorial.md) · [English guide](https://github.com/eveing-stack/blender-ai-studio/blob/v0.2.0/docs/tutorial.en.md) · [测试记录 / Tests](https://github.com/eveing-stack/blender-ai-studio/blob/v0.2.0/TESTING.md)

- 前台可在同一件模型上观看拉伸、内插、挤出、倒角、移动和旋转。面板显示对象、动作和已保存步数。
- 从外部 JSON 载入自己的项目。收音机示例用 27 步展示白模、格栅、材质节点、三点布光和最终取景。运行中使用 CPU 降噪，停留时继续细化。
- 制作和观察窗口默认开启观看保护。转动视角会暂停镜头跟随，制作继续。接管编辑前会保存并验证独立副本。
- 新增简体中文和 English 手动切换，默认跟随 Blender。保留暂停、前后台交接、独立观察和检查点恢复。
- 此版本的每份计划最多 200 个对象、80 步、每步 16 条操作，JSON 上限 256 KiB。后台在完整步骤之间处理暂停请求。

**从 v0.1.0 升级**　请先备份需要的完整存档，结束本插件的受管制作和观察。4.5 与 5.3 各自保存任务，旧版共享目录保留，任务不会自动迁移。需要命令行桥接时，解压与插件同版本的源码包即可。运行面板演示无需源码包。

**English**

Watch faces move during stretches, insets, extrusions and bevels. Follow material node connections, area lights and camera framing in the 27-step radio example. The CPU preview refines when motion stops. Protected viewing allows navigation, suspends automatic framing after a manual orbit and verifies a separate copy before editing. The panel can follow Blender or remember English or Simplified Chinese. Pause, handoff, viewer and recovery controls remain available.

**Upgrading from v0.1.0**

Back up completed saves and finish the add-on's writer and viewer first. Blender 4.5 and 5.3 now use separate job folders. Old shared jobs stay in their original location without automatic migration. This version accepts up to 200 objects, 80 steps, 16 operations per step and 256 KiB per plan. The background worker checks pause requests between steps.
