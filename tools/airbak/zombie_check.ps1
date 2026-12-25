# zombie_check.ps1 — Win 侧 tar 接收端僵尸侦测（iter155，048 句柄锁事故固化）
# 僵尸特征（iter156 实证修订：接收端 tar 按**块/try 短命**——19652@048try1、21956@try2、23108@053 三点同刻对应块起点；未观测到跨块）
# 真·僵尸 = ① 同目标目录 tar 数 >1 时最老者（互锁/互写，今晚 048 事故态；活流让 wpush 自续）或 ② 单 tar 且最新 .bin 停滞 >20min（超 L1 死线）
# 用法: pwsh -File tools\airbak\zombie_check.ps1 [-Kill]   # -Kill 只杀被标记为 ZOMBIE 的
param([switch]$Kill)
$Now = Get-Date
$tars = Get-CimInstance Win32_Process -Filter "Name='tar.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match '\s-xf\s+-\s' }  # iter207: 只认流式接收端（-xf - 从 stdin），排掉 -xzf 类解包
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
  $oldestInDup = $dup -and (($byTarget[$target.ToLower()] | Sort-Object CreationDate | Select-Object -First 1).ProcessId -eq $t.ProcessId)
  $zombie = $oldestInDup -or (($staleMin -ne '-') -and ($staleMin -gt 20))
  $tag = if ($zombie) { 'ZOMBIE' } else { 'live' }
  "{0} pid={1} age={2}min newest={3} stale={4}min dup={5} :: {6}" -f $tag, $t.ProcessId, $ageMin, $newest, $staleMin, $dup, $t.CommandLine.Substring(0, [Math]::Min(60, $t.CommandLine.Length))
  if ($zombie -and $Kill) { taskkill /PID $t.ProcessId /T /F | Out-Null; "  -> KILLED $($t.ProcessId)" }
}
