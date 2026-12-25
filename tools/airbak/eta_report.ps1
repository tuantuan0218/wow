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
# 实测速率段：从 bucket_history.csv 近 30min 采样算真吞吐（iter146，需 bucket_status -Log 采样在跑）
$hist = '.longtask\bucket_history.csv'
if (Test-Path $hist) {
  $rows = Import-Csv $hist | Where-Object { $_.ts -ge (Get-Date).AddMinutes(-30).ToString('yyyy-MM-ddTHH:mm:ss') }
  $ts = @($rows | Group-Object ts | Sort-Object Name)
  if ($ts.Count -ge 2) {
    $t0 = [datetime]$ts[0].Name; $t1 = [datetime]$ts[-1].Name; $span = ($t1 - $t0).TotalSeconds
    if ($span -ge 300) {
      $s0 = ($ts[0].Group | Measure-Object {[long]$_.sum} -Sum).Sum; $s1 = ($ts[-1].Group | Measure-Object {[long]$_.sum} -Sum).Sum
      $kbps = [math]::Round((($s1-$s0)/1KB)/$span,1)
      # 拆流动/停摆：只取相邻采样有净增的区间算流动速率，零增区间累计停摆时长
      $flowSec = 0.0; $flowBytes = 0.0; $stallSec = 0.0
      for ($i=1; $i -lt $ts.Count; $i++) {
        $dt = ([datetime]$ts[$i].Name - [datetime]$ts[$i-1].Name).TotalSeconds
        $db = ($ts[$i].Group | Measure-Object {[long]$_.sum} -Sum).Sum - ($ts[$i-1].Group | Measure-Object {[long]$_.sum} -Sum).Sum
        if ($db -gt 0) { $flowSec += $dt; $flowBytes += $db } else { $stallSec += $dt }
      }
      $stallPct = [math]::Round(100*$stallSec/$span,0)
      if ($kbps -gt 0) {
        $etaM = [math]::Round($remMB/($kbps/1024)/3600,1)
        "实测: ${kbps}KB/s（近$([math]::Round($span/60,0))min 采样）-> ETA ${etaM}h"
        if ($flowSec -gt 0) {
          $fkbps = [math]::Round(($flowBytes/1KB)/$flowSec,1)
          $etaF = [math]::Round($remMB/($fkbps/1024)/3600,1)
          "流动: ${fkbps}KB/s（净增窗口 $([math]::Round($flowSec/60,0))min，停摆 $([math]::Round($stallSec/60,0))min=${stallPct}%）-> 纯流动 ETA ${etaF}h（另加停摆开销）"
        }
      } else { '实测: 近30min 零净增（弱相/停摆）' }
    } else { "实测: 采样跨度不足($([math]::Round($span/60,1))min<5min)" }
  } else { '实测: 历史采样不足（跑 bucket_status -Log 积累）' }
}
