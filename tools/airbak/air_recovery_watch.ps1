# air_recovery_watch.ps1 — 等艾尔回网 → GitHub 登录铺设 → 备份链重发 → 状态落盘
# owner 令（12-23 深夜）：蜂群开工；gh 凭证从本机（tuantuan0218，已登录）铺设到艾尔，owner 零输入
$ErrorActionPreference = 'Continue'
$air    = '192.168.1.12'
$ssh    = 'C:\Windows\System32\OpenSSH\ssh.exe'
$wol    = 'D:\tdsh\wow\tools\air_wol.py'
$status = 'D:\tdsh\wow\.longtask\air_recovery_status.txt'
function W($m){ "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" | Tee-Object -FilePath $status -Append }
function AirSSH($cmd){
  & $ssh -n -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 zhaozicheng@$air $cmd 2>&1
}
W "watcher 启动：等艾尔回网（最长 8h）→ gh 登录 → 链重发"
$back = $false; $loop = 0
while (-not $back -and ((Get-Date) -lt (Get-Date).AddHours(8))) {
  $loop++
  $ok = 0
  1..2 | ForEach-Object { if (Test-Connection -ComputerName $air -Count 1 -Quiet) { $ok++ }; Start-Sleep 2 }
  if ($ok -ge 1) { W "PING_OK (loop $loop)"; $back = $true; break }
  if ($loop % 10 -eq 0) { W "仍未回网 (loop $loop)，发 WOL"; python $wol 2>&1 | Out-Null }
  Start-Sleep 28
}
if (-not $back) { W "DEADLINE 8h 未回网，watcher 退出"; exit 1 }
W "艾尔回网，等 sshd 就绪 (45s)"
Start-Sleep 45

# ---- 1) gh 安装检查 ----
W "检查艾尔 gh"
$ghCheck = (AirSSH "which gh || ls /opt/homebrew/bin/gh /usr/local/bin/gh 2>/dev/null || echo NO_GH") -join ' '
W "gh 检查: $ghCheck"
$ghReady = $true
if ($ghCheck -match 'NO_GH') {
  W "gh 未安装，尝试 brew 安装"
  $inst = (AirSSH "export HOMEBREW_NO_AUTO_UPDATE=1; (brew install gh || /opt/homebrew/bin/brew install gh || /usr/local/bin/brew install gh) 2>&1 | tail -2; (which gh || ls /opt/homebrew/bin/gh /usr/local/bin/gh 2>/dev/null) || echo BREW_FAIL") -join ' '
  W "brew 结果: $inst"
  if ($inst -match 'BREW_FAIL') { W "GH_INSTALL_FAIL"; $ghReady = $false } else { $ghReady = $true }
}

# ---- 2) token 铺设登录（token 走 ssh stdin，不进命令行/日志） ----
$loginName = ''
if ($ghReady) {
  $tok = gh auth token
  W "推送 token 登录（stdin 通道）"
  $null = $tok | & $ssh -n -o BatchMode=yes -o StrictHostKeyChecking=accept-new zhaozicheng@$air "gh auth login --with-token; git config --global user.name zhaozicheng; git config --global user.email 'zhaozicheng@users.noreply.github.com'"
  for ($i=1; $i -le 2; $i++) {
    $ver = (AirSSH "gh api user -q .login 2>&1") -join ' '
    W "验证($i): $ver"
    if ($ver -match '^[A-Za-z0-9-]+$') { $loginName = $ver; break }
    Start-Sleep 20
  }
}

# ---- 3) 备份链重发（幂等：压缩产物复用） ----
$rel = (AirSSH "nohup caffeinate -is sh /Users/zhaozicheng/.air_backup_staging/airbak_chain2.sh >> /Users/zhaozicheng/.air_backup_staging/airbak_chain2.nohup 2>&1 & echo CHAIN2_RELAUNCHED") -join ' '
W "链重发: $rel"

# ---- 4) gist 任务卡回帖（win 字段） ----
if ($loginName) {
  W "GH_LOGIN_OK login=$loginName"
  $msg = "[win 23:5x] 艾尔 GitHub 登录已由 WIN 侧代完成：login=$loginName（gh auth token 铺设 + git config 完成）。原 20:5x gh 卡销号。另：艾尔曾于 23:26-?:?? 离线，备份链已重发续传。"
} else {
  W "GH_LOGIN_FAIL（见上日志）；备份链已重发"
  $msg = "[win 23:5x] 艾尔 gh 登录自动铺设未全成（详见 win 侧 .longtask/air_recovery_status.txt），备份链已重发续传。Mac 侧有屏可按原卡 ②gh auth login --web 兜底。"
}
gh api -X PATCH gists/2da1c13df20909426d1d7856ab7f803d -f "mac=$msg" 2>&1 | Out-Null
gh api -X PATCH gists/2da1c13df20909426d1d7856ab7f803d -f "win=$msg" 2>&1 | Out-Null
W "WATCHER_DONE"
