# preverify_local.ps1 - 本地侧验收预检（零 ssh）：存在性/尺寸对 manifest/sha256/tar 全读
# usage: pwsh -File tools\airbak\preverify_local.ps1 [-Bucket b1]   # 缺省跑全部 FILE-PRESENT 桶
param([string]$Bucket = '')
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$fnameMap = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
$expMap = @{ b0=410041742; b1=7100964957; b2=11274760305; b3=8282846746; b4=14462861548; b5=1875650556 }  # b1 12-25重压缩后基线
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
  if (-not $ok) { $allOk = $false }
  "{0} size={1}({2}) sha256={3} tar={4}({5}条) {6:N0}s -> {7}" -f $b, $len, $(if($okSize){'✓'}else{'✗期望'+$expMap[$b]}), $h.Substring(0,16), $(if($okTar){'✓'}else{'✗'}), $n, $sw.Elapsed.TotalSeconds, $(if($ok){'LOCAL-PASS'}else{'LOCAL-FAIL'})
}
"===== preverify_local 总判定: $(if($allOk){'ALL_LOCAL_PASS ✅'}else{'HAS_LOCAL_FAIL ❌'}) ====="
