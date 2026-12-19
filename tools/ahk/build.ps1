# KeyRepeat build script — standard Ahk2Exe pipeline
# 按 Codex 评审结论落地（2026-12-19）：
#   标准编译、准确元数据、无 PE 后处理、无压缩、产物可验证（SHA-256 + BUILDINFO）
$ErrorActionPreference = 'Stop'

$Root     = $PSScriptRoot
# toolchain 不入库（第三方 AutoHotkey 便携全套）：默认放本目录 toolchain\，
# 或用环境变量 AHK_TOOLCHAIN 指向任意位置（如 D:\魔兽\ahk\toolchain）。
$Toolchain = if ($env:AHK_TOOLCHAIN) { $env:AHK_TOOLCHAIN } else { Join-Path $Root 'toolchain' }
$Compiler = Join-Path $Toolchain 'Compiler\Ahk2Exe.exe'
$Base     = Join-Path $Toolchain 'AutoHotkey64.exe'
$Source   = Join-Path $Root 'src\KeyRepeat.ahk'
$Icon     = Join-Path $Root 'assets\KeyRepeat.ico'
$Dist     = Join-Path $Root 'dist'
$Output   = Join-Path $Dist 'KeyRepeat.exe'

foreach ($File in @($Compiler, $Base, $Source, $Icon)) {
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { throw "Missing file: $File" }
}

New-Item -ItemType Directory -Path $Dist -Force | Out-Null
if (Test-Path -LiteralPath $Output) { Remove-Item -LiteralPath $Output -Force }

$ArgString = "/in `"$Source`" /out `"$Output`" /base `"$Base`" /icon `"$Icon`" /compress 0 /cp 65001 /silent verbose"

$StdOut = Join-Path $Dist 'ahk2exe.out.log'
$StdErr = Join-Path $Dist 'ahk2exe.err.log'
$Process = Start-Process -FilePath $Compiler -ArgumentList $ArgString -Wait -PassThru `
    -WindowStyle Hidden -RedirectStandardOutput $StdOut -RedirectStandardError $StdErr

Write-Host "Ahk2Exe exit code: $($Process.ExitCode)"
if ($Process.ExitCode -ne 0) {
    Get-Content -LiteralPath $StdOut, $StdErr -ErrorAction SilentlyContinue | ForEach-Object { Write-Host $_ }
    throw "Compilation failed."
}
if (-not (Test-Path -LiteralPath $Output -PathType Leaf)) { throw 'Output EXE missing.' }

# --- 指纹扫描（仅记录，不做任何修改 —— Codex 结论：保留官方运行时原始结构）---
$bytes  = [System.IO.File]::ReadAllBytes($Output)
$text   = [System.Text.Encoding]::ASCII.GetString($bytes)
$nAhk   = ([regex]::Matches($text, 'AutoHotkey')).Count
$nMark  = ([regex]::Matches($text, '>AUTOHOTKEY SCRIPT<')).Count
Write-Host "Fingerprint scan (informational only, no patching): 'AutoHotkey' x$nAhk, '>AUTOHOTKEY SCRIPT<' x$nMark"

# --- SHA-256 + BUILDINFO ---
$hash = Get-FileHash -LiteralPath $Output -Algorithm SHA256
"$($hash.Hash.ToLowerInvariant())  KeyRepeat.exe" |
    Set-Content -LiteralPath (Join-Path $Dist 'SHA256SUMS.txt') -Encoding ASCII

$vi = (Get-Item -LiteralPath $Output).VersionInfo
$buildInfo = @"
[Application]
Name=KeyRepeat
Version=$($vi.ProductVersion)
Architecture=x64

[Build]
Runtime=AutoHotkey 2.0.19 (portable, toolchain\AutoHotkey64.exe)
Compiler=Ahk2Exe 1.1.37.02a2
Compression=None
SourceEncoding=UTF-8
BuiltAt=$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
SHA256=$($hash.Hash.ToLowerInvariant())
FingerprintScan=AutoHotkey x$nAhk / AHK-SCRIPT-Marker x$nMark (informational, unmodified)

[Runtime]
AdministratorRequired=False
InstallationRequired=False
NetworkRequired=False
AutoStart=False
"@
$buildInfo | Set-Content -LiteralPath (Join-Path $Dist 'BUILDINFO.txt') -Encoding UTF8

# --- 默认配置与说明（仅缺失时生成）---
$Config = Join-Path $Dist 'config.ini'
if (-not (Test-Path -LiteralPath $Config)) {
@'
[General]
ConfigVersion=1
StartEnabled=0
ShowTray=1
FocusLossStop=1

[Spam]
TargetExe=Wow.exe
ToggleKey=F8
PanicKey=F12
RepeatKey=1
IntervalMs=45

[Logging]
Enabled=1
MaxSizeKB=1024
KeepFiles=3
'@ | Set-Content -LiteralPath $Config -Encoding UTF8
}

$Readme = Join-Path $Dist 'README.txt'
if (-not (Test-Path -LiteralPath $Readme)) {
@'
KeyRepeat - 单键连发辅助（绿色版）

用法：
  F8  = 开启/停止连发（重复发送 RepeatKey 键）
  F12 = 紧急停止并退出（PanicKey）
  托盘悬停看状态；右键可 Toggle / Exit
  目标窗口（TargetExe）失焦自动停止

配置：同目录 config.ini（改完重启程序生效）
  TargetExe     : 只在该进程前台时发送，如 Wow.exe
  RepeatKey     : 被重复发送的键，如 1 / q / NumpadAdd
  IntervalMs    : 发送间隔毫秒（20-500）
  ShowTray      : 托盘显隐
  FocusLossStop : 失焦自动停止（建议保持 1）

边界：无网络、无持久化、无需管理员、退出即消失。
卸载：退出程序后直接删除本目录。
'@ | Set-Content -LiteralPath $Readme -Encoding UTF8
}

Write-Host '--- VersionInfo ---'
$vi | Format-List ProductName, FileDescription, FileVersion, ProductVersion, OriginalFilename
Write-Host 'Build successful.'
Write-Host "SHA256: $($hash.Hash)"
