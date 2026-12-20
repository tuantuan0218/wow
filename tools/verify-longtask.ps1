# verify-longtask.ps1 — 长程工作流可执行验收（复用 p=np v2 模板）
# exit 0 = 绿（9 项全过）；exit 1 = 红。运行时日志豁免（*.log/*.err/*.stop 已在 .gitignore）。
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$fail = New-Object System.Collections.Generic.List[string]
function Check($name, $ok, $detail = '') {
    if ($ok) { Write-Host "[ok]   $name" }
    else { Write-Host "[FAIL] $name  $detail"; $script:fail.Add($name) | Out-Null }
}

# 1 快照存在且 ≤120 行
Check 'current.md 存在' (Test-Path '.longtask/current.md')
$lines = 0
if (Test-Path '.longtask/current.md') { $lines = (Get-Content '.longtask/current.md' -Encoding UTF8 | Measure-Object -Line).Lines }
Check 'current.md ≤120 行（快照上限）' ($lines -gt 0 -and $lines -le 120) "实际 $lines 行"

# 2 单活节要素齐全
$txt = ''
if (Test-Path '.longtask/current.md') { $txt = Get-Content '.longtask/current.md' -Raw -Encoding UTF8 }
foreach ($k in '最终目标', '当前状态', '当前阻塞点', '下一条具体行动', '验收方法', '恢复顺序') {
    Check "current.md 含「$k」" ($txt.Contains($k))
}

# 3 陈旧指令消毒：v1 的作废行动标记不得回流入快照
Check 'current.md 无陈旧「唯一待办」行动' (-not ($txt -match '唯一待办'))

# 4 账本存在
Check 'progress.md 存在' (Test-Path '.longtask/progress.md')

# 5 项目级 AGENTS.md 存在
Check '项目级 AGENTS.md 存在' (Test-Path 'AGENTS.md')

# 6 v1 全文已归档
$arch = Get-ChildItem '.longtask/archive/current-*-v1.md' -ErrorAction SilentlyContinue
Check 'v1 全文已归档 .longtask/archive/' ($null -ne $arch -and @($arch).Count -ge 1)

# 7 vault 交接存在（第二大脑，独立仓库）
Check 'vault 本项目交接存在' (Test-Path 'I:\Obsidian\vaults\第二大脑\02-Projects\wow-CD真值根因修复-20261207.md')

# 8 git 工作区净（运行时产物已被 .gitignore 豁免）
$dirty = @()
try { $dirty = @(git status --porcelain 2>$null) } catch {}
Check 'git 工作区净' ($dirty.Count -eq 0) (($dirty -join '; '))

# 9 无停机旗标残留（存在即产线进程启动即退）
$stops = Get-ChildItem 'tools/*.stop' -ErrorAction SilentlyContinue
Check '无 tools/*.stop 旗标残留' (@($stops).Count -eq 0) (($stops.Name -join ', '))

if ($fail.Count -eq 0) { Write-Host 'VERIFY: PASS (9/9)'; exit 0 }
else { Write-Host "VERIFY: FAIL（$($fail.Count) 项）：$($fail -join '；')"; exit 1 }
