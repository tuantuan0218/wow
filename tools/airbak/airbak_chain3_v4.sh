#!/bin/sh
# chain3.sh — 分块传输 + 逐块 SHA 校验 + 坏块单补 + 合并终验（链路不稳专用）v3
# v3(12-25): CH=96（夜间 Wi-Fi 劣化，缩短单块暴露窗）；ServerAlive 15×8=2min 停摆容忍；
#            wpush 预检远端哈希→断点续传；PRECLEAN 不再清 chunks；5 试/块
# 桶序: b0(烟测) → b5 → b1(重推) → b2 → b3 → b4；全部落 J:/AirBackup/b20261223/
S=/Users/zhaozicheng/.air_backup_staging
DROOT=J:/AirBackup/b20261223
DROOTW='J:\AirBackup\b20261223'
WIN="ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=15 -o ServerAliveCountMax=8 -o StrictHostKeyChecking=no administrator@192.168.1.2"  # 15s×8=2min 停摆容忍，小于2min的瞬断直接扛过
CH=96  # 12-25: 256→96MB，夜间 Wi-Fi 劣化(4%丢包/948ms)下 45min/块撙不过30s级停摆，且保住 copy /b 8191 命令行上限(b4 144块×45B≈6.5KB)
log(){ echo "[$(date '+%m%d %H:%M:%S')] $*" >> $S/airbak_chain3.log; }

# chain3_v4.sh — v3 基础上加 wpush 数据管道 20min 软超时（04:1x attempt1 挂死事故根治）
# 挂死机理：tar|ssh 无超时，小包通/数据面零流动时连接不死 → attempt1 永不返回 → 重试循环不启动
# 对策：后台管道 $!=ssh客户端，零净增(连续≥3查相等≥15min)才 kill → wpush 按哈希 FAIL 走自带 5 试重连（POSIX sh 兼容）
wpipe(){ # $1=chunk名 $2=子目录; 零净增才杀：300s 轮询远端块字节数，连续 ≥3 查相等（≥15min 零增长）→ kill；
  # 不用子壳：后台管道的 $! = 末进程 = ssh 客户端（POSIX），kill 它即 04:14 已验证路径
  # （tar 收 SIGPIPE、远端 tar 收 EOF 退锁、del+重试干净；杀子壳不传播=孤儿泄漏+远端握锁）；
  # ERR（查询失败/弱相 ssh 抖动）跳过不计数；墙钟不限死（防弱相 livelock）
  tar cf - -C $S "$1" | $WIN "tar -xf - -C $DROOT/chunks/$2" &
  PP=$!
  PREV=ERR; EQ=0
  while kill -0 $PP 2>/dev/null; do
    sleep 300
    kill -0 $PP 2>/dev/null || break
    SZ=$($WIN "powershell -NoProfile -c \"(Get-Item -LiteralPath '$DROOT/chunks/$2/$1' -ErrorAction SilentlyContinue).Length\"" 2>/dev/null | tr -d '\r ')
    case "$SZ" in ''|*[!0-9]*) continue;; esac   # ERR 跳过，PREV/EQ 不动
    if [ "$SZ" = "$PREV" ]; then
      EQ=$((EQ+1))
      if [ $EQ -ge 2 ]; then kill $PP 2>/dev/null; log "wpipe $1 no-progress 3x300s (sz=$SZ) -> kill ssh-client for retry"; break; fi
    else
      EQ=0
    fi
    PREV=$SZ
  done
  wait $PP; RC=$?
  return $RC
}

wpush(){ # $1=chunk文件名 $2=桶子目录; v3: 先验远端现存块，哈希相符直接 SKIP（断点续传，夜间重启不清已验块）
  CF=$1; SUB=$2
  CSHA=$(shasum -a 256 $S/$CF | cut -d' ' -f1)
  WSHA=$($WIN "certutil -hashfile $DROOTW\\chunks\\$SUB\\$CF SHA256" 2>/dev/null | sed -n 2p | tr -d ' \r' | tr 'A-Z' 'a-z')
  if [ "$WSHA" = "$CSHA" ]; then log "chunk $CF SKIP(verified)"; return 0; fi
  n=0
  while [ $n -lt 5 ]; do
    n=$((n+1))
    $WIN "cmd /c del /f $DROOTW\\chunks\\$SUB\\$CF 2>nul" >> /dev/null 2>&1
    wpipe $CF $SUB || { log "$B chunk $i wpipe-timeout/nonzero"; }
    WSHA=$($WIN "certutil -hashfile $DROOTW\\chunks\\$SUB\\$CF SHA256" 2>/dev/null | sed -n 2p | tr -d ' \r' | tr 'A-Z' 'a-z')
    if [ "$WSHA" = "$CSHA" ]; then log "chunk $CF OK(try $n)"; return 0; fi
    log "chunk $CF try $n FAIL win=[$WSHA] mac=[$CSHA]"
    sleep 20
  done
  return 1
}

