# watch_chain3.ps1 — chain3 看守循环 v1
# 60s 循环：J 采样 → ssh 数 chain3 实例 → 0/多/停滞 30min 则清重启 → 六桶字节齐写 ALL_SIX_ON_J 退场
$ErrorActionPreference = 'Continue'
$dest = 'J:\AirBackup\b20261223'
$log  = 'D:\tdsh\wow\.longtask\chain3_watch.log'
$expect = @{ 'b0_misc.tar.gz' = 410041742; 'b5_downloads_rest.tar.gz' = 1875650556; 'b1_universe.tar.gz' = 7100969647; 'b2_music_logic.tar.gz' = 11274760305; 'b3_desktop_rest.tar.gz' = 8282846746; 'b4_pgm.tar.gz' = 14462861548 }
$deadline = (Get-Date).AddHours(32)

function W($m) { "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" | Tee-Object -FilePath $log -Append }

function SSH-COUNT {
  $o = cmd /c "C:\Windows\System32\OpenSSH\ssh.exe -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -i C:\Users\Administrator\.ssh\id_ed25519 zhaozicheng@192.168.1.12 ""ps ax | grep airbak_chain3.sh | grep -v grep | grep -v caffeinate | grep -v 'ps ax' | grep -v 'zsh -c' | grep -v sshd-session | wc -l"" < D:\Git\dev_null 2>&1"
  $s = ($o -join '').Trim()
  if ($s -match '^[0-9]+$') { return [int]$s }
  return -1
}

function SSH-RESTART {
  $o = cmd /c "C:\Windows\System32\OpenSSH\ssh.exe -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new -i C:\Users\Administrator\.ssh\id_ed25519 zhaozicheng@192.168.1.12 ""pkill -f airbak_chain3.sh; sleep 2; cd /Users/zhaozicheng/.air_backup_staging; nohup sh /Users/zhaozicheng/.air_backup_staging/airbak_chain3.sh > /Users/zhaozicheng/.air_backup_staging/airbak_chain3.nohup 2>&1; sleep 2; ps ax | grep airbak_chain3.sh | grep -v grep | grep -v caffeinate | wc -l"" < D:\Git\dev_null 2>&1"
  return ($o -join ' ')
}

W '=== watch_chain3 start ==='
$prev = ''
$stall = 0
$k = 0
while ((Get-Date) -lt $deadline) {
  $k++
  $fs = @(Get-ChildItem $dest -File -ErrorAction SilentlyContinue)
  $ck = @(Get-ChildItem "$dest\chunks" -Recurse -File -ErrorAction SilentlyContinue)
  $snap = (($fs + $ck) | ForEach-Object { "$($_.Name)=$($_.Length)" }) -join '|'
  if ($snap -ne $prev) { $prev = $snap; $stall = 0 } else { $stall++ }

  $cnt = SSH-COUNT
  if ($cnt -eq 0 -or $stall -ge 30) {
    W "RESTART cnt=$cnt stall=$stall"
    $r = SSH-RESTART
    W "restart -> $r"
    $stall = 0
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
