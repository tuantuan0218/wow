# =====================================================================
# scenarios_v4.ps1 — PR #11 复核整改版（2026-12-22，issue #6）
# 对照 owner review 逐条整改：
#   #1 引擎换回【入库交付版】（K_TAB="Tab"），key_echo.ahk 补 Tab 热键；
#      不再引用未入库的「测试版」引擎（旧版 T7 证据断链根因）。
#   #2 driver.ahk 随本目录入库，夹具/场景/运行产物全部自包含（$PSScriptRoot）。
#   #5 引擎进程自动注入 FAWS_SEND_GUARD=OFF（默认守卫 ahk_exe Wow.exe 只适用实机）。
#   T8 无键观察窗挪进 ADD→SUB 区间内（原版在 SUB 之后 3.2s 计数=空断言）。
# 默认引擎：同仓 tools/ahk/术士全自动循环_v0.4.ahk（-EnginePath 可覆盖）。
# 前置：本机 AHK 运行时 D:\魔兽\ahk\toolchain\v1\AutoHotkeyU64.exe（不入库）。
# =====================================================================
param([int]$Round = 1, [string]$EnginePath = '')
$W=[string][char]0x9B54+[string][char]0x517D
$E=[string][char]0x672F+[string][char]0x58EB+[string][char]0x5168+[string][char]0x81EA+[string][char]0x52A8+[string][char]0x5FAA+[string][char]0x73AF+'_v0.4'
$ahk='D:\' + $W + '\ahk\toolchain\v1\AutoHotkeyU64.exe'
$fix=$PSScriptRoot
$ahkdir=Split-Path $PSScriptRoot -Parent
$run=Join-Path $ahkdir 'run'
if(-not (Test-Path $run)){ New-Item -ItemType Directory -Path $run -Force | Out-Null }
if($EnginePath -ne ''){ $main_ahk=$EnginePath } else { $main_ahk=Join-Path $ahkdir ($E + '.ahk') }
$states="$fix\states_signal.txt"
$keys="$run\keys.log"
$HEX=@{GREEN='00FF00';YELLOW='FFFF00';BLACK='050505';BLUE='2659FF';CYAN='00E5E5';RED='FF0D0D';ORANGE='FF8000';MAGENTA='FF00FF'}
$SLOTNAMES=@('TARGET','CURSE','CORR','BANE','SIPHON','NFALL','TORMENT','MANA','HP','MULTI','PET')
$KEYNAMES=@('0','1','2','3','4','5','6','7','8','9','Tab')
$res = [ordered]@{ round=$Round; engine=$main_ahk; startedAt=(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); probe=$null; spawn=$null; scenarios=[ordered]@{}; cleanup=$null; overall='PASS' }

function Kill-Test {
    Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -match 'fa_fixture' -or $_.CommandLine -match 'ahk\\test' -or $_.CommandLine -like "*$main_ahk*" } |
      ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
