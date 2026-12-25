# preverify_local.ps1 - 本地侧验收预检（零 ssh）：存在性/尺寸对 manifest/sha256/tar 全读
# usage: pwsh -File tools\airbak\preverify_local.ps1 [-Bucket b1]   # 缺省跑全部 FILE-PRESENT 桶
param([string]$Bucket = '')
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$fnameMap = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
$expMap = @{ b0=410041742; b1=7100964957; b2=11274760305; b3=8282846746; b4=14462861548; b5=1875650556 }  # b1 12-25重压缩后基线
# π-A 预录基线 sha256（iter109 回执）；b0/b5 暂无预录（打 sha 人工对）
$baseMap = @{
  b2='d050c9246c82d67107e77e6f73dc03536a33265790a97a823295f7f472685180'
  b3='028ef7e436a26fcdbeeeff509e5aa41e702a3629c039f4a957bd45af2f7e9e07'
  b4='332609320032a2f8604dec28070a3d612e6aa5b8a26435502d2337e8b231290c'
}
$targets = if ($Bucket) { @($Bucket) } else { @($fnameMap.Keys | Where-Object { Test-Path (Join-Path $dest $fnameMap[$_]) }) }
$allOk = $true
foreach ($b in ($targets | Sort-Object)) {
  $f = Join-Path $dest $fnameMap[$b]
  if (-not (Test-Path $f)) { "$b FILE-MISSING"; $allOk = $false; continue }
  $len = (Get-Item $f).Length
  $okSize = ($len -eq $expMap[$b])
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $h = (Get-FileHash $f -Algorithm SHA256).Hash.ToLower()
  $sw.Stop()
  $vt = & tar -tzf $f 2>$null
  $okTar = ($LASTEXITCODE -eq 0); $n = ($vt | Measure-Object).Count
  $ok = $okSize -and $okTar
  $base = $baseMap[$b]; $baseV = 'NO-BASELINE'
  if ($base) { $baseV = if ($h -eq $base) { 'BASELINE-OK' } else { 'BASELINE-MISMATCH!' ; $allOk = $false } }
  if (-not $ok) { $allOk = $false }
  "{0} size={1}({2}) sha256={3}{4} tar={5}({6}条) {7:N0}s -> {8}/{9}" -f $b, $len, $(if($okSize){'✓'}else{'✗期望'+$expMap[$b]}), $h.Substring(0,16), $(if($base){if($h -eq $base){'✓基线'}else{'✗≠基线'}}else{''}), $(if($okTar){'✓'}else{'✗'}), $n, $sw.Elapsed.TotalSeconds, $(if($ok){'LOCAL-PASS'}else{'LOCAL-FAIL'}), $baseV
}
"===== preverify_local 总判定: $(if($allOk){'ALL_LOCAL_PASS ✅'}else{'HAS_LOCAL_FAIL ❌'}) ====="
