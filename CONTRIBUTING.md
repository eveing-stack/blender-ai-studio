# 贡献说明 / Contributing

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack)

项目采用 [GPL-3.0-or-later](LICENSE)。提交改动前，请确认你有权按相同条款提供代码或文档。欢迎通过 Issues 描述可复现的问题，或通过 Pull Request 提交改动。

1. 在独立目录复现问题。使用 Windows x64、Steam Blender 5.3.1 和 Blender 4.5.3 LTS 各自随附的 Python，按 [TESTING.md](TESTING.md) 建立基线。
2. 对解析错误、越权路径、重复操作和进程中断先补回归测试。新增建模操作须同时修改 `plan.py` 的允许字段、对应执行模块（`surfaces.py` / `modeling.py`、`scene.py` 或 `studio.py`）、界面翻译和双语文档。请对动作中途暂停及交接后的网格或节点状态做比较。
3. 保持主线程调用 bpy。只允许受管实例写入，不接受脚本、网络命令或由任务指定的输出路径。不要按进程名结束 Blender。
4. 用最小复现 JSON、预期与实测结果、版本和已脱敏的必要截图说明修改。不得提交状态目录、令牌、日志、用户名、客户工程、第三方素材或未授权代码。
5. 按 [PACKAGING.md](PACKAGING.md) 核对文件清单，复跑测试与安装卸载，保留作者及第三方署名。

## English

The project uses [GPL-3.0-or-later](LICENSE). Make sure you have the right to contribute under these terms. Use Issues for reproducible reports or a pull request for changes.

1. Reproduce in a fresh folder on Windows x64 with Steam Blender 5.3.1 and Blender 4.5.3 LTS, each using its bundled Python. Follow [TESTING.md](TESTING.md).
2. Add a regression test first. For a new operation, change the schema in `plan.py`, the relevant execution module (`surfaces.py` / `modeling.py`, `scene.py` or `studio.py`), UI translations and both guides. Compare geometry or nodes across a mid-operation pause and handoff.
3. Keep bpy calls on the main thread. Restrict writes to managed instances. Never accept scripts, network commands or plan-controlled output paths. Never terminate processes by name.
4. Describe the expected and observed results with a minimal JSON plan and redacted evidence. Exclude state, tokens, logs, user names, client work, third-party assets and unlicensed code.
5. Check the allowlist in [PACKAGING.md](PACKAGING.md), rerun tests and installation checks, and retain credits and third-party notices.
