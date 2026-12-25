# watch_chain3.ps1 — chain3 看守循环 v2
# 60s 循环：J 采样 → ssh 数 chain3 实例 → cnt=0 才整重启；stall>=30 只外科 unstick
# （pkill 艾尔侧 tar -xf 的 ssh 客户端 → wpush 当块自动 try2 重推，绝不 wipe 已完成块）
$ErrorActionPreference = 'Continue'
# v3.3 单实例：OS 文件独占锁（重放源会间歇重拉本脚本，进程列表守卫有竞态，锁最可靠）
try { $global:wc3lock = [IO.File]::Open('D:\tdsh\wow\.longtask\watch_chain3.lock','OpenOrCreate','ReadWrite','None') }
catch { Add-Content -LiteralPath 'D:\tdsh\wow\.longtask\chain3_watch.log' -Value "$(Get-Date -Format 'MM-dd HH:mm:ss') LOCKED_EXIT (已有看守持锁)" -Encoding UTF8; exit 0 }
$dest = 'J:\AirBackup\b20261223'
$log  = 'D:\tdsh\wow\.longtask\chain3_watch.log'
$expect = @{ 'b0_misc.tar.gz' = 410041742; 'b5_downloads_rest.tar.gz' = 1875650556; 'b1_universe.tar.gz' = 7100964957; 'b2_music_logic.tar.gz' = 11274760305; 'b3_desktop_rest.tar.gz' = 8282846746; 'b4_pgm.tar.gz' = 14462861548 }
$deadline = (Get-Date).AddHours(120)  # v3: 41GB≈38h(300KB/s均速)~10天(最坏45KB/s)，32h 死线不够用

function W($m) { # v3.4: 钉 UTF-8（5.1 的 Tee-Object -Append 是 UTF-16，pwsh 是 UTF-8，混写会爆 bucket_status 解码）
  $s = "$(Get-Date -Format 'MM-dd HH:mm:ss') $m"; Add-Content -LiteralPath $log -Value $s -Encoding UTF8; $s }

function SSH-TO($remote) { # v3.2: 探测硬超时 20s + 子进程清扫 + 随机临时文件（共享临时文件被残留句柄锁死是冻结根因）
  $tag = [guid]::NewGuid().ToString('N').Substring(0,8)
  $out = "D:\tdsh\wow\.longtask\wc3_$tag.out"; $err = "D:\tdsh\wow\.longtask\wc3_$tag.err"
  $p = Start-Process -FilePath 'C:\Windows\System32\OpenSSH\ssh.exe' -ArgumentList $remote -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
  if (-not $p.WaitForExit(20000)) {
    cmd /c "taskkill /PID $($p.Id) /T /F" 2>$null | Out-Null
    Start-Sleep -Milliseconds 500
    Get-Process ssh -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $p.Id -and $_.StartTime -lt (Get-Date).AddMinutes(-1) } | Stop-Process -Force -ErrorAction SilentlyContinue
  }
  $txt = $null
  try { $txt = Get-Content $out -Raw -ErrorAction SilentlyContinue } catch {}
  Remove-Item $out, $err -Force -ErrorAction SilentlyContinue
  return $txt
}
$SSHBASE = '-n -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=10 -o ServerAliveCountMax=2 -o StrictHostKeyChecking=accept-new -i C:\Users\Administrator\.ssh\id_ed25519'

function SSH-COUNT {
  $o = SSH-TO "$SSHBASE zhaozicheng@192.168.1.12 ""ps ax -o ppid=,command | grep -c '^ *1 .*airbak_chain3'"""
  if ($null -eq $o) { return -1 }
  $s = ($o -join '').Trim()
  if ($s -match '^[0-9]+$') { return [int]$s }
  return -1
}

function SSH-RESTART {
  $o = SSH-TO "$SSHBASE zhaozicheng@192.168.1.12 ""pkill -f airbak_chain3.sh; sleep 2; cd /Users/zhaozicheng/.air_backup_staging; nohup sh /Users/zhaozicheng/.air_backup_staging/airbak_chain3.sh > /Users/zhaozicheng/.air_backup_staging/airbak_chain3.nohup 2>&1 & sleep 2; ps ax | grep airbak_chain3.sh | grep -v grep | grep -v caffeinate | wc -l"""
  return ($o -join ' ')
}

function SSH-UNSTICK {
  $o = SSH-TO "$SSHBASE zhaozicheng@192.168.1.12 ""pkill -f 'tar -xf - -C'; echo UNSTICK_RC=$?"""
  return ($o -join ' ')
}

W '=== watch_chain3 start ==='
$prev = ''
$stall = 0
$k = 0
while ((Get-Date) -lt $deadline) {
  $k++
  # 只采样数据件（*.bin/*.tar.gz），防杂件（csv/log/临时件）把 stall 喂活（iter29 事故教训）
  $fs = @(Get-ChildItem $dest -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '\.(tar\.gz|bin)$' })
  $ck = @(Get-ChildItem "$dest\chunks" -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '\.(tar\.gz|bin)$' })
  $snap = (($fs + $ck) | ForEach-Object { "$($_.Name)=$($_.Length)" }) -join '|'
  if ($snap -ne $prev) { $prev = $snap; $stall = 0 } else { $stall++ }

  $cnt = SSH-COUNT
  if ($cnt -eq 0) {
    W "RESTART cnt=$cnt stall=$stall"
    $r = SSH-RESTART
    W "restart -> $r"
    $stall = 0
  } elseif ($stall -ge 30) {
    W "STICK cnt=$cnt stall=$stall -> unstick"
    $r = SSH-UNSTICK
    W "unstick -> $r"
    $stall = 15
  } else {
    W "ok cnt=$cnt stall=$stall"
  }

  $miss = ''
  foreach ($nm in $expect.Keys) {
    $a = @(Get-ChildItem $dest -Filter $nm -File -ErrorAction SilentlyContinue)
    if ($a.Count -lt 1 -or $a[0].Length -ne $expect[$nm]) { $miss = $miss + ' ' + $nm }
  }
  if ($miss -eq '') {
    W 'ALL_SIX_ON_J'
    break
  }
  Start-Sleep 60
}
if ($miss -ne '') { W "WATCHER_END 未齐: $miss" }