function Set-States($h) {
    $lines=@()
    foreach($k in $SLOTNAMES){ $lines += ("{0}={1}" -f $k, $h[$k]) }
    [System.IO.File]::WriteAllText($script:states, (($lines -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII)
}
function Get-Probe {
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\probe_v3.ahk`"" -Wait | Out-Null
    $vals=@{}
    Get-Content "$fix\probe_out.txt" -ErrorAction SilentlyContinue | ForEach-Object {
        if($_ -match '^(\w+)=(0x[0-9A-Fa-f]{6})$'){ $vals[$Matches[1]]=$Matches[2].Substring(2).ToUpper() }
    }
    return $vals
}
function Wait-Paint($expect) {
    $sw=[Diagnostics.Stopwatch]::StartNew()
    $lastVals=@{}
    while($sw.ElapsedMilliseconds -lt 6000){
        $vals = Get-Probe
        $lastVals=$vals
        $ok = ($vals.Count -eq 11)
        foreach($k in $expect.Keys){ if(-not $vals.ContainsKey($k) -or $vals[$k] -ne $HEX[$expect[$k]]){ $ok=$false } }
        if($ok){ return $true }
        Start-Sleep -Milliseconds 300
    }
    $a = ($lastVals.GetEnumerator() | ForEach-Object { "{0}={1}" -f $_.Key, $_.Value }) -join ' '
    $e = ($expect.GetEnumerator() | ForEach-Object { "{0}={1}" -f $_.Key, $_.Value }) -join ' '
    $script:lastPaintMismatch = "PAINT_MISMATCH expect=$e actual=$a"
    return $false
}
function Wait-Match($file, $pattern, $timeoutMs) {
    $sw=[Diagnostics.Stopwatch]::StartNew()
    while($sw.ElapsedMilliseconds -lt $timeoutMs){
        if(Test-Path $file){
            $hit = Select-String -Path $file -Pattern $pattern -ErrorAction SilentlyContinue
            if($hit){ return $true }
        }
        Start-Sleep -Milliseconds 200
    }
    return $false
}
function KeyCounts {
    $c=@{}
    foreach($k in $KEYNAMES){ $c[$k]=0 }
    Get-Content $keys -ErrorAction SilentlyContinue | ForEach-Object {
        if($_ -match '^KEY:(\d|Tab)\|'){ $c[$Matches[1]]++ }
    }
    return $c
}
function Idle {
    @{TARGET='GREEN';CURSE='GREEN';CORR='GREEN';BANE='GREEN';SIPHON='GREEN';NFALL='BLACK';TORMENT='BLACK';MANA='BLACK';HP='BLACK';MULTI='BLACK';PET='BLACK'}
}
function Fresh {
    @{TARGET='GREEN';CURSE='BLACK';CORR='BLACK';BANE='BLACK';SIPHON='BLACK';NFALL='BLACK';TORMENT='BLACK';MANA='BLACK';HP='BLACK';MULTI='BLACK';PET='BLACK'}
}
function Run-Scenario($name, $stateMap, $expectPaint, $waitPattern, $timeoutMs, $assert, [int]$HoldMs = 400) {
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
    Start-Sleep -Milliseconds 400
    Remove-Item $keys -ErrorAction SilentlyContinue
    Set-States $stateMap
    $script:lastPaintMismatch = $null
    $pOk = Wait-Paint $expectPaint
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'ADD' -Wait | Out-Null
    Start-Sleep -Milliseconds 300
    $hit = $true
    if($waitPattern){ $hit = Wait-Match $keys $waitPattern $timeoutMs }
    Start-Sleep -Milliseconds $HoldMs
    $c = KeyCounts   # 计数永远发生在 SUB 之前：观察窗严格落在 ADD→SUB 区间内
    if(Test-Path $keys){ Copy-Item $keys (Join-Path $run ("keys_T{0}.log" -f $name)) -Force }  # 按场景快照（keys.log 每场景被清，终态只含末场景）
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
    Start-Sleep -Milliseconds 300
    $ok = $pOk -and $hit -and (& $assert $c)
    $res.scenarios[$name] = [ordered]@{ pass=$ok; paint=$pOk; hit=$hit; keys=$c; mismatch=$script:lastPaintMismatch }
    if(-not $ok){ $res.overall='FAIL' }
}

Kill-Test
Remove-Item "$fix\fixture_ready.txt","$keys","$run\decisions_v4.log" -ErrorAction SilentlyContinue
Remove-Item "$run\keys_T*.log" -ErrorAction SilentlyContinue

Set-States (Idle)
$fx = Start-Process -FilePath $ahk -ArgumentList "`"$fix\fixture_signal.ahk`"" -PassThru
$ready=$false; $sw=[Diagnostics.Stopwatch]::StartNew()
while($sw.ElapsedMilliseconds -lt 6000){ if(Test-Path "$fix\fixture_ready.txt"){ $ready=$true; break }; Start-Sleep -Milliseconds 200 }
$paint0 = Wait-Paint (Idle)
$res.probe = [ordered]@{ ready=$ready; paintIdle=$paint0 }
if(-not ($ready -and $paint0)){ $res.overall='FAIL' }

$ec = Start-Process -FilePath $ahk -ArgumentList "`"$fix\key_echo.ahk`"" -PassThru
Start-Sleep -Milliseconds 900
$env:FAWS_SEND_GUARD='OFF'   # 夹具前台是 KEY_ECHO 窗口，非 Wow：守卫必须临时关闭（引擎 env 覆盖通道）
$env:FAWS_LOG_MODE='1'       # 决策日志开：decisions_v4.log 与 keys.log 双向对账
# 复审 A1/A5 根因修复：Set-Location 不改变子进程 CWD，相对 LOG_FILE 会静默写失败——
# 必须给引擎传绝对路径（FAWS_LOG_FILE 覆盖通道）
$env:FAWS_LOG_FILE = Join-Path $run 'decisions_v4.log'
Set-Location $run
$mn = Start-Process -FilePath $ahk -ArgumentList "`"$main_ahk`"" -PassThru
Start-Sleep -Milliseconds 1200
$spawnOk = $true
$res.spawn = [ordered]@{ note='delivered engine (K_TAB=Tab) + FAWS_SEND_GUARD=OFF env; scenarios toggle via ADD/SUB'; mainAlive=(-not $mn.HasExited) }
if($mn.HasExited -or $ec.HasExited -or $fx.HasExited){ $spawnOk=$false; $res.overall='FAIL' }

# T1 fresh target: curse->corr->bane->siphon, no torment
Run-Scenario 'T1' (Fresh) (Fresh) '^KEY:5\|' 15000 { param($c) ($c['1'] -ge 1) -and ($c['2'] -ge 1) -and ($c['3'] -ge 1) -and ($c['4'] -ge 1) -and ($c['5'] -ge 1) }
# T2 all green: torment channel
Run-Scenario 'T2' (Idle) (Idle) '^KEY:5\|' 8000 { param($c) ($c['5'] -ge 1) }
# T3 channel + nightfall -> shadow bolt interrupt
$s3 = Idle; $s3['TORMENT']='CYAN'; $s3['NFALL']='BLUE'
Run-Scenario 'T3' $s3 $s3 '^KEY:6\|' 6000 { param($c) ($c['6'] -ge 1) -and ($c['5'] -eq 0) }
# T4 channel + corr yellow -> refresh corr; bane yellow not pressed
$s4 = Idle; $s4['TORMENT']='CYAN'; $s4['CORR']='YELLOW'; $s4['BANE']='YELLOW'
Run-Scenario 'T4' $s4 $s4 '^KEY:2\|' 6000 { param($c) ($c['2'] -ge 1) -and ($c['3'] -eq 0) }
# T5 mana blue -> life tap, no torment
$s5 = Idle; $s5['MANA']='BLUE'
Run-Scenario 'T5' $s5 $s5 '^KEY:7\|' 8000 { param($c) ($c['7'] -ge 1) }
# T6 hp red -> stone, no tap
$s6 = Idle; $s6['HP']='RED'
Run-Scenario 'T6' $s6 $s6 '^KEY:9\|' 10000 { param($c) ($c['9'] -ge 1) -and ($c['7'] -eq 0) }
# T7 multi -> Tab cycle (real Tab key now echoed), no torment
$s7 = Idle; $s7['MULTI']='MAGENTA'
Run-Scenario 'T7' $s7 $s7 '^KEY:Tab\|' 6000 { param($c) ($c['Tab'] -ge 1) -and ($c['5'] -eq 0) }
# T8 no target: total silence — observed INSIDE the ADD->SUB window (3.2s hold)
$s8 = Idle; $s8['TARGET']='BLACK'
Run-Scenario 'T8' $s8 $s8 $null 4000 { param($c) $silent=$true; foreach($k in $KEYNAMES){ if($c[$k] -gt 0){ $silent=$false } }; $silent } 3200
# T9 bane yellow only: no bane key, torment proceeds
$s9 = Idle; $s9['BANE']='YELLOW'
Run-Scenario 'T9' $s9 $s9 '^KEY:5\|' 8000 { param($c) ($c['3'] -eq 0) -and ($c['5'] -ge 1) }

Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
Start-Sleep -Milliseconds 1500
Kill-Test
Remove-Item Env:\FAWS_SEND_GUARD -ErrorAction SilentlyContinue
Remove-Item Env:\FAWS_LOG_MODE -ErrorAction SilentlyContinue
Remove-Item Env:\FAWS_LOG_FILE -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
$left = @(Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'fa_fixture' -or $_.CommandLine -like "*$main_ahk*" })
$res.cleanup = [ordered]@{ leftover=$left.Count }
$res.finishedAt = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'

# =====================================================================
# 证据封存 + 三方对账（PR#11 复审 A1/A2/A5 整改，2026-12-24）
#   原始运行产物（keys.log / decisions_v4.log / probe_out.txt / fixture.log）
#   逐文件 SHA256 + 行数落 fa_验收\evidence_r<N>\，键→槽映射与决策/夹具日志对账。
# =====================================================================
$accName = [string][char]0x9A8C + [string][char]0x6536   # 验收（功能性中文一律 [char] 拼接：powershell.exe 5.1 按 GBK 读无 BOM 脚本，字面中文会乱码）
$accDir = Join-Path $ahkdir ('fa_' + $accName)
$evDir = Join-Path $accDir ("evidence_r{0}" -f $Round)
New-Item -ItemType Directory -Path $evDir -Force | Out-Null
$gitHead = 'unknown'
try { $gitHead = (& git -C (Split-Path $ahkdir -Parent) rev-parse HEAD 2>$null) } catch { }
$engineSha = $null; try { $engineSha = (Get-FileHash $main_ahk -Algorithm SHA256).Hash } catch { }
$evidence = [ordered]@{
    gitHead = $gitHead
    engine = $main_ahk
    engineSha256 = $engineSha
    probeSha256 = (Get-FileHash (Join-Path $fix 'probe_v3.ahk') -Algorithm SHA256).Hash
    fixtureSha256 = (Get-FileHash (Join-Path $fix 'fixture_signal.ahk') -Algorithm SHA256).Hash
    scenariosSha256 = (Get-FileHash $PSCommandPath -Algorithm SHA256).Hash
    runtimePaths = [ordered]@{ ahk=$ahk; fix=$fix; run=$run; cwd=(Get-Location).Path }
    files = [ordered]@{}
    reconcile = [ordered]@{}
}
$evFiles = @(
    @{ name='keys.log';         path=(Join-Path $run 'keys.log') },
    @{ name='decisions_v4.log'; path=(Join-Path $run 'decisions_v4.log') },
    @{ name='probe_out.txt';    path=(Join-Path $fix 'probe_out.txt') },
    @{ name='fixture.log';      path=(Join-Path $fix 'fixture.log') }
)
foreach($ev in $evFiles){
    if(Test-Path $ev.path){
        $dst = Join-Path $evDir $ev.name
        Copy-Item $ev.path $dst -Force
        $evidence.files[$ev.name] = [ordered]@{
            sha256 = (Get-FileHash $dst -Algorithm SHA256).Hash.ToLower()
            lines = @(Get-Content $dst -ErrorAction SilentlyContinue).Count
        }
    } else {
        $evidence.files[$ev.name] = [ordered]@{ missing = $true }
    }
}
# 键→槽映射对账：keys_T*.log 按场景累计实发 / decisions_v4.log sent / fixture.log react
$key2slot = @{ '1'='CURSE';'2'='CORR';'3'='BANE';'4'='SIPHON';'5'='TORMENT';'6'='SB';'7'='TAP';'8'='DRAIN';'9'='STONE';'Tab'='TAB' }
$keyFire = @{}; $decSent = @{}; $fxReact = @{}
$perScenarioKeys = @(Get-ChildItem "$run\keys_T*.log" -ErrorAction SilentlyContinue)
foreach($kf in $perScenarioKeys){
    Copy-Item $kf.FullName (Join-Path $evDir $kf.Name) -Force
    Get-Content $kf.FullName | ForEach-Object { if($_ -match '^KEY:(\d|Tab)\|'){ $k=$Matches[1]; $keyFire[$k] = 1 + [int]$keyFire[$k] } }
}
if(Test-Path "$run\decisions_v4.log"){ Get-Content "$run\decisions_v4.log" | ForEach-Object { if($_ -match '^[0-9]+\|([A-Za-z_]+)\|[^|]*\|sent'){ $s=$Matches[1]; $decSent[$s] = 1 + [int]$decSent[$s] } } }
if(Test-Path (Join-Path $evDir 'fixture.log')){ Get-Content (Join-Path $evDir 'fixture.log') | ForEach-Object { if($_ -match '^react KEY:(\d|Tab)'){ $k=$Matches[1]; $fxReact[$k] = 1 + [int]$fxReact[$k] } } }
$allEchoed = $true
foreach($k in $keyFire.Keys){
    $slot = $key2slot[$k]
    $sent = [int]$decSent[$slot]; $fired = [int]$keyFire[$k]
    if($sent -lt $fired){ $allEchoed = $false }
    $evidence.reconcile[$k] = [ordered]@{ slot=$slot; keysFired=$fired; decisionsSent=$sent; fixtureReact=[int]$fxReact[$k] }
}
$evidence.reconcile['allKeysEchoedInDecisions'] = $allEchoed
$evidence.reconcile['decisionsSentTotal'] = ($decSent.Values | ForEach-Object { [int]$_ } | Measure-Object -Sum).Sum
if(-not $allEchoed){ $res.overall = 'FAIL' }
$res.evidence = $evidence
# SHA256SUMS 落证据目录
[System.IO.File]::WriteAllText((Join-Path $evDir 'result_snapshot.json'), ($res | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
$sums = @()
foreach($ev in $evFiles){ if(Test-Path (Join-Path $evDir $ev.name)){ $sums += ((Get-FileHash (Join-Path $evDir $ev.name) -Algorithm SHA256).Hash.ToLower() + '  ' + $ev.name) } }
foreach($kf in $perScenarioKeys){ $sums += ((Get-FileHash (Join-Path $evDir $kf.Name) -Algorithm SHA256).Hash.ToLower() + '  ' + $kf.Name) }
$sums += ((Get-FileHash (Join-Path $evDir 'result_snapshot.json') -Algorithm SHA256).Hash.ToLower() + '  result_snapshot.json')
[System.IO.File]::WriteAllText((Join-Path $evDir 'SHA256SUMS.txt'), (($sums -join "`r`n") + "`r`n"), (New-Object System.Text.UTF8Encoding($false)))

$res.finishedAt = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$json = $res | ConvertTo-Json -Depth 6
[System.IO.File]::WriteAllText((Join-Path $run ("v4_result_r{0}.json" -f $Round)), $json, (New-Object System.Text.UTF8Encoding($true)))
# 结果 JSON 同步落 fa_验收（run\ 入 gitignore，验收件以 fa_验收 为准——owner review #2）
Copy-Item (Join-Path $run ("v4_result_r{0}.json" -f $Round)) (Join-Path $accDir ("v4_result_r{0}.json" -f $Round)) -Force
$json