bucket(){ # $1=桶标记 $2=staging文件名
  B=$1; F=$2
  [ -f $S/$B.done ] && { log "$B SKIP(已完成)"; return 0; }
  [ -f $S/$F ] || { log "$B 无压缩件 SKIP"; return 1; }
  SZ=$(stat -f%z $S/$F)
  NCH=$(( (SZ + 1048576*CH - 1) / (1048576*CH) ))
  log "$B START $F $SZ B → $NCH 块"
  $WIN "cmd /c mkdir $DROOTW\\chunks\\$B 2>nul & cmd /c del /f /q $DROOTW\\$F 2>nul & echo PRECLEAN_OK" >> $S/airbak_chain3.log 2>&1  # v3: 不再删 chunks\\$B，已验块靠 wpush 预检续传
  i=0; fail=0
  while [ $i -lt $NCH ]; do
    i=$((i+1))
    SKIP=$(( (i-1) * CH ))
    CF="${B}_$(printf '%03d' $i).bin"
    dd if=$S/$F of=$S/$CF bs=1048576 skip=$SKIP count=$CH 2>>$S/airbak_chain3.log
    wpush $CF $B || { log "$B chunk $i GIVEUP"; fail=1; }
    rm -f $S/$CF
  done
  [ $fail -eq 1 ] && { log "$B CHUNKS_FAILED"; return 1; }
  FIRST="$DROOTW\\chunks\\${B}\\${B}_001.bin"
  REST=""; i=1
  while [ $i -lt $NCH ]; do
    i=$((i+1)); P=$(printf '%03d' $i); REST="$REST+$DROOTW\\chunks\\${B}\\${B}_${P}.bin"
  done
  $WIN "cmd /c copy /b $FIRST$REST $DROOTW\\$F" >> $S/airbak_chain3.log 2>&1
  WSHA=$($WIN "certutil -hashfile $DROOTW\\$F SHA256" 2>/dev/null | sed -n 2p | tr -d ' \r' | tr 'A-Z' 'a-z')
  ESHA=$(cut -d' ' -f1 $S/$B.sha)
  if [ "$WSHA" = "$ESHA" ]; then
    touch $S/$B.done; log "$B VERIFIED_OK"
    $WIN "cmd /c rmdir /s /q $DROOTW\\chunks\\$B" >> $S/airbak_chain3.log 2>&1
  else
    log "$B FINAL_MISMATCH win=[$WSHA] want=[$ESHA]"
  fi
}

log "CHAIN3 START"
# ---- czf（缺哪个压哪个，.sha 即完成标记） ----
[ -f $S/b0.sha ] || { log "b0 czf"; tar czf $S/b0_misc.tar.gz -C /Users/zhaozicheng Documents Pictures Movies air_backup_task.md 2>>$S/airbak_chain3.log; shasum -a 256 $S/b0_misc.tar.gz > $S/b0.sha; log "b0 czf rc=$?"; }
[ -f $S/b5.sha ] || { log "b5 czf"; tar czf $S/b5_downloads_rest.tar.gz --null -T $S/b5.list 2>>$S/airbak_chain3.log; shasum -a 256 $S/b5_downloads_rest.tar.gz > $S/b5.sha; log "b5 czf rc=$?"; }
[ -f $S/b1.sha ] || { log "b1 czf"; tar czf $S/b1_universe.tar.gz -C Downloads 一个人的宇宙 2>>$S/airbak_chain3.log; shasum -a 256 $S/b1_universe.tar.gz > $S/b1.sha; log "b1 czf rc=$?"; }
[ -f $S/b2.sha ] || { log "b2 czf"; tar czf $S/b2_music_logic.tar.gz -C /Users/zhaozicheng/Music Logic 2>>$S/airbak_chain3.log; shasum -a 256 $S/b2_music_logic.tar.gz > $S/b2.sha; log "b2 czf rc=$?"; }
[ -f $S/b3.sha ] || { log "b3 list+czf"; : > $S/b3.list; (cd Desktop && for f in * .*; do [ "$f" = "." -o "$f" = ".." ] && continue; [ -e "$f" ] || continue; [ "$f" = "pgm" ] && continue; printf '%s\0' "Desktop/$f"; done) >> $S/b3.list; tar czf $S/b3_desktop_rest.tar.gz --null -T $S/b3.list 2>>$S/airbak_chain3.log; shasum -a 256 $S/b3_desktop_rest.tar.gz > $S/b3.sha; log "b3 czf rc=$?"; }
[ -f $S/b4.sha ] || { log "b4 czf"; tar czf $S/b4_pgm.tar.gz -C Desktop pgm 2>>$S/airbak_chain3.log; shasum -a 256 $S/b4_pgm.tar.gz > $S/b4.sha; log "b4 czf rc=$?"; }

# ---- 分块推送（串行，一次一桶） ----
bucket b0 b0_misc.tar.gz
bucket b5 b5_downloads_rest.tar.gz
bucket b1 b1_universe.tar.gz
bucket b2 b2_music_logic.tar.gz
bucket b3 b3_desktop_rest.tar.gz
bucket b4 b4_pgm.tar.gz
log "CHAIN3_END"
