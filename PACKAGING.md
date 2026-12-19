# 发行前检查 / Pre-release checks

**本地预览 0.1.0 · 未选定许可证 · 尚未公开授权**

署名为 © 2026 EVEING，作者与维护者为 [@0399199-stack](https://github.com/0399199-stack)。版权声明标明作者，许可证决定他人可以怎样使用和分发代码。选择开源许可后仍保留署名。

## 官方要求与建议

- Blender 的[许可说明](https://www.blender.org/about/license/)和[官方 FAQ](https://www.blender.org/support/faq/)涉及公开分发调用 bpy 的 Python 插件。即使仅上传到 GitHub，也要处理 GPL 许可与对应源码。
- [Blender 扩展平台许可规范](https://docs.blender.org/manual/en/latest/advanced/extensions/licenses.html)对上架插件要求 GNU GPL v3.0 或更高版本，插件内资产另有 CC0 要求。本预览没有打包模型、图像、字体或其他素材。未来上架时还需核查演示数据的归类与权利。
- 建议作者确认后，对插件及同仓桥接代码统一采用 **GPL-3.0-or-later**，简化分发。此处只列建议，未写入生效的许可证、源文件许可头或上架清单。

## 当前实际打包设置

| 项目 | 内容 |
|---|---|
| 入口 | `package.py`，无网络、无上传步骤 |
| 插件 | 传统 Add-on，根目录 `blender_ai_studio/`，元数据来自 `__init__.py` 的 `bl_info` |
| 版本 | `(0, 1, 0)`，最低 Blender `(4, 5, 0)`，目标 Windows x64 |
| ZIP | `PLUGIN` 中 8 个 Python 文件与 camera.json，外加 `NOTICES` 中的两份声明 |
| 源码 | `SOURCE` 逐项列出插件、声明、示例、说明与测试，排除 Git 元数据、工作目录、生成文件和本机配置 |
| 授权状态 | 无 LICENSE，无生效的 SPDX 许可声明，无 blender_manifest.toml |
| 校验 | ZIP 条目精确比对、CRC 与源字节比对，整包摘要写入 SHA256SUMS.txt |

```powershell
& $py -B -X utf8 package.py --plugin-only
& $py -B -X utf8 package.py
Get-FileHash .\outputs\*.zip -Algorithm SHA256
```

## 公开前由版权方决定

1. 确认最终许可证及覆盖范围。若采纳建议，加入 [GNU GPL v3 正文](https://www.gnu.org/licenses/gpl-3.0.txt) 和适用的 “or later” 许可声明，更新两份 README、版权文件与文件头，并把 LICENSE 加入两个包的文件清单。保留第三方声明。
2. 如转成 Blender Extension，另行适配包相对导入、存储及文件权限声明。仅在作者同意后使用候选配置 `license = ["SPDX:GPL-3.0-or-later"]`。重新运行 Extension 验证与安装验收。传统插件 ZIP 不能直接作为平台上架包。
3. 从干净源码构建，复核许可、摘要和测试。公开源码及配套包前再次确认没有私人路径、日志、凭据、缓存或其他工程。本工具不会创建仓库、推送或发布。

## English

Local preview only. Copyright stays with EVEING. The project has no selected open-source license. The Blender licensing page and FAQ above address distributed bpy scripts, including public source on GitHub. The Extensions platform specifically requires GPL v3 or later for add-ons and CC0 for bundled assets. GPL-3.0-or-later is a recommendation for the code, pending the owner's decision.

The builder creates a legacy add-on ZIP and a separate source ZIP using explicit lists. No active license field or extension manifest ships. Before public distribution, choose the license, include its full text and applicable notices in both archives, update notices and READMEs, review demo data and third-party rights, and retest. A platform submission needs a separate extension conversion and validation. No publishing step runs here.
