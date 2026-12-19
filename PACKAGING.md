# 打包与校验 / Build and verify

© 2026 EVEING · [@0399199-stack](https://github.com/0399199-stack) · [GPL-3.0-or-later](LICENSE)

## Windows x64 · Blender 4.5 LTS

在源码根目录打开 PowerShell。输入可执行文件的完整路径，使用 Blender 随附的 Python。打包过程不启动 Blender，不访问网络。

Open PowerShell in the source root. Enter the path to a trusted Blender executable. The build uses its bundled Python and runs offline without starting Blender.

```powershell
$blender = (Resolve-Path (Read-Host 'Full path to blender.exe without quotes')).Path
$py = Join-Path (Split-Path $blender) '4.5\python\bin\python.exe'
& $py -B -X utf8 package.py
Get-Content .\outputs\SHA256SUMS.txt
Get-FileHash .\outputs\BlenderAIStudio-0.1.0.zip -Algorithm SHA256
```

| 文件 / File | 用途 / Purpose |
|---|---|
| `BlenderAIStudio-0.1.0.zip` | 传统插件，在 Blender 里从磁盘安装。Legacy add-on for Install from Disk. |
| `BlenderAIStudio-0.1.0-source.zip` | 源码、示例、图文教程、文档、构建和测试脚本。Source, examples, guides, build and tests. |
| `SHA256SUMS.txt` | 两个 ZIP 的 SHA-256。Checksums for both archives. |

## 文件清单与发布检查

- [package.py](package.py) 中的 `PLUGIN` 列出 8 个 Python 文件和演示 JSON。`NOTICES` 将 GPL 正文、版权及第三方声明加入两个 ZIP。安装包根目录只有 `blender_ai_studio/`。
- `SOURCE` 逐项列出源码包内容。教程截图只进入源码包。公开仓库的 `downloads/` 放置对应版本的安装包，源码包无需嵌套该 ZIP。
- 构建使用固定条目时间，检查 ZIP 完整性、条目名和字节一致性。`--plugin-only` 只生成安装包。正式更新前请运行完整构建及[隔离测试](TESTING.md)，同步文档、摘要与下载链接。
- GitHub 提供传统插件和对应源码。此包未提交到 Blender Extensions 平台。请保留 [COPYRIGHT.md](COPYRIGHT.md)、[LICENSE](LICENSE) 和 [THIRD_PARTY.md](THIRD_PARTY.md)。

## Packaging checks

[package.py](package.py) uses explicit allowlists and fixed entry timestamps. The install archive has one package folder with eight Python files, the demo plan, the full GPL and both notices. Screenshots only go into the source archive. The repository also carries the installable ZIP in `downloads/`. The source ZIP omits this duplicate.

The builder checks archive integrity, names and bytes. Use `--plugin-only` for a quick add-on build. Run a full build and the [isolated tests](TESTING.md) before updating downloads. Keep version references, checksums and notices in sync. This is a legacy add-on distributed through GitHub. It has not been submitted to the Blender Extensions platform.
