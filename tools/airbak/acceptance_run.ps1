# acceptance_run.ps1 — 六桶齐后验收流水线（iter183，RUNBOOK_verify.md 步骤 0-3 串行化）
# 前置判定：六桶全部 FILE-PRESENT（J: 整文件=期望字节），否则拒绝跑（打印还缺什么）。
# 步骤：① eta_report 面板 ② preverify_local（sha+tar+基线对拍，零 ssh）③ verify_buckets.py（四重校验，含 ssh）
# 用法: pwsh -File tools\airbak\acceptance_run.ps1            # 干跑到 verify_buckets 前
#       pwsh -File tools\airbak\acceptance_run.ps1 -Full     # 全跑（含 ssh 拉基线）
param([switch]$Full)
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$map = [ordered]@{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
$exp = @{ b0=410041742; b1=7100964957; b2=11274760305; b3=8282846746; b4=14462861548; b5=1875650556 }
$missing = @()
foreach ($k in $map.Keys) {
  $f = Join-Path $dest $map[$k]
  if (-not (Test-Path $f)) { $missing += "$k(无整文件)"; continue }
  if ((Get-Item $f).Length -ne $exp[$k]) { $missing += "$k(尺寸$((Get-Item $f).Length)≠$($exp[$k]))" }
}
if ($missing.Count) { "NOT-READY: " + ($missing -join ' '); "→ 链还在跑，先看 pwsh -File tools\airbak\bucket_status.ps1"; exit 2 }
"== READY: 六桶整文件在齐、尺寸全对 =="
"== [1/3] eta_report ==";   pwsh -File tools\airbak\eta_report.ps1
"== [2/3] preverify_local（sha+tar+基线对拍，零 ssh，耗时数分钟）=="
pwsh -File tools\airbak\preverify_local.ps1
$pv = $LASTEXITCODE
if ($Full) {
  "== [3/3] verify_buckets.py（四重校验，含 ssh 拉艾尔基线）=="
  python tools\airbak\verify_buckets.py
  "VERIFY_EXIT=$LASTEXITCODE"
} else {
  "== [3/3] 跳过 verify_buckets（-Full 才跑；会 ssh 艾尔，需 π-A 停探测窗口）=="
}
"== 收尾提醒：progress 记结果 → current ①线标完成 → 通知 owner 艾尔可清 → vault 同步 → git commit =="
exit $pv
