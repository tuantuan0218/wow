# auto_journal.ps1 — 状态跃迁自动记账（iter241）
# 只在跃迁时追加 progress 行：块落地 / 桶合并(FILE-PRESENT) / 看守 lag>5min / 僵尸 / 在飞 stale>16min
# 状态存 .longtask/chain_state.json（无跃迁则静默不写）
# 用法: pwsh -File tools\airbak\auto_journal.ps1 [-Commit]
param([switch]$Commit)
$ErrorActionPreference = 'Continue'
$root = 'D:\tdsh\wow'
$dest = 'J:\AirBackup\b20261223'
$stateF = Join-Path $root '.longtask\chain_state.json'
$logF = Join-Path $root '.longtask\progress.md'
$now = Get-Date
$state = @{ b2_chunks = -1; b2_full = $false; b3_full = $false; b4_full = $false; watcher_lag_alert = $false; zombie = $false; inflight_stale_alert = $false; ts = '' }
if (Test-Path $stateF) { try { $j = Get-Content $stateF -Raw | ConvertFrom-Json; foreach ($k in @($state.Keys)) { if ($null -ne $j.$k) { $state[$k] = $j.$k } } } catch { } }
$events = @()

# b2 状态
$ch = @(Get-ChildItem (Join-Path $dest 'chunks\b2') -Filter '*.bin' -File -ErrorAction SilentlyContinue)
$full = @($ch | Where-Object { $_.Length -eq 100663296 })
$cnt = $full.Count
if ($cnt -gt $state.b2_chunks -and $state.b2_chunks -ge 0) { $events += "b2 块落地: $($state.b2_chunks) -> $cnt（满块数）" }
$state.b2_chunks = $cnt
foreach ($b in @('b2', 'b3', 'b4')) {
  $f = Get-ChildItem $dest -Filter ($b + '_*.tar.gz') -File -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($f -and -not $state["$($b)_full"]) { $state["$($b)_full"] = $true; $events += "$b 桶合并完成: $($f.Name) $($f.Length) 字节 → 立刻跑 preverify_local -Bucket $b" }
}

# 看守 lag
$wl = Join-Path $root '.longtask\chain3_watch.log'
if (Test-Path $wl) {
  $t = Get-Content $wl | Where-Object { $_ -match '^\d{2}-\d{2} \d{2}:\d{2}:\d{2} ' } | Select-Object -Last 1
  if ($t -match '^(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})') {
    $last = [datetime]::ParseExact("2026-$($matches[1])-$($matches[2]) $($matches[3]):$($matches[4]):$($matches[5])", 'yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
    $lag = ($now - $last).TotalMinutes
    if ($lag -gt 5 -and -not $state.watcher_lag_alert) { $state.watcher_lag_alert = $true; $events += "看守 lag=$([math]::Round($lag,1))min（>5 冻结线）→ 精确匹配查活/重挂" }
    elseif ($lag -le 5 -and $state.watcher_lag_alert) { $state.watcher_lag_alert = $false; $events += '看守恢复（lag<=5min）' }
  }
}

# 在飞 stale
$fly = $ch | Where-Object { $_.Length -lt 100663296 } | Sort-Object Name | Select-Object -Last 1
if ($fly) {
  $stale = ($now - $fly.LastWriteTime).TotalMinutes
  if ($stale -gt 16 -and -not $state.inflight_stale_alert) { $state.inflight_stale_alert = $true; $events += "在飞 $($fly.Name) stale=$([math]::Round($stale,1))min（>16 L1 线）→ 短探针 ssh 看链日志" }
  elseif ($stale -le 16 -and $state.inflight_stale_alert) { $state.inflight_stale_alert = $false; $events += "在飞恢复（$($fly.Name) stale<=16min）" }
}

$state.ts = $now.ToString('s')
$state | ConvertTo-Json | Set-Content $stateF -Encoding UTF8
if ($events.Count) {
  $line = "`n- [" + $now.ToString('MM-dd HH:mm') + "] auto_journal: " + ($events -join ' | ')
  Add-Content $logF $line -Encoding UTF8
  $events | ForEach-Object { "EVENT: $_" }
  if ($Commit) { git -C $root add .longtask/progress.md .longtask/chain_state.json 2>$null; git -C $root commit -m ("auto_journal: " + ($events -join '; ')) --quiet }
} else { 'NO-TRANSITION (silent)' }
