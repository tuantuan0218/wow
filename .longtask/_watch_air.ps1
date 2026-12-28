$target = "192.168.1.12"
$src = "192.168.1.2"
$deadline = (Get-Date).AddMinutes(25)
$round = 0
$awake = $false
$mac = ""
while ((Get-Date) -lt $deadline) {
    $round++
    $ts = Get-Date -Format "HH:mm:ss"
    $ok = $false
    $p = ping -S $src -n 2 $target 2>&1
    if ($LASTEXITCODE -eq 0) { $ok = $true }
    $arpline = (arp -a | Select-String $target)
    if ($arpline) {
        $m = ($arpline -split "\s+")[-2]
        if ($m -match "^([0-9a-f]{2}-){5}[0-9a-f]{2}$") { $mac = $m }
    }
    if ($ok -or $mac) {
        Write-Output "AWAKE round=$round ts=$ts mac=$mac"
        $awake = $true
        break
    }
    Write-Output "round=$round ts=$ts no-reply no-arp"
    Start-Sleep -Seconds 180
}
if (-not $awake) { Write-Output "TIMEOUT_25MIN rounds=$round" }
Set-Content -Path "D:\tdsh\wow\.longtask\_watch_result.txt" -Value (Get-Date -Format "HH:mm:ss"), "AWAKE=$awake", "MAC=$mac", "ROUNDS=$round"
