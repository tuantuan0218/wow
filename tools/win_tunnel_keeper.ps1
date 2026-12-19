# Windows 公网反向隧道守护：pinggy SDK TCP 反连 localhost:22，URL 变化即播报 ntfy
# 用途：Mac(ZCode) 在任何网络（局域网/移动热点）都能通过公网端点 SSH 进本机
# 启动：Start-Process pwsh -ArgumentList '-File D:\tdsh\wow\tools\win_tunnel_keeper.ps1' -WindowStyle Hidden
param([string]$Topic = "wowmac-t2s-9k3f", [int]$LocalPort = 22)
$ErrorActionPreference = 'Continue'
$dir = 'D:\tdsh\wow\.longtask'
$epFile = "$dir\windows_tunnel_endpoint.txt"
$outFile = "$dir\win_tunnel_out.log"
$errFile = "$dir\win_tunnel_err.log"
$logFile = "$dir\windows_tunnel.log"
$sdkFile = 'D:\tdsh\wow\tools\win_tunnel_sdk.py'
if (-not (Test-Path $sdkFile)) {
@'
import pinggy, time
t = pinggy.start_tunnel(forwardto="localhost:22", type="tcp", autoreconnect=True)
last = None
while True:
    try:
        u = t.urls
    except Exception:
        time.sleep(5); continue
    if u and u != last:
        for x in u:
            print("URLS_CHANGE " + x, flush=True)
        last = u
    time.sleep(5)
'@ | Set-Content -Path $sdkFile -Encoding UTF8
}
function Notify([string]$msg) {
  curl.exe -s -m 8 -d $msg "https://ntfy.sh/$Topic" | Out-Null
  "$(Get-Date -Format 'MM-dd HH:mm:ss') $msg" | Add-Content -Path $logFile
}
while ($true) {
  # 杀残留 SDK 进程
  Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'win_tunnel_sdk' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Remove-Item $outFile,$errFile -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 1
  $p = Start-Process -FilePath 'I:\Python314\python.exe' -ArgumentList $sdkFile -WindowStyle Hidden -PassThru -RedirectStandardOutput $outFile -RedirectStandardError $errFile
  Notify "WIN_TUN_STARTING pid=$($p.Id)"
  $lastSent = ''
  $deadline = (Get-Date).AddSeconds(75)
  while (-not $p.HasExited -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 3
    if (Test-Path $outFile) {
      $line = (Get-Content $outFile -ErrorAction SilentlyContinue | Select-String 'URLS_CHANGE' | Select-Object -Last 1)
      if ($line) {
        $url = ($line.ToString() -replace '^.*URLS_CHANGE\s*','').Trim()
        if ($url -and $url -ne $lastSent) {
          $host2 = ($url -replace '^tcp://','' -replace ':\d+$','')
          $port  = ($url -replace '^.*:','')
          "$url" | Set-Content -Path $epFile
          Notify "WIN_TUN_ALIVE ssh=$host2`:$port (user=administrator, key=zcode-local)"
          $lastSent = $url
          $deadline = (Get-Date).AddSeconds(86400)  # 有URL后只需盯进程退出
        }
      }
    }
  }
  if ($p.HasExited) { Notify "WIN_TUN_DOWN sdk exit code=$($p.ExitCode)"; Start-Sleep -Seconds 10 }
  else { Start-Sleep -Seconds 5; if ($p.HasExited) { Notify "WIN_TUN_DOWN sdk exit" } }
}
