# goal_check_transfer.ps1 — loop --check 专用（零 ssh，只读 J: 本地）
# exit 0 = 六桶整文件全部在且字节数全对（=传输完成，可进 verify_buckets 正式验收）
# exit 2 = 还没传完（打印缺口与进度 SCORE）
# 判据照抄 acceptance_run.ps1 的 map/exp（勿改字节期望值）
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$map = [ordered]@{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
$exp = @{ b0=410041742; b1=7100964957; b2=11274760305; b3=8282846746; b4=14462861548; b5=1875650556 }
$missing = @(); $got = 0; $want = 0
foreach ($k in $map.Keys) {
  $f = Join-Path $dest $map[$k]; $want += $exp[$k]
  if (-not (Test-Path $f)) { $missing += "$k(无整文件)"; continue }
  $len = (Get-Item $f).Length; $got += $len
  if ($len -ne $exp[$k]) { $missing += "$k(尺寸$len≠$($exp[$k]))" }
}
if ($missing.Count) {
  "NOT-READY: " + ($missing -join ' ')
  "→ 链还在跑，看板: pwsh -File tools\airbak\bucket_status.ps1"
  "SCORE: " + [math]::Round(100 * $got / $want, 1)
  exit 2
}
"ALL_SIX_PRESENT_AND_SIZED"
"SCORE: 100"
"→ 下一步（人工/loop 正文触发，勿自动化）：链空闲确认后跑 python tools\airbak\verify_buckets.py"
exit 0
