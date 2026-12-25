# bucket_status.ps1 - 本地只读六桶就绪度看板（零 ssh，只看 J: 落盘）
# usage: pwsh -File tools\airbak\bucket_status.ps1
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
# 桶名 / 期望字节 / 期望块数(96MB, b1 7100969647=74*96MB-...) 由 96MB 块 ceil 得出
$meta = @(
  @{b='b1'; exp=7100969647L},
  @{b='b2'; exp=11274760305L},
  @{b='b3'; exp=8282846746L},
  @{b='b4'; exp=14462861548L},
  @{b='b0'; exp=410041742L},
  @{b='b5'; exp=1875650556L}
)
$fnameMap = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
"bucket  full-file  chunks  sum_bytes       expect        cov%   newest_age  verdict"
foreach ($m in $meta) {
  $b = $m.b; $exp = $m.exp
  $cd = Join-Path $dest "chunks\$b"
  $doneF = Join-Path $dest "$b.done"
  $done = if (Test-Path $doneF) {'Y'} else {'-'}
  $chunks = @(Get-ChildItem $cd -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^' + $b + '_\d{3}\.bin$') -and $_.Length -gt 0 } | Sort-Object Name)
  # 末块可能未满：用期望反推整块数；sum 即已传字节
  $sum = if ($chunks.Count) { ($chunks | Measure-Object Length -Sum).Sum } else { 0 }
  $cov = if ($exp) { [math]::Round(100.0 * $sum / $exp, 1) } else { 0 }
  $age = '-'
  if ($chunks.Count) {
    $newest = ($chunks | Sort-Object LastWriteTime)[-1]
    $age = [math]::Round(((Get-Date) - $newest.LastWriteTime).TotalMinutes, 1)
  }
  $fullF = Join-Path $dest ($fnameMap[$b])
  $hasFull = Test-Path $fullF
  $verdict = if ($hasFull) {'FILE-PRESENT'} elseif ($cov -ge 99.9) {'READY-TO-MERGE'} elseif ($chunks.Count -gt 0 -and $age -gt 30 -and $age -le 120) {'STALLED?'} elseif ($chunks.Count -gt 0 -and $age -gt 120) {'LEGACY-RESIDUAL'} else {'TRANSFERRING'}
  $zero = @(Get-ChildItem $cd -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^' + $b + '_\d{3}\.bin$') -and $_.Length -eq 0 })
  $phAge = '-'
  if ($zero.Count) { $phAge = [math]::Round(((Get-Date) - ($zero | Sort-Object LastWriteTime)[0].LastWriteTime).TotalMinutes, 1) }
  "{0,-6}  {1,-9}  {2,-6}  {3,11:N0}  {4,13:N0}  {5,5}  {6,9}  {7,-14} ph={8}min/{9}" -f $b, $(if($hasFull){'Y'}else{'-'}), $chunks.Count, $sum, $exp, $cov, $age, $verdict, $phAge, $zero.Count
}
"$(Get-Date -Format 'MM-dd HH:mm:ss') (本地只读，零 ssh)"
# 看守健康：chain3_watch.log 尾行新鲜度（UTF-16，>5min 无新行=看守可能冻结）
$wl = '.longtask\chain3_watch.log'
if (Test-Path $wl) {
  $tail = Get-Content $wl -Tail 1 -Encoding Unicode
  if ($tail -match '^(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})') {
    $last = [datetime]::ParseExact("2026-$($matches[1])-$($matches[2]) $($matches[3]):$($matches[4]):$($matches[5])", 'yyyy-MM-dd HH:mm:ss', [System.Globalization.CultureInfo]::InvariantCulture)
    $lag = [math]::Round(((Get-Date) - $last).TotalMinutes, 1)
    $verdict = if ($lag -gt 5) {"WATCHER-LAG ${lag}min (疑冻结/探测挂)"} else {"watcher-ok lag=${lag}min"}
    "watcher: $tail -> $verdict"
  } else { "watcher: 尾行不可解析: $tail" }
} else { 'watcher: 日志缺失' }
