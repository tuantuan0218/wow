# watch_j_intake.ps1 — 本地收线守望器：只读 J:，六包全落稳自动触发总回验
# 零网络占用（不 ssh、不 ping）；每 5 分钟采样一次；全部到齐且稳定 → 运行 verify_buckets.py
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$log  = 'D:\tdsh\wow\.longtask\j_intake_watch.log'
$deadline = (Get-Date).AddHours(20)
function W($m){ "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" | Tee-Object -FilePath $log -Append }
W "收线守望器启动：每 5 分钟只读采样 $dest；六包全落稳自动回验"
$prev = @{}
$stableCount = 0
while ((Get-Date) -lt $deadline) {
  $files = Get-ChildItem $dest -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -notmatch 'CORRUPT' -and $_.Name -ne 'VERIFY_REPORT.md' }
  $line = (Get-ChildItem $dest -File -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.Name -match 'CORRUPT') { "[隔离坏件]$($_.Name)=$([math]::Round($_.Length/1MB,0))MB" }
    else { "在途:$($_.Name)=$([math]::Round($_.Length/1MB,0))MB" }
  }) -join ' '
  $grown = $false
  foreach ($f in $files) {
    if ($prev.ContainsKey($f.Name) -and $prev[$f.Name] -ne $f.Length) { $grown = $true }
    $prev[$f.Name] = $f.Length
  }
  W "sample: $line $(if($grown){'[增长中]'}else{'[稳定]'})"
  if ($files.Count -ge 6 -and -not $grown) {
    $stableCount++
    if ($stableCount -ge 2) {
      W "六包全部到齐且连续两轮稳定 → 触发总回验"
      $r = python D:\tdsh\wow\tools\airbak\verify_buckets.py 2>&1
      $r | ForEach-Object { W "verify: $_" }
      W "FINISH_LINE_DONE"
      exit 0
    }
  } else { $stableCount = 0 }
  Start-Sleep 300
}
W "DEADLINE 20h 未收齐，watcher 退出（链可能仍在跑，人工接管）"
