# wow_freeze_dump.ps1 — Wow 冻结现场取证（12-09 事故教训：先抓 dump 再杀进程）
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\wow_freeze_dump.ps1            # 只抓 dump
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\wow_freeze_dump.ps1 -Kill      # 抓完强杀
# 产物：D:\tdsh\wow\.longtask\backups\wow-<PID>-<时间>.dmp（全内存 dump，约数十秒~几分钟）
param([switch]$Kill)
$ErrorActionPreference = "Stop"
$targets = Get-Process Wow -ErrorAction SilentlyContinue
if (-not $targets) { Write-Host "NO_WOW_PROCESS"; exit 1 }
foreach ($p in $targets) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $out = "D:\tdsh\wow\.longtask\backups\wow-$($p.Id)-$stamp.dmp"
    Write-Host ("dumping pid=" + $p.Id + " responding=" + $p.Responding + " -> " + $out)
    $null = New-Item -ItemType Directory -Force -Path (Split-Path $out)
    $task = Start-Process -FilePath "rundll32.exe" -ArgumentList "C:\Windows\System32\comsvcs.dll`, MiniDump $($p.Id) `"$out`" full" -PassThru -Wait
    if (Test-Path $out) {
        Write-Host ("DUMP_OK size=" + [math]::Round((Get-Item $out).Length/1MB,1) + "MB")
    } else {
        Write-Host "DUMP_FAILED (fallback: 64位 comsvcs 需与目标位数一致；试试 PowerShell 手动 rundll32)"
    }
    if ($Kill) { Stop-Process -Id $p.Id -Force; Write-Host ("KILLED " + $p.Id) }
}
