# chain_health.ps1 — chain3 一体化只读体检（iter207）
# 一把跑：看板 → 看守新鲜度 → 僵尸接收端 → 实测速率 → 在飞半块直测 → 结论（OK / 该动手做什么）
# 用法: pwsh -File tools\airbak\chain_health.ps1     （零 ssh、只读、不写任何文件）
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$now = Get-Date
$advice = @()

"### 1) 看板"
$board = pwsh -File "$PSScriptRoot\bucket_status.ps1"
$board | Where-Object { $_ -match 'b2|watcher|⚠' }
if ($board -match 'WATCHER-LAG') {
  $advice += '看守冻结(lag>5min) -> 精确匹配查活进程: Get-CimInstance Win32_Process | ? { $_.CommandLine -match "watch_chain3\.ps1" -and $_.CommandLine -match "-File" -and $_.CommandLine -notmatch "-Command" }；无则单挂: Start-Process pwsh -WindowStyle Hidden -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","D:\tdsh\wow\tools\airbak\watch_chain3.ps1"'
}

"### 2) 僵尸接收端"
$z = pwsh -File "$PSScriptRoot\zombie_check.ps1" 2>&1
$z | ForEach-Object { "$_" }
if ($z -match 'ZOMBIE') { $advice += 'ZOMBIE-FOUND -> pwsh -File tools\airbak\zombie_check.ps1 -Kill' }

"### 3) 在飞半块直测（板面有 ~1min 滞后）"
$chunks = Get-ChildItem (Join-Path $dest 'chunks\b2') -Filter '*.bin' -File -ErrorAction SilentlyContinue
$fly = $chunks | Where-Object { $_.Length -lt 100663296 } | Sort-Object Name | Select-Object -Last 1
if ($fly) {
  $stale = [math]::Round(($now - $fly.LastWriteTime).TotalMinutes, 1)
  "在飞: $($fly.Name) len=$($fly.Length) stale=${stale}min"
  if ($fly.Length -eq 0) { if ($stale -gt 16) { $advice += "0字节占位 stale>16min -> L1 短探针 ssh 看链日志" } else { '0 字节=ramp 窗内（5-7min 首字节）→ 不动' } }
  elseif ($stale -gt 16) { $advice += "半块 stale>16min -> L1 短探针: python tools\air_ssh.py 'tail -4 .../airbak_chain3.log'" }
  elseif ($stale -gt 8) { '半块 stale>8min（弱相慢行，未到 L1）→ 继续守' }
  else { '在飞正常（<8min）→ 不动' }
} else { '当前无在飞半块（块间空窗或已合并）' }

"### 4) 实测速率"
pwsh -File "$PSScriptRoot\eta_report.ps1" | Select-String 'TOTAL|实测|ETA\('

"### 5) 结论"
if ($advice.Count) { $advice | ForEach-Object { "→ $_" } } else { '→ OK：一切正常，保持守候（只测不写）' }

"### 6) 自动记账（仅跃迁时写账）"
pwsh -File "$PSScriptRoot\auto_journal.ps1"
