# 打包与校验 / Build and verify

© 2026 EVEING · [@eveing-stack](https://github.com/eveing-stack) · [GPL-3.0-or-later](LICENSE)

## Windows x64 · Steam Blender 5.3.1 / Blender 4.5.3 LTS

在源码根目录打开 PowerShell。输入可信 Blender 程序的完整路径。使用 4.5 时，把下方 `$version` 改为 `'4.5'`。打包只使用 Python 标准库，不启动 Blender，不联网。

Open PowerShell in the source root. Enter the full path to a trusted Blender executable. Change `$version` to `'4.5'` for Blender 4.5. The offline build uses only the Python standard library.

```powershell
$blender = (Resolve-Path -LiteralPath (Read-Host 'Full path to blender.exe without quotes')).Path
$version = '5.3'
$py = Join-Path (Split-Path -Parent $blender) "$version\python\bin\python.exe"
& $py -B -X utf8 package.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Get-Content .\outputs\SHA256SUMS.txt
Get-FileHash .\outputs\BlenderAIStudio-0.3.1.zip -Algorithm SHA256
Get-FileHash .\outputs\BlenderAIStudio-0.3.1-source.zip -Algorithm SHA256
```

| 输出 / Output | 用途 / Purpose |
|---|---|
| `BlenderAIStudio-0.3.1.zip` | 从磁盘安装的传统插件 / Legacy add-on for Install from Disk |
| `BlenderAIStudio-0.3.1-source.zip` | 源码、示例、教程、构建和测试 / Source, examples, guides, build and tests |
| `SHA256SUMS.txt` | 两个压缩包的摘要 / Both archive digests |

## 内容和复核

- [package.py](package.py) 的 `PLUGIN` 含 13 个 Python 文件、`camera.json`、`lamp.json`。`NOTICES` 提供许可全文、版权和第三方声明。安装包只有 `blender_ai_studio/` 这一个顶层目录，合计 18 个文件。
- `SOURCE` 列明源码包中的文档、8 张截图、`studio.ps1`、3 个外部示例、曲面说明和测试文件。示例收音机由用户选择加载。构建不收录工作目录、本机存档、生产资料或打包产物。
- 代码固定 ZIP 条目顺序与时间，检查 CRC、文件清单与内容。只生成安装包时可传 `--plugin-only`，这时不会刷新两份压缩包共用的摘要文件。
- 复核时把源码包展开到空目录，进入 `blender-ai-studio`，使用相同版本的 Python 重建并比较两份摘要。请同时运行[隔离测试](TESTING.md)。不同 Python 或压缩库版本的压缩结果可能不同。
- 该构建没有上传步骤。`downloads/` 的历史文件不参与构建。后续分发请保留 [GPL 正文](LICENSE)、[作者版权](COPYRIGHT.md)、[第三方声明](THIRD_PARTY.md) 和对应源码。此版本未提交 Blender Extensions。

## Archive review

- [package.py](package.py) explicitly lists 13 Python files and the camera and lamp plans in `PLUGIN`. `NOTICES` adds the license, copyright and third-party notices. The installer has exactly 18 entries under `blender_ai_studio/`.
- `SOURCE` includes the documentation, eight screenshots, `studio.ps1`, three external plans, the surface guide and tests. The radio is a separate project loaded by the user. Private work folders, local checkpoints and previous builds are excluded.
- The builder sorts entries, fixes timestamps and verifies CRC, paths and bytes. `--plugin-only` skips the source ZIP and checksum list. For reproducibility, extract the source into a fresh folder, rebuild inside `blender-ai-studio` with the same Python and compare both digests. Compression libraries can vary. Run the [isolated tests](TESTING.md).
- Packaging is local only. Historical files in `downloads/` are excluded. Retain the [license](LICENSE), [copyright](COPYRIGHT.md), [third-party notices](THIRD_PARTY.md) and corresponding source when distributing. This version has not been submitted to Blender Extensions.


## GitHub Releases

发布页还提供离线双语图文教程与示例（`-guide.zip`）和 `CHANGELOG.md`。发布页的 `SHA256SUMS.txt` 覆盖这两份文件、安装包和源码包。本地运行 `package.py` 仅构建、校验安装包与源码包。请分别比对同名文件的摘要。

Each release also contains an offline guide ZIP with both languages and examples, plus `CHANGELOG.md`. The published checksums cover all four files. The local builder checks only the add-on and source archives. Compare digests by filename.
