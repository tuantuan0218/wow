# eta_report.ps1 — 六桶备份进度 + ETA 本地报告（零 ssh，只读 J: 与清单，2026-12-25 iter16）
# 用法: pwsh -File tools\airbak\eta_report.ps1   （可选 -WeakKB 90 -GoodKB 400 调速率假设）
param([int]$WeakKB = 90, [int]$GoodKB = 400)
$dest = 'J:\AirBackup\b20261223'
# 期望值（RUNBOOK_verify.md 固化口径：满块 100663296B + 末块余数）
$B = @(
  @{ n='b0'; f='b0_misc.tar.gz';           exp=410041742  },
  @{ n='b1'; f='b1_universe.tar.gz';       exp=7100964957 },
  @{ n='b5'; f='b5_downloads_rest.tar.gz'; exp=1875650556 },
  @{ n='b2'; f='b2_music_logic.tar.gz';    exp=11274760305},
  @{ n='b3'; f='b3_desktop_rest.tar.gz';   exp=8282846746 },
  @{ n='b4'; f='b4_pgm.tar.gz';            exp=14462861548}
)
$doneBytes = 0; $totalBytes = 0; $rows = @()
foreach ($b in $B) {
  $fullF = Join-Path $dest $b.f
  $cd = Join-Path $dest ('chunks\' + $b.n)
  $sum = 0; $cnt = 0; $have = [long]0
  if (Test-Path $fullF) { $sum = (Get-Item $fullF).Length; $cnt = -1 }
  elseif (Test-Path $cd) { $g = Get-ChildItem $cd -Filter '*.bin' -File -ErrorAction SilentlyContinue; $cnt = $g.Count; $sum = ($g | Measure-Object Length -Sum).Sum; if ($null -eq $sum) { $sum = 0 } }
  $have = [Math]::Min([long]$sum, [long]$b.exp); $totalBytes += [long]$b.exp; $doneBytes += $have
  $rows += [pscustomobject]@{ bucket=$b.n; haveMB=[math]::Round($have/1MB,1); expMB=[math]::Round($b.exp/1MB,1); pct=[math]::Round(100*$have/$b.exp,1); state=($(if($cnt -eq -1){'FULL-FILE'}elseif($cnt -gt 0){'CHUNKS'}else{'QUEUED'})) } }
$rows | Format-Table -AutoSize
$pct = [math]::Round(100*$doneBytes/$totalBytes,1)
$remMB = ($totalBytes-$doneBytes)/1MB
$etaWeak = [math]::Round($remMB/($WeakKB/1024)/3600,1); $etaGood = [math]::Round($remMB/($GoodKB/1024)/3600,1)
"TOTAL: $([math]::Round($doneBytes/1GB,2)) GB / $([math]::Round($totalBytes/1GB,2)) GB = $pct%"
"ETA(remain $([math]::Round($remMB/1024,2)) GB): 弱相 ${WeakKB}KB/s -> ${etaWeak}h | 好相 ${GoodKB}KB/s -> ${etaGood}h"
"($(Get-Date -Format 'MM-dd HH:mm:ss')) 本地只读零 ssh"
