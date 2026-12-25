# board_round.ps1 — 蜂群工人C 态势板单轮采集（只读观察+写板，绝不ssh杀进程/发任务）
# 用法: pwsh -File tools\swarm\board_round.ps1 -Rounds 3 [-IntervalSec 180]
# 状态持久化: .longtask\swarm\board_state.json (跨轮跟踪 CUA 无增长 / pid 缺失 / 轮次)
param([int]$Rounds = 1, [int]$IntervalSec = 180)
$ErrorActionPreference = 'Continue'
$root  = 'D:\tdsh\wow'
$board = Join-Path $root '.longtask\swarm_board.md'
$stateF = Join-Path $root '.longtask\swarm\board_state.json'
$wA = Join-Path $root '.longtask\swarm\workerA.md'
$wB = Join-Path $root '.longtask\swarm\workerB.md'

# ---- 恢复状态 ----
$st = [ordered]@{ round = 0; lastDispatch = -1; noGrowth = 0; pidMiss = 0; lastPid = '' }
if (Test-Path $stateF) { try { $prev = Get-Content $stateF -Raw | ConvertFrom-Json; $st.round=[int]$prev.round; $st.lastDispatch=[int]$prev.lastDispatch; $st.noGrowth=[int]$prev.noGrowth; $st.pidMiss=[int]$prev.pidMiss; $st.lastPid=[string]$prev.lastPid } catch {} }

$rmt = 'ps ax -o pid,time,pcpu,command | grep "MacOS/World of Warcraft" | grep -v grep | head -2 | cut -c1-95; sudo -n lsof -nP -iTCP 2>/dev/null | grep -c 3724; grep -cE "pointer dispatched" /Users/zhaozicheng/.zcode/computer-use/logs/zcode-cua-helper-2026-12-26.jsonl 2>/dev/null'

