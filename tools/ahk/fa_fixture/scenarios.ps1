param([int]$Round = 2)
$W=[string][char]0x9B54+[string][char]0x517D
$S=[string][char]0x672F+[string][char]0x58EB+'_'+[string][char]0x6D4B+[string][char]0x8BD5+[string][char]0x7248
$ahk='D:\' + $W + '\ahk\toolchain\v1\AutoHotkeyU64.exe'
$fix='D:\' + $W + '\ahk\test\fixture'
$run='D:\' + $W + '\ahk\test\run'
$main_ahk='D:\' + $W + '\ahk\test\' + $S + '.ahk'
$states="$fix\states.txt"
$keys="$run\keys.log"
$res = [ordered]@{ round=$Round; startedAt=(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); probe=$null; threadSpawn=$null; scenarios=[ordered]@{}; stopCheck=$null; cleanup=$null; overall='PASS' }

function Kill-Test {
    Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -match 'ahk\\test' } |
      ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
function Set-States($map) {
    $lines = @()
    foreach($k in $map.Keys){ $lines += ("{0}={1}" -f $k, $map[$k]) }
    [System.IO.File]::WriteAllText($states, (($lines -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII)
}
function Get-Probe {
    Start-Process -FilePath $ahk -ArgumentList "`"$fix\probe.ahk`"" -Wait | Out-Null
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
        $ok = ($vals.Count -eq 6)
        foreach($k in $expect.Keys){ if(-not $vals.ContainsKey($k) -or $vals[$k] -ne $expect[$k]){ $ok=$false } }
        if($ok){ return $true }
        Start-Sleep -Milliseconds 300
    }
    $e = ($expect.GetEnumerator() | ForEach-Object { "{0}={1}" -f $_.Key, $_.Value }) -join ' '
    $a = ($lastVals.GetEnumerator() | ForEach-Object { "{0}={1}" -f $_.Key, $_.Value }) -join ' '
    Write-Output "PAINT_MISMATCH expect=$e actual=$a"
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
    foreach($k in 1..7){ $c[[string]$k]=0 }
    Get-Content $keys -ErrorAction SilentlyContinue | ForEach-Object {
        if($_ -match '^KEY:(\d)\|'){ $c[$Matches[1]]++ }
    }
    return $c
}
function FgTitle {
    Add-Type -TypeDefinition 'using System; using System.Text; using System.Runtime.InteropServices; public static class FG { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n); }' -ErrorAction SilentlyContinue
    $sb=New-Object System.Text.StringBuilder 256
    [FG]::GetWindowText([FG]::GetForegroundWindow(), $sb, 256) | Out-Null
    return $sb.ToString()
}

Kill-Test
Remove-Item "$fix\fixture_ready.txt","$keys","$run\decisions.log" -ErrorAction SilentlyContinue

Set-States @{CURSE='BLACK';BANE='BLACK';CORR='BLACK';SIPHON='BLACK';IMMO='BLACK';POT='BLACK'}
$fx = Start-Process -FilePath $ahk -ArgumentList "`"$fix\fixture_fa.ahk`"" -PassThru
$ready=$false; $sw=[Diagnostics.Stopwatch]::StartNew()
while($sw.ElapsedMilliseconds -lt 5000){ if(Test-Path "$fix\fixture_ready.txt"){ $ready=$true; break }; Start-Sleep -Milliseconds 200 }
$paint0 = Wait-Paint @{CURSE='000000';BANE='000000';CORR='000000';SIPHON='000000';IMMO='000000';POT='000000'}
$res.probe = [ordered]@{ ready=$ready; paintAllBlack=$paint0 }
if(-not ($ready -and $paint0)){ $res.overall='FAIL' }

$ec = Start-Process -FilePath $ahk -ArgumentList "`"$fix\key_echo.ahk`"" -PassThru
Start-Sleep -Milliseconds 900
$mn = Start-Process -FilePath $ahk -ArgumentList "`"$main_ahk`"" -PassThru
Start-Sleep -Milliseconds 1200
$p0 = @((Get-Process AutoHotkeyU64 -ErrorAction SilentlyContinue).Id)

Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'ADD' -Wait | Out-Null
$threadPids=@(); $sw=[Diagnostics.Stopwatch]::StartNew()
while($sw.ElapsedMilliseconds -lt 6000){
    $p1 = @((Get-Process AutoHotkeyU64 -ErrorAction SilentlyContinue).Id)
    $threadPids = @($p1 | Where-Object { $p0 -notcontains $_ })
    if($threadPids.Count -ge 4){ break }
    Start-Sleep -Milliseconds 300
}
$spawnOk = $threadPids.Count -ge 4
$res.threadSpawn = [ordered]@{ pass=$spawnOk; expected=4; actual=$threadPids.Count; threadPids=$threadPids }
if(-not $spawnOk){ $res.overall='FAIL' }
Start-Sleep -Milliseconds 600

Set-States @{CURSE='BLACK';BANE='BLACK';CORR='BLACK';SIPHON='BLACK';IMMO='BLACK';POT='BLACK'}
$p1ok = Wait-Paint @{CURSE='000000';BANE='000000';CORR='000000';SIPHON='000000';IMMO='000000';POT='000000'}
Remove-Item $keys -ErrorAction SilentlyContinue
$t1 = Wait-Match $keys '^KEY:1\|' 8000
Start-Sleep -Milliseconds 400
$c1 = KeyCounts
$t1Ok = $p1ok -and $t1 -and ($c1['1'] -ge 1) -and ($c1['6'] -eq 0)
$res.scenarios.T1 = [ordered]@{ name='ALL_BLACK_press_curse'; pass=$t1Ok; keys=$c1; fg=(FgTitle) }

Set-States @{CURSE='GREEN';BANE='BLACK';CORR='BLACK';SIPHON='BLACK';IMMO='BLACK';POT='BLACK'}
$p2ok = Wait-Paint @{CURSE='00FF00';BANE='000000';CORR='000000';SIPHON='000000';IMMO='000000';POT='000000'}
Remove-Item $keys -ErrorAction SilentlyContinue
$t2 = Wait-Match $keys '^KEY:2\|' 10000
Start-Sleep -Milliseconds 400
$c2 = KeyCounts
$t2Ok = $p2ok -and $t2 -and ($c2['2'] -ge 1) -and ($c2['1'] -eq 0)
$res.scenarios.T2 = [ordered]@{ name='CURSE_GREEN_press_bane'; pass=$t2Ok; keys=$c2; fg=(FgTitle) }

Set-States @{CURSE='GREEN';BANE='GREEN';CORR='GREEN';SIPHON='GREEN';IMMO='GREEN';POT='GREEN'}
$p3ok = Wait-Paint @{CURSE='00FF00';BANE='00FF00';CORR='00FF00';SIPHON='00FF00';IMMO='00FF00';POT='00FF00'}
Remove-Item $keys -ErrorAction SilentlyContinue
$t3 = Wait-Match $keys '^KEY:6\|' 10000
Start-Sleep -Milliseconds 400
$c3 = KeyCounts
$t3Ok = $p3ok -and $t3 -and ($c3['6'] -ge 1)
foreach($k in 1..5){ if($c3[[string]$k] -gt 0){ $t3Ok=$false } }
$res.scenarios.T3 = [ordered]@{ name='ALL_GREEN_press_filler'; pass=$t3Ok; keys=$c3; fg=(FgTitle) }

Set-States @{CURSE='GREEN';BANE='GREEN';CORR='GREEN';SIPHON='GREEN';IMMO='GREEN';POT='RED'}
$p4ok = Wait-Paint @{CURSE='00FF00';BANE='00FF00';CORR='00FF00';SIPHON='00FF00';IMMO='00FF00';POT='FF0000'}
Remove-Item $keys -ErrorAction SilentlyContinue
$t4 = Wait-Match $keys '^KEY:7\|' 10000
Start-Sleep -Milliseconds 400
$c4 = KeyCounts
$t4Ok = $p4ok -and $t4 -and ($c4['7'] -ge 1)
$res.scenarios.T4 = [ordered]@{ name='POT_RED_press_stone'; pass=$t4Ok; keys=$c4; fg=(FgTitle) }

Start-Process -FilePath $ahk -ArgumentList "`"$fix\driver.ahk`"", 'SUB' -Wait | Out-Null
Start-Sleep -Milliseconds 4000
$alive = @((Get-Process AutoHotkeyU64 -ErrorAction SilentlyContinue).Id)
$threadsAlive = @($threadPids | Where-Object { $alive -contains $_ })
$t5Ok = ($threadsAlive.Count -eq 0) -and (-not $mn.HasExited)
$res.scenarios.T5 = [ordered]@{ name='STOP_threads_die_main_alive'; pass=$t5Ok; threadsAlive=$threadsAlive; mainAlive=(-not $mn.HasExited) }
$res.stopCheck = [ordered]@{ pass=$t5Ok }

Kill-Test
Start-Sleep -Milliseconds 500
$left = @(Get-CimInstance Win32_Process -Filter "Name='AutoHotkeyU64.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'ahk\\test' })
$res.cleanup = [ordered]@{ leftover=$left.Count }
foreach($s in $res.scenarios.Values){ if(-not $s.pass){ $res.overall='FAIL' } }
if(-not $spawnOk){ $res.overall='FAIL' }
if(-not ($ready -and $paint0)){ $res.overall='FAIL' }
$res.finishedAt = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$json = $res | ConvertTo-Json -Depth 6
[System.IO.File]::WriteAllText("$run\e2e_result_r$Round.json", $json, (New-Object System.Text.UTF8Encoding($true)))
$json