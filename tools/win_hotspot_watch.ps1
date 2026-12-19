# 监测 Mac 是否真的切到手机热点（en0 拿到 172.20.10.x）
# - 每 60s 读一次 ntfy 信箱拿最新 pinggy 端点（端点会随网络变化）
# - 经该端点 ssh 进 Mac 查 en0；拿到 172.20.* 即报告 HOTSPOT_CONNECTED 并退出
# - 无新端点时沿用当前端点；连接失败容忍一次
param([int]$Minutes = 20, [string]$Topic = "wowmac-t2s-9k3f")

$end = (Get-Date).AddMinutes($Minutes)
$lastEp = ''
while ((Get-Date) -lt $end) {
    try {
        $raw = curl.exe -s --max-time 12 "https://ntfy.sh/$Topic/json?poll=1&since=45m"
        $ep = ($raw | Select-String '"message":\"ALIVE|pinggy' | Select-Object -Last 1)
        $m = [regex]::Match($ep, '[a-z0-9-]+\.run\.pinggy-free\.link(:\d+)?')
        if ($m.Success) { $lastEp = $m.Value }
    } catch { }
    if ($lastEp) {
        $hostPart = ($lastEp -split ':')[0]
        $port = 22
        if ($lastEp -match ':(\d+)$') { $port = $Matches[1] }
        try {
            $out = & 'D:\Git\usr\bin\ssh.exe' -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=accept-new -p $port "administrator@$hostPart" 'ipconfig getifaddr en0' 2>$null
            $ts = Get-Date -Format 'HH:mm:ss'
            if ($out -match '172\.20\.') { "[$ts] HOTSPOT_CONNECTED en0=$out ep=$hostPart`:$port"; break }
            else { "[$ts] check ep=$hostPart`:$port en0=$($out | Select-Object -First 1) (未连热点)" }
        } catch { "[$(Get-Date -Format 'HH:mm:ss')] ssh-fail $hostPart`:$port" }
    } else { "[$(Get-Date -Format 'HH:mm:ss')] no endpoint yet" }
    Start-Sleep -Seconds 60
}
"[$(Get-Date -Format 'HH:mm:ss')] watcher done"