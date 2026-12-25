# zombie_check.ps1 — Win 侧 tar 接收端僵尸侦测（iter155，048 句柄锁事故固化）
# 僵尸特征：tar.exe 存活 >30min 且其目标目录最新 .bin 的 mtime 停滞 >10min
# （活接收端块时长上限 ~20min；certutil「另一个程序正在使用此文件」= 本工具要抓的东西）
# 用法: pwsh -File tools\airbak\zombie_check.ps1 [-Kill]   # -Kill 只杀被标记为 ZOMBIE 的
param([switch]$Kill)
$Now = Get-Date
$tars = Get-CimInstance Win32_Process -Filter "Name='tar.exe'" -ErrorAction SilentlyContinue
if (-not $tars) { 'NO-TAR-RECEIVERS'; exit 0 }
foreach ($t in $tars) {
  $ageMin = [math]::Round(($Now - $t.CreationDate).TotalMinutes, 1)
  $target = $null
  if ($t.CommandLine -match '-C\s+(\S+)') { $target = $Matches[1] }
  $staleMin = '-'; $newest = ''
  if ($target -and (Test-Path $target)) {
    $n = Get-ChildItem $target -Filter '*.bin' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
    if ($n) { $staleMin = [math]::Round(($Now - $n.LastWriteTime).TotalMinutes, 1); $newest = $n.Name }
  }
  $zombie = ($ageMin -gt 30) -and ($staleMin -eq '-' -or $staleMin -gt 10)
  $tag = if ($zombie) { 'ZOMBIE' } else { 'live' }
  "{0} pid={1} age={2}min newest={3} stale={4}min :: {5}" -f $tag, $t.ProcessId, $ageMin, $newest, $staleMin, $t.CommandLine.Substring(0, [Math]::Min(60, $t.CommandLine.Length))
  if ($zombie -and $Kill) { taskkill /PID $t.ProcessId /T /F | Out-Null; "  -> KILLED $($t.ProcessId)" }
}
