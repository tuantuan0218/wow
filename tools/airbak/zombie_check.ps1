# zombie_check.ps1 — Win 侧 tar 接收端僵尸侦测（iter155，048 句柄锁事故固化）
# 僵尸特征（iter156 实证修订：接收端 tar 是长活的，一链一 tar 跨块流式，age 不能当僵尸判据）
# 真·僵尸 = ① 同目标目录 tar 数 >1（互锁/互写，今晚 048 事故态）或 ② 最新 .bin 停滞 >20min（超 L1 死线）
# 用法: pwsh -File tools\airbak\zombie_check.ps1 [-Kill]   # -Kill 只杀被标记为 ZOMBIE 的
param([switch]$Kill)
$Now = Get-Date
$tars = Get-CimInstance Win32_Process -Filter "Name='tar.exe'" -ErrorAction SilentlyContinue
if (-not $tars) { 'NO-TAR-RECEIVERS'; exit 0 }
$byTarget = @{}
foreach ($t in $tars) { if ($t.CommandLine -match '-C\s+(\S+)') { $k = $Matches[1].ToLower(); if (-not $byTarget[$k]) { $byTarget[$k] = @() }; $byTarget[$k] += $t } }
foreach ($t in $tars) {
  $ageMin = [math]::Round(($Now - $t.CreationDate).TotalMinutes, 1)
  $target = $null
  if ($t.CommandLine -match '-C\s+(\S+)') { $target = $Matches[1] }
  $staleMin = '-'; $newest = ''
  if ($target -and (Test-Path $target)) {
    $n = Get-ChildItem $target -Filter '*.bin' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($n) { $staleMin = [math]::Round(($Now - $n.LastWriteTime).TotalMinutes, 1); $newest = $n.Name }
  }
  $dup = ($target -and $byTarget[$target.ToLower()].Count -gt 1)
  $zombie = $dup -or (($staleMin -ne '-') -and ($staleMin -gt 20))
  $tag = if ($zombie) { 'ZOMBIE' } else { 'live' }
  "{0} pid={1} age={2}min newest={3} stale={4}min dup={5} :: {6}" -f $tag, $t.ProcessId, $ageMin, $newest, $staleMin, $dup, $t.CommandLine.Substring(0, [Math]::Min(60, $t.CommandLine.Length))
  if ($zombie -and $Kill) { taskkill /PID $t.ProcessId /T /F | Out-Null; "  -> KILLED $($t.ProcessId)" }
}
