# SPDX-FileCopyrightText: 2026 EVEING
# SPDX-License-Identifier: GPL-3.0-or-later
# Run from the source root, or set BAS_BLENDER to the intended blender.exe.
$ErrorActionPreference = 'Stop'
$binary = $env:BAS_BLENDER
if (-not $binary) {
    $steam = Get-ItemPropertyValue 'HKCU:\Software\Valve\Steam' -Name SteamPath -ErrorAction SilentlyContinue
    if (-not $steam) { $steam = Join-Path ${env:ProgramFiles(x86)} 'Steam' }
    $binary = Join-Path $steam 'steamapps\common\Blender\blender.exe'
}
if (-not (Test-Path -LiteralPath $binary -PathType Leaf)) {
    throw 'Set BAS_BLENDER to a trusted blender.exe on this PC.'
}
$binary = (Resolve-Path -LiteralPath $binary).Path
$versions = @(Get-ChildItem -LiteralPath (Split-Path -Parent $binary) -Directory |
    Where-Object { $_.Name -match '^\d+\.\d+$' -and
        (Test-Path -LiteralPath (Join-Path $_.FullName 'python\bin\python.exe')) })
if ($versions.Count -ne 1) { throw 'Expected one bundled Blender Python.' }
$python = Join-Path $versions[0].FullName 'python\bin\python.exe'
Push-Location -LiteralPath $PSScriptRoot
try {
    & $python -B -X utf8 -m blender_ai_studio --blender $binary @args
    $result = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $result
