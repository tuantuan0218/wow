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
"bucket  done-file  chunks  sum_bytes       expect        cov%   newest_age  verdict"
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
  $verdict = if ($done -eq 'Y') {'DONE'} elseif ($cov -ge 99.9) {'READY-TO-MERGE'} elseif ($chunks.Count -gt 0 -and $age -gt 30) {'STALLED?'} else {'TRANSFERRING'}
  "{0,-6}  {1,-9}  {2,-6}  {3,11:N0}  {4,13:N0}  {5,5}  {6,9}  {7}" -f $b, $done, $chunks.Count, $sum, $exp, $cov, $age, $verdict
}
"$(Get-Date -Format 'MM-dd HH:mm:ss') (本地只读，零 ssh)"
