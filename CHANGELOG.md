# Blender AI Studio · 更新记录 / Changelog

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](LICENSE)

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
