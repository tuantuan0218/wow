# goal_check_transfer.ps1 — loop --check 专用（零 ssh，只读 J: 本地）
# exit 0 = VERIFY_REPORT.md 含 ALL_PASS（=六桶 sha 四重验收已过，--until-done 才会停）
# exit 2 = 未完成：六桶没齐 → 引导看板；六桶齐但没验收 → 引导跑 verify_buckets.py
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
# 完成语义 = 正式验收已过：VERIFY_REPORT.md 存在且含 ALL_PASS（防"刚合并完就停、没做 sha 验收"）
$report = Join-Path $dest 'VERIFY_REPORT.md'
if ((Test-Path $report) -and (Select-String -Path $report -Pattern 'ALL_PASS' -Quiet)) {
  "VERIFIED: VERIFY_REPORT.md 含 ALL_PASS（六桶 sha 四重验收已过）"
  "SCORE: 100"
  exit 0
}
if ($missing.Count) {
  "NOT-READY: " + ($missing -join ' ')
  "→ 链还在跑，看板: pwsh -File tools\airbak\bucket_status.ps1"
  "SCORE: " + [math]::Round(100 * $got / $want, 1)
  exit 2
}
"SIX_READY_NOT_VERIFIED: 六桶整文件在齐尺寸全对，但 VERIFY_REPORT.md 无 ALL_PASS"
"→ 下一轮动作：确认链空闲（bucket_status.ps1 无 TRANSFERRING 且最新块龄>10min）后跑"
"  python tools\airbak\verify_buckets.py；PASS 会生成本 REPORT，届时 check 才 exit 0"
"SCORE: " + [math]::Round(100 * $got / $want, 1)
exit 2
