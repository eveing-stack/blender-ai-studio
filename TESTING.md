# 验收记录 / Verification

Windows x64 · Blender 4.5.3 LTS · bundled Python 3.11.11 · 0.1.0 local

安装包 SHA-256 / Add-on digest

`43046529a7074825ce1dc1e4919757769a8ff6d34cf74babd4d4fa57721b3629`

## 复现 / Reproduce

在源码根目录运行。需要可创建独立桌面的交互式 Windows 会话和可用的图形驱动。请在短路径、本机可写目录中使用可信的 Blender。验收会在 work 下保留独立测试配置、存档、日志和截图，不需要安装到当前用户。测试运行器不会切换到测试桌面。

Use an interactive x64 Windows session with desktop creation rights and a graphics driver. Run from a short, writable source root with a trusted Blender executable. Test profiles, checkpoints, logs and screenshots stay under work. The test desktop is never activated.

```powershell
$blender = (Resolve-Path (Read-Host 'Full path to blender.exe without quotes')).Path
$py = Join-Path (Split-Path $blender) '4.5\python\bin\python.exe'
& $py -B -X utf8 -m unittest discover -s tests -v
& $py -B -X utf8 package.py
& $py -B -X utf8 tests/desktop.py tests/accept.py $blender outputs/BlenderAIStudio-0.1.0-local.zip
& $py -B -X utf8 tests/desktop.py tests/gui.py $blender
Get-ChildItem work -Filter result.log -Recurse | ForEach-Object { Get-Content -Encoding UTF8 $_.FullName }
```

测试由 `desktop.py` 启动。不要单独执行内部辅助脚本。每次运行使用新目录。检查命令退出码 0、集成验收末尾的 `PASS all` 和界面验收末尾的 `PASS`。等待时间和观察时恰好完成的步数会随硬件而变。集成测试使用缩短的任务间隔，未跳步。截图测试额外载入仅在测试目录中的 Blender 脚本，用于转动视角、调用操作符、修改测试物体及截图。生产插件没有测试命令。

Use the desktop runner, never run helper scripts separately. Expect zero exit codes, `PASS all` for acceptance and `PASS` for the UI run. The tests shorten the delay between steps. Exact observation steps may vary by machine. Only the separate UI run loads an extra test script for rotation, operator invocation, editing and screenshots. No test commands ship in the add-on.

## 真实 Blender 结果 / Observed results

| 检查 / Check | 结果 / Result |
|---|---|
| 全新安装 / Clean install | PASS · 实际安装 ZIP、启用、注册面板和计时器，逐一比对安装文件字节。Saved isolated preferences and verified installed files. |
| 前台 → 后台 / Foreground to background | PASS · 第 2 步暂停，3 个对象交接到不同进程，保持暂停。Paused state and object count persisted. |
| 观察 / Observer | PASS · 观察第 6 步时后台进到第 7 步，刷新到 7，关闭后原后台实例继续到 8。Independent copy and same writer PID. |
| 后台 → 前台 / Return | PASS · 第 8 步、20 个对象、同一存档回到前台，继续至第 15 步、51 个对象。Same checkpoint, then completion. |
| 重开 / Reopen | PASS · 另启 Blender 逐个打开 15 份存档，逐步比对 SHA-256、对象名全集、任务号和步骤。Final lens 55 mm, three lights, teal body material. |
| 防重复 / Ownership | PASS · 拒绝并行新建、活跃时恢复和过期任务号。同模式重发未产生新制作进程。Peer PID and second lock rejected. |
| 中断 / Interruption | PASS · 只使用测试脚本持有的子进程句柄，在第 2 步暂停后模拟进程丢失，明确恢复后到第 5 步、12 个对象。Original step 2 retained. |
| 损坏和回退 / Integrity | PASS · 测试副本第 5 版损坏时阻止载入，回到第 4 版再完成第 5 步，摘要验证通过。Tamper rejected, earlier checkpoint replayed. |
| 自定义任务 / Custom plan | PASS · 小桌 5 步、6 个对象，重开核对花器 X 为 0.88、材质为 BAS_438785。Move and paint persisted. |
| GUI | PASS · 制作窗口 1430×930，观察窗口 1260×850。转动视图，调用面板暂停及继续操作，观察版 8 更新到 15。Real Blender window captures. |
| 手动冲突 / Edit conflict | PASS · 另一次制作第 2 步直接移动机身 X 到 2，窗口保留编辑，停止写入，已提交版本摘要不变。Detached without overwriting. |
| 卸载 / Uninstall | PASS · 另一实例读取已保存的隔离偏好，停用并移除，确认面板、计时器和安装目录已移除。Preferences saved. |
| 离线单元测试 / Unit tests | PASS · 7 组，覆盖指令和数值限制、路径、锁、令牌、失联、事务和打包清单。 |

## 发现与边界 / Findings and limits

早期开发中处理了后台保存后脏标记误报、重开工程后窗口上下文暂时为空时展开侧栏导致测试实例崩溃、原生图标不兼容、侧栏遮挡模型以及无界面卸载缺少区域上下文。上述表格记录修正后的运行结果。首次桌面探测未进入新桌面，检测失败后退出。正式测试改用原生独立桌面，并校验桌面身份。

未测试其他操作系统、Blender 其他版本、全部 DPI 和主题、超大项目、所有第三方编辑、断电或磁盘耗尽。界面以操作符和截图核验，未模拟鼠标点击、完整手动交互或实际用户工作负载。未接管其他 Blender、进行 GPU 渲染压力测试、调用外部 AI、上架或发布。Windows 进程优先级与线程参数不保证 GPU 占用上限。

Earlier runs exposed a background dirty-flag false positive, a test crash from changing the sidebar before window context returned, an unavailable icon, framing overlap and missing uninstall context. The table reports corrected runs. The initial desktop probe exited on a desktop identity mismatch. The final runner checks its private Windows desktop.

Other platforms, Blender versions, all themes and DPI scales, large projects, every third-party edit, power loss and full disks remain untested. UI checks used Blender operators and screenshots, without physical mouse interaction. No production workload, GPU stress test, remote AI, platform submission or publication was involved.
