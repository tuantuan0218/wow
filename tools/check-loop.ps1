# check-loop.ps1 — loop 门禁：pytest + preflight + SCORE 基线门
# SCORE = pytest 通过数。低于 tools/.score_baseline 基线 → exit 1（带病，禁 commit）。
# 等于或高于基线 → 更新基线，exit 0。末行打印 "SCORE: <通过数>"。
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONUTF8 = '1'

# 1) pytest
$pytestOut = & python -m pytest tests -q --tb=no -p no:cacheprovider 2>&1
$pytestExit = $LASTEXITCODE
$pytestOut | ForEach-Object { Write-Host $_ }
if ($pytestExit -ne 0) {
    Write-Host "SCORE: 0"
    exit 1
}

# 2) 从 pytest 汇总行解析通过数
$passed = $null
foreach ($line in ($pytestOut | Select-Object -Last 10)) {
    if ($line -match '=\s*(\d+)\s+passed') { $passed = [int]$Matches[1] }
    elseif ($line -match '(\d+)\s+passed' -and $null -eq $passed) { $passed = [int]$Matches[1] }
}
if ($null -eq $passed) {
    Write-Host "[check-loop] FAIL: 无法从 pytest 输出解析通过数"
    Write-Host "SCORE: 0"
    exit 1
}

# 3) preflight
& python tools\preflight.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "[check-loop] FAIL: prelight exit $LASTEXITCODE"
    Write-Host "SCORE: $passed"
    exit 1
}

# 4) SCORE 基线门
$baselineFile = Join-Path $PSScriptRoot '.score_baseline'
$baseline = $null
if (Test-Path $baselineFile) {
    $raw = (Get-Content $baselineFile -Raw).Trim()
    if ($raw -match '^\d+$') { $baseline = [int]$raw }
}
if ($null -eq $baseline) {
    Set-Content -Path $baselineFile -Value "$passed" -NoNewline
    Write-Host "[check-loop] 基线初始化: $passed"
    $baseline = $passed
}
if ($passed -lt $baseline) {
    Write-Host "[check-loop] FAIL: SCORE $passed < 基线 $baseline（回落，先修复再继续）"
    Write-Host "SCORE: $passed"
    exit 1
}
if ($passed -gt $baseline) {
    Set-Content -Path $baselineFile -Value "$passed" -NoNewline
    Write-Host "[check-loop] 基线上调: $baseline -> $passed"
}
Write-Host "[check-loop] OK: SCORE $passed >= 基线 $baseline"
Write-Host "SCORE: $passed"
exit 0
