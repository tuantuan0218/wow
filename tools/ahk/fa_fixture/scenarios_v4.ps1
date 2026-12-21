param([int]$Round = 1)
$W=[string][char]0x9B54+[string][char]0x517D
$S=[string][char]0x672F+[string][char]0x58EB+[string][char]0x5168+[string][char]0x81EA+[string][char]0x52A8+[string][char]0x5FAA+[string][char]0x73AF+'_v0.4_'+[string][char]0x6D4B+[string][char]0x8BD5+[string][char]0x7248
$ahk='D:\' + $W + '\ahk\toolchain\v1\AutoHotkeyU64.exe'
$fix='D:\' + $W + '\ahk\test\fixture'
$run='D:\' + $W + '\ahk\test\run'
$main_ahk='D:\' + $W + '\ahk\test\' + $S + '.ahk'
$states="$fix\states_signal.txt"
$keys="$run\keys.log"
$HEX=@{GREEN='00FF00';YELLOW='FFFF00';BLACK='050505';BLUE='2659FF';CYAN='00E5E5';RED='FF0D0D';ORANGE='FF8000';MAGENTA='FF00FF'}
$SLOTNAMES=@('TARGET','CURSE','CORR','BANE','SIPHON','NFALL','TORMENT','MANA','HP','MULTI','PET')
$res = [ordered]@{ round=$Round; startedAt=(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); probe=$null; spawn=$null; scenarios=[ordered]@{}; cleanup=$null; overall='PASS' }

function Kill-Test {
    Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -match 'ahk\\test' } |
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
    foreach($k in 0..9){ $c[[string]$k]=0 }
    Get-Content $keys -ErrorAction SilentlyContinue | ForEach-Object {
        if($_ -match '^KEY:(\d)\|'){ $c[$Matches[1]]++ }
    }
    return $c
}
function Idle {
    @{TARGET='GREEN';CURSE='GREEN';CORR='GREEN';BANE='GREEN';SIPHON='GREEN';NFALL='BLACK';TORMENT='BLACK';MANA='BLACK';HP='BLACK';MULTI='BLACK';PET='BLACK'}
}
function Fresh {
    @{TARGET='GREEN';CURSE='BLACK';CORR='BLACK';BANE='BLACK';SIPHON='BLACK';NFALL='BLACK';TORMENT='BLACK';MANA='BLACK';HP='BLACK';MULTI='BLACK';PET='BLACK'}
}
function Run-Scenario($name, $stateMap, $expectPaint, $waitPattern, $timeoutMs, $assert) {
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
    Start-Sleep -Milliseconds 400
    $c = KeyCounts
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
    Start-Sleep -Milliseconds 300
    $ok = $pOk -and $hit -and (& $assert $c)
    $res.scenarios[$name] = [ordered]@{ pass=$ok; paint=$pOk; hit=$hit; keys=$c; mismatch=$script:lastPaintMismatch }
    if(-not $ok){ $res.overall='FAIL' }
}

Kill-Test
Remove-Item "$fix\fixture_ready.txt","$keys","$run\decisions_v4.log" -ErrorAction SilentlyContinue

Set-States (Idle)
$fx = Start-Process -FilePath $ahk -ArgumentList "`"$fix\fixture_signal.ahk`"" -PassThru
$ready=$false; $sw=[Diagnostics.Stopwatch]::StartNew()
while($sw.ElapsedMilliseconds -lt 6000){ if(Test-Path "$fix\fixture_ready.txt"){ $ready=$true; break }; Start-Sleep -Milliseconds 200 }
$paint0 = Wait-Paint (Idle)
$res.probe = [ordered]@{ ready=$ready; paintIdle=$paint0 }
if(-not ($ready -and $paint0)){ $res.overall='FAIL' }

$ec = Start-Process -FilePath $ahk -ArgumentList "`"$fix\key_echo.ahk`"" -PassThru
Start-Sleep -Milliseconds 900
$mn = Start-Process -FilePath $ahk -ArgumentList "`"$main_ahk`"" -PassThru
Start-Sleep -Milliseconds 1200
$spawnOk = $true
$res.spawn = [ordered]@{ note='v0.4 single process, started paused; scenarios toggle via ADD/SUB'; mainAlive=(-not $mn.HasExited) }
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
# T7 multi -> tab cycle, no torment
$s7 = Idle; $s7['MULTI']='MAGENTA'
Run-Scenario 'T7' $s7 $s7 '^KEY:0\|' 6000 { param($c) ($c['0'] -ge 1) -and ($c['5'] -eq 0) }
# T8 no target: total silence
$s8 = Idle; $s8['TARGET']='BLACK'
Run-Scenario 'T8' $s8 $s8 $null 4000 { param($c) $true }
Start-Sleep -Milliseconds 3200
$c8 = KeyCounts
$t8ok = $true
foreach($k in 0..9){ if($c8[[string]$k] -gt 0){ $t8ok=$false } }
$res.scenarios['T8'].keys = $c8
$res.scenarios['T8'].pass = $p3ok_t8 = $t8ok
if(-not $t8ok){ $res.overall='FAIL' }
# T9 bane yellow only: no bane key, torment proceeds
$s9 = Idle; $s9['BANE']='YELLOW'
Run-Scenario 'T9' $s9 $s9 '^KEY:5\|' 8000 { param($c) ($c['3'] -eq 0) -and ($c['5'] -ge 1) }

Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
Start-Sleep -Milliseconds 1500
Kill-Test
Start-Sleep -Milliseconds 500
$left = @(Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'ahk\\test' })
$res.cleanup = [ordered]@{ leftover=$left.Count }
$res.finishedAt = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$json = $res | ConvertTo-Json -Depth 6
[System.IO.File]::WriteAllText("$run\v4_result_r$Round.json", $json, (New-Object System.Text.UTF8Encoding($true)))
$json