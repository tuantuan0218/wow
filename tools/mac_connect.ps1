# 一键从任何地方连接 Mac（zhaozichengdeMacBook-Pro）
# 原理：Mac 侧 pinggy SDK 反向 TCP 隧道 + ntfy 信箱播报最新端点（免费档每次重连换地址）
# 用法：
#   pwsh -File tools\mac_connect.ps1                      # 读信箱最新端点并打印 Mac 状态
#   pwsh -File tools\mac_connect.ps1 "df -h"              # 执行任意远程命令
#   pwsh -File tools\mac_connect.ps1 -Shell               # 打开交互式 SSH 会话
#   pwsh -File tools\mac_connect.ps1 -Vnc                 # 附加 -L 5900:localhost:5900（VNC 走隧道）
param(
  [Parameter(Position=0)][string]$Command = "",
  [switch]$Shell,
  [switch]$Vnc,
  [string]$NtfyTopic = "wowmac-t2s-9k3f"
)
$ErrorActionPreference = 'Stop'
$raw = curl.exe -s --max-time 12 "https://ntfy.sh/$NtfyTopic/json?poll=1&since=12h"
$msg = ($raw | Select-String '"message":"ALIVE' | Where-Object { $_ -match 'run\.pinggy-free\.link' } | Select-Object -Last 1)
if(-not $msg){ throw "信箱无 pinggy ALIVE：隧道当前未在线（Mac 关机/断网/守护未跑）" }
$line = $msg.ToString()
if($line -notmatch 'ssh=([^\s:"]+):(\d+)'){ throw "ALIVE 未含 ssh 端点: $line" }
$TargetHost = $Matches[1]; $TargetPort = $Matches[2]
Write-Host "[隧道端点] $TargetHost`:$TargetPort" -ForegroundColor Cyan
$ssh = 'D:\Git\usr\bin\ssh.exe'
$sshArgs = @('-o','ConnectTimeout=12','-o','StrictHostKeyChecking=accept-new',
             '-o','UserKnownHostsFile=/dev/null','-o','ServerAliveInterval=20',
             '-p',$TargetPort)
if(-not $Shell){ $sshArgs += @('-o','BatchMode=yes') }
if($Vnc){ $sshArgs += @('-L','5900:localhost:5900') }
$sshArgs += "zhaozicheng@$TargetHost"
if($Shell){ & $ssh @sshArgs }
elseif($Command){ & $ssh @sshArgs $Command }
else { & $ssh @sshArgs 'hostname; sw_vers -productVersion; uptime; df -h /System/Volumes/Data | tail -1' }