for ($r = 1; $r -le $Rounds; $r++) {
  $st.round++
  $t0 = Get-Date

  # ---- 1) 游戏线 (SSH, 外层150s超时, 最多2次尝试) ----
  $sshOut = $null; $sshNote = ''
  for ($try = 1; $try -le 2; $try++) {
    $job = Start-Job -ScriptBlock { param($c) Set-Location 'D:\tdsh\wow'; python tools\air_ssh.py $c 2>&1 } -ArgumentList $rmt
    if (Wait-Job $job -Timeout 150) { $sshOut = (Receive-Job $job | Out-String); Remove-Job $job -Force; break }
    Stop-Job $job; Remove-Job $job -Force
    $sshNote = 'AIR-SSH-TIMEOUT'
  }

  # ---- 2) 备份线 (chain_health 只读体检) ----
  $ch = pwsh -File (Join-Path $root 'tools\airbak\chain_health.ps1') 2>&1 | Out-String
  $ch = $ch -replace '\u001b\[[0-9;]*m', ''
  $totalLine = ($ch -split "`n" | Where-Object { $_ -match 'TOTAL' } | Select-Object -First 1)
  $verdict   = ($ch -split "`n" | Where-Object { $_ -match '^\s*→' } | Select-Object -First 1)
  if (-not $totalLine) { $totalLine = 'TOTAL: (无输出)' }
  if (-not $verdict)   { $verdict = '→ (无结论行)' }

  # ---- 解析 SSH 输出 ----
  $pid_ = ''; $cpu = ''; $c3724 = '?'; $dispatch = -1
  if ($sshOut) {
    $lines = ($sshOut -split "`n") | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne '' }
    $nums = @()
    foreach ($l in $lines) {
      if ($l -match 'World of Warcraft') {
        $f = $l -split '\s+'
        if (-not $pid_) { $pid_ = $f[0]; $cpu = $f[2]; $st.lastPid = $pid_ }
      } elseif ($l -match '^\d+$') { $nums += [long]$l }
    }
    if ($nums.Count -ge 2) { $c3724 = $nums[0]; $dispatch = $nums[-1] }
    elseif ($nums.Count -eq 1) { $dispatch = $nums[0] }
  }
  $sshFail = [bool]$sshNote -and ($pid_ -eq '')
  if (-not $sshOut -and $sshNote) { $sshFail = $true }

  # ---- CUA 无增长 / pid 缺失 跟踪 ----
  if ($dispatch -ge 0) {
    if ($st.lastDispatch -ge 0 -and $dispatch -le $st.lastDispatch) { $st.noGrowth++ } else { $st.noGrowth = 0 }
    $st.lastDispatch = $dispatch
  }
  if ($pid_ -eq '' -and -not $sshFail) { $st.pidMiss++ } elseif ($pid_ -ne '') { $st.pidMiss = 0 }

  # ---- 3) 工人A/B 摘要 + 北极星 ----
  $sumA = '(无记录)'; $sumB = '(无记录)'
  $jin = '未'; $jie = '未'; $wan = '未'; $starSrc = 'A无记录'
  foreach ($pair in @(@('A', $wA), @('B', $wB))) {
    $tag = $pair[0]; $f = $pair[1]
    if (Test-Path $f) {
      $tail = (Get-Content $f -Tail 20 -ErrorAction SilentlyContinue) | Where-Object { $_.Trim() -ne '' }
      $one = (($tail | Select-Object -Last 2) -join ' / ')
      if ($one.Length -gt 160) { $one = $one.Substring(0, 160) + '…' }
      if ($tag -eq 'A') { $sumA = $one } else { $sumB = $one }
      if ($tag -eq 'A') {
        $starSrc = 'workerA'
        foreach ($m in @(@('进世界', 'jin'), @('接任务', 'jie'), @('完成任务', 'wan'))) {
          $hits = $tail | Where-Object { $_ -match $m[0] } | Select-Object -Last 1
          if ($hits -and $hits -match ($m[0] + '\s*[=:：]?\s*(已|未|DONE|done|✅)')) {
            $v = $Matches[1]; if ($v -ne '未') { $v = '已' }
            Set-Variable -Name $m[1] -Value $v
          }
        }
      }
    }
  }

  # ---- 4) 告警判定 ----
  $alerts = @()
  if ($sshFail) { $alerts += 'AIR-SSH-TIMEOUT×2(游戏线失联)' }
  if ($pid_ -eq '' -and -not $sshFail) { $alerts += '🚨游戏进程消失' }
  if ($st.noGrowth -ge 3) { $alerts += "🚨CUA连续$($st.noGrowth)轮无增长(dispatch=$($st.lastDispatch))" }

  # ---- 写板 (覆盖, ≤60行) ----
  $L = @()
  $L += "# 蜂群态势板 — 工人C"
  $L += "更新: $($t0.ToString('yyyy-MM-dd HH:mm:ss')) | 轮次 #$($st.round) | 采集$([math]::Round(((Get-Date)-$t0).TotalSeconds))s"
  $L += ""
  $L += "【北极星】进世界=$jin | 接任务=$jie | 完成任务=$wan  (源:$starSrc)"
  if ($sshFail) {
    $L += "【游戏】$sshNote (pid未知; 上一已知pid=$($st.lastPid))"
  } else {
    $L += "【游戏】pid=$pid_ CPU=$cpu% lsof3724=$c3724"
  }
  $dsp = if ($dispatch -ge 0) { $dispatch } else { '?' }
  $L += "【CUA】dispatch=$dsp (无增长轮数:$($st.noGrowth)/3)"
  $L += "【备份】$($totalLine.Trim())"
  $L += "【备份】$($verdict.Trim())"
  $L += "【工人A】$sumA"
  $L += "【工人B】$sumB"
  $L += ""
  if ($alerts.Count) { $L += "【告警】" + ($alerts -join ' | ') } else { $L += "【告警】无" }
  $L += "规则: 只读观察+写板; SSH超时≤2次尝试; 每3轮commit"
  Set-Content -Path $board -Value $L -Encoding utf8
  $st | ConvertTo-Json | Set-Content -Path $stateF -Encoding utf8
  Write-Host ("[round {0}] board written, dispatch={1}, pid={2}, alerts={3}" -f $st.round, $dsp, $pid_, ($alerts -join '|'))

  # ---- 5) 每3轮 commit ----
  if ($st.round % 3 -eq 0) {
    git -C $root add .longtask\swarm_board.md 2>&1 | Out-Null
    git -C $root commit --quiet -m "swarm board update" 2>&1 | Out-Null
    Write-Host "[round $($st.round)] committed"
  }

  if ($r -lt $Rounds) { Start-Sleep -Seconds $IntervalSec }
}
