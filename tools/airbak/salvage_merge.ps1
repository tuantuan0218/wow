param(
  [Parameter(Mandatory=$true)][string]$Bucket,
  [switch]$DryRun,
  [switch]$Force
)
# salvage_merge.ps1 - FINAL_MISMATCH recovery, runs on WIN (J: host), zero reverse-ssh for merge/hash
# usage: powershell -File salvage_merge.ps1 -Bucket b1 [-DryRun]
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$chunkDir = Join-Path $dest "chunks\$Bucket"
$staging = 'D:\tdsh\wow'
$log = "$staging\.longtask\salvage_merge.log"
function W($m) { "$(Get-Date -Format 'MM-dd HH:mm:ss') salvage ${Bucket}: $m" | Tee-Object -FilePath $log -Append }

$fnameMap = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
if (-not $fnameMap.ContainsKey($Bucket)) { W "BAD_BUCKET $Bucket"; exit 2 }
$F = $fnameMap[$Bucket]
$target = Join-Path $dest $F

$chunks = @(Get-ChildItem $chunkDir -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match ('^' + $Bucket + '_\d{3}\.bin$') } | Sort-Object Name)
if ($chunks.Count -lt 2) { W "NO_CHUNKS abort count=$($chunks.Count)"; exit 2 }
# 防呆：链还在写本桶时禁合并（最新块 <10min 视为在写），除非 -Force
$newest = ($chunks | Sort-Object LastWriteTime)[-1]
if (-not $Force -and ((Get-Date) - $newest.LastWriteTime).TotalMinutes -lt 10) { W "CHAIN_ACTIVE abort newest=$($newest.Name) $($newest.LastWriteTime) (use -Force to override)"; exit 3 }
W "plan: F=$F chunks=$($chunks.Count) first=$($chunks[0].Name)"

$pyOut = & python "$staging\tools\air_ssh.py" "cat ~/.air_backup_staging/$Bucket.sha" 2>&1
$ESHA = ($pyOut -join "`n") -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ } | ForEach-Object { ($_ -split '\s+')[0] } | Where-Object { $_ -match '^[0-9a-f]{64}$' } | Select-Object -First 1
if (-not $ESHA) { W "BAD_ESHA abort"; exit 2 }
W "esha=$ESHA"

if ($DryRun) { W "DRYRUN ok - not merging"; exit 0 }

if (Test-Path $target) { Remove-Item $target -Force }
$out = [IO.File]::Create($target)
try {
  foreach ($c in $chunks) {
    $in = [IO.File]::OpenRead($c.FullName)
    try { $in.CopyTo($out) } finally { $in.Close() }
  }
} finally { $out.Close() }
$sum = ($chunks | Measure-Object Length -Sum).Sum
$len = (Get-Item $target).Length
W "merged len=$len chunks_sum=$sum"
if ($len -ne $sum) { W "LEN_MISMATCH abort"; exit 2 }
# 静态期望字节校验（与 verify_buckets.py EXPECTED 同源）
$EXPECTED = @{ b0=410041742L; b1=7100964957L; b2=11274760305L; b3=8282846746L; b4=14462861548L; b5=1875650556L }  # b1 12-25 重压缩后基线（旧值 7100969647 已废，与 verify_buckets.py 对齐）
if ($EXPECTED[$Bucket] -and $len -ne $EXPECTED[$Bucket]) { W "STATIC_SIZE_MISMATCH len=$len expect=$($EXPECTED[$Bucket]) (继续哈希判定)" }

$WSHA = (Get-FileHash $target -Algorithm SHA256).Hash.ToLower()
if (-not $WSHA) { W "HASH_FAIL abort"; exit 2 }
W "wsha=$WSHA"
if ($WSHA -eq $ESHA) {
  W "SALVAGE_VERIFIED_OK"
  & python "$staging\tools\air_ssh.py" "touch ~/.air_backup_staging/$Bucket.done" 2>&1 | Out-Null
  Remove-Item $chunkDir -Recurse -Force
  if (Test-Path $chunkDir) { W "CHUNK_REMOVE_FAIL (done 已 touch, 残块无害)" } else { W "chunks dir removed, done touched" }
  exit 0
} else {
  W "SALVAGE_MISMATCH"
  exit 1
}
