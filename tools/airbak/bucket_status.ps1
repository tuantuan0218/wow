param([switch]$NoLog)
$Log = -not $NoLog  # iter146 默认开采样（写 D:\ .longtask\，不碰 J:；iter29 事故只禁写 J:）
# bucket_status.ps1 - 本地只读六桶就绪度看板（零 ssh，只看 J: 落盘）
# usage: pwsh -File tools\airbak\bucket_status.ps1 [-NoLog]   # 默认追加趋势采样到 .longtask\bucket_history.csv（写 D: 不碰 J:；iter29 事故只禁写 J:；-NoLog 关闭）
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$fnameMap = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
# 桶名 / 期望字节（96MB 块）
$meta = @(
  @{b='b1'; exp=7100964957},
  @{b='b2'; exp=11274760305},
  @{b='b3'; exp=8282846746},
  @{b='b4'; exp=14462861548},
  @{b='b0'; exp=410041742},
  @{b='b5'; exp=1875650556}
)
"bucket  full-file  chunks  sum_bytes       expect        cov%   newest_age  verdict          ph"
$samples = @()
foreach ($m in $meta) {
  $b = $m.b; $exp = $m.exp
  $cd = Join-Path $dest "chunks\$b"
  $chunks = @(Get-ChildItem $cd -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^' + $b + '_\d{3}\.bin$') -and $_.Length -gt 0 } | Sort-Object Name)
  $sum = if ($chunks.Count) { ($chunks | Measure-Object Length -Sum).Sum } else { 0 }
  $cov = if ($exp) { [math]::Round(100.0 * $sum / $exp, 1) } else { 0 }
  $age = '-'
  if ($chunks.Count) {
    $newest = ($chunks | Sort-Object LastWriteTime)[-1]
    $age = [math]::Round(((Get-Date) - $newest.LastWriteTime).TotalMinutes, 1)
  }
  $zero = @(Get-ChildItem $cd -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^' + $b + '_\d{3}\.bin$') -and $_.Length -eq 0 })
  $phAge = '-'
  if ($zero.Count) { $phAge = [math]::Round(((Get-Date) - ($zero | Sort-Object LastWriteTime)[0].LastWriteTime).TotalMinutes, 1) }
  $fullF = Join-Path $dest $fnameMap[$b]
  $hasFull = Test-Path $fullF
  $verdict = if ($hasFull) {'FILE-PRESENT'} elseif ($cov -ge 99.9) {'READY-TO-MERGE'} elseif ($zero.Count -gt 0) {'TRANSFERRING'} elseif ($chunks.Count -gt 0 -and $age -gt 30 -and $age -le 120) {'STALLED?'} elseif ($chunks.Count -gt 0 -and $age -gt 120) {'LEGACY-RESIDUAL'} else {'TRANSFERRING'}  # iter154: 0字节占位存在=链在飞（完成块 mtime 被 tar 回写为源时间，age 会假老）
  "{0,-6}  {1,-9}  {2,-6}  {3,11:N0}  {4,13:N0}  {5,5}  {6,9}  {7,-14} ph={8}min/{9}" -f $b, $(if($hasFull){'Y'}else{'-'}), $chunks.Count, $sum, $exp, $cov, $age, $verdict, $phAge, $zero.Count
  # 尺寸预检：已落块应全为 96MB（末块除外，期望见 *_manifest.txt）
  $full = [int][math]::Floor($exp / 100663296)
  $badSz = @($chunks | Where-Object { ($_.Name -match ('_' + ('{0:d3}' -f ($full+1))) + '\.bin$') -or $_.Length -ne 100663296 } | Where-Object { $_.Length -ne 100663296 -and $_.Length -ne ($exp - $full*100663296) } | Where-Object { ((Get-Date) - $_.LastWriteTime).TotalMinutes -gt 8 })  # 在飞半块（mtime<8min：慢相间歇实测 4min+ ramp 窗 5-7min）不报，陈旧半块才报（零壳信号）；远早于 L1 16-20min 与看守 30min
  if ($badSz.Count) { "  ⚠ $b 尺寸异常块: " + (($badSz | ForEach-Object { "$($_.Name)=$($_.Length)" }) -join ' ') }
  if (-not $hasFull) { $samples += [pscustomobject]@{ts=(Get-Date -Format s); bucket=$b; blocks=$chunks.Count; sum=$sum; expect=$exp; ph_age=$phAge; ph_cnt=$zero.Count; verdict=$verdict} }
}
"$(Get-Date -Format 'MM-dd HH:mm:ss') (本地只读，零 ssh)"
# 看守健康：chain3_watch.log 尾行新鲜度（v3.4 前混 UTF-8/UTF-16，自适应解码，>5min 无新行=看守可能冻结）
$wl = '.longtask\chain3_watch.log'
if (Test-Path $wl) {
  $fs = [IO.File]::Open((Resolve-Path $wl), 'Open', 'Read', 'ReadWrite')
  $len = [Math]::Min(8192, $fs.Length); [void]$fs.Seek(-$len, 'End')
  $buf = New-Object byte[] $len; [void]$fs.Read($buf, 0, $len); $fs.Close()
  $tail = ([Text.Encoding]::UTF8.GetString($buf) -split "`n" | Where-Object { $_ -match '^\d{2}-\d{2} \d{2}:\d{2}:\d{2}' } | Select-Object -Last 1)
  if (-not $tail) { $tail = ([Text.Encoding]::Unicode.GetString($buf) -split "`n" | Where-Object { $_ -match '^\d{2}-\d{2} \d{2}:\d{2}:\d{2}' } | Select-Object -Last 1) }
  $tail = ($tail -replace "`r", '').Trim()
  if ($tail -match '^(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})') {
    $last = [datetime]::ParseExact("2026-$($matches[1])-$($matches[2]) $($matches[3]):$($matches[4]):$($matches[5])", 'yyyy-MM-dd HH:mm:ss', [System.Globalization.CultureInfo]::InvariantCulture)
    $lag = [math]::Round(((Get-Date) - $last).TotalMinutes, 1)
    $v = if ($lag -gt 5) {"WATCHER-LAG ${lag}min (疑冻结/探测挂)"} else {"watcher-ok lag=${lag}min"}
    "watcher: $tail -> $v"
  } else { "watcher: 尾行不可解析: $tail" }
} else { 'watcher: 日志缺失' }
if ($Log -and $samples.Count) {
  # 勿写 J: ！watcher stall 快照含 J: 全目录，写盘会把 stall 喂活（iter29 事故）
  $csv = '.longtask\bucket_history.csv'
  if (-not (Test-Path $csv)) { 'ts,bucket,blocks,sum,expect,ph_age,ph_cnt,verdict' | Set-Content $csv -Encoding ascii }
  $samples | Export-Csv $csv -Append -NoTypeInformation -Encoding ascii
  # 活跃桶 ETA：取该桶最近两点算速率（停滞时 rate=0 不输出）
  foreach ($s in $samples) {
    $hist = @(Import-Csv $csv | Where-Object bucket -eq $s.bucket)
    if ($hist.Count -ge 2) {
      $h0 = $hist[$hist.Count-2]; $h1 = $hist[$hist.Count-1]
      $dt = ([datetime]$h1.ts) - ([datetime]$h0.ts)
      if ($dt.TotalSeconds -gt 5) {
        $rate = ([long]$h1.sum - [long]$h0.sum) / $dt.TotalSeconds
        if ($rate -gt 1) { $etaH = (([long]$h1.expect - [long]$h1.sum) / $rate / 3600); "{0} ETA: rate={1:N0}B/s 余{2:N1}h" -f $s.bucket, $rate, $etaH }
      }
    }
  }
}
