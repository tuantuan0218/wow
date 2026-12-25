# chunk_hash_check.ps1 — 单块哈希对拍（Mac 源 dd|shasum ↔ Win J: Get-FileHash）
# 动机（iter332 实锤）：bucket_status 只按长度计块，满尺寸坏块（零壳）看不出来；本脚本是那条教训的固化。
# 用法: pwsh -File tools\airbak\chunk_hash_check.ps1 -Bucket b2 -Chunk 85
param([Parameter(Mandatory=$true)][string]$Bucket, [Parameter(Mandatory=$true)][int]$Chunk)
$ErrorActionPreference = 'Continue'
$map = @{ b0='b0_misc.tar.gz'; b1='b1_universe.tar.gz'; b2='b2_music_logic.tar.gz'; b3='b3_desktop_rest.tar.gz'; b4='b4_pgm.tar.gz'; b5='b5_downloads_rest.tar.gz' }
$src = '/Users/zhaozicheng/.air_backup_staging/' + $map[$Bucket]
$name = "${Bucket}_$('{0:d3}' -f $Chunk).bin"
$local = "J:\AirBackup\b20261223\chunks\$Bucket\$name"
if (-not (Test-Path $local)) { "$name LOCAL-MISSING"; exit 2 }
$skip = ($Chunk - 1) * 96
$rcmd = "dd if=$src bs=1048576 skip=$skip count=96 2>/dev/null | shasum -a 256 | cut -d' ' -f1"
$mac = ((python tools\air_ssh.py $rcmd 2>$null) -join '').Trim().ToLower()
$h = (Get-FileHash $local -Algorithm SHA256).Hash.ToLower()
$len = (Get-Item $local).Length
if (($mac -match '^[0-9a-f]{64}$') -and ($h -eq $mac)) { "$name MATCH-OK len=$len"; exit 0 }
"$name MISMATCH len=$len win=$h mac=$mac"
exit 1
