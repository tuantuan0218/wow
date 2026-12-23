#!/bin/sh
# airbak_chain2.sh — owner 令（12-23 深夜）：D:/I: 禁写；260626 放弃→J 解锁；全部落 J:/AirBackup/b20261223
S=/Users/zhaozicheng/.air_backup_staging
DEST=J:/AirBackup/b20261223
cd /Users/zhaozicheng
WIN="ssh -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=no administrator@192.168.1.2"
log(){ echo "[$(date '+%m%d %H:%M:%S')] $*" >> $S/airbak_chain.log; }
push2(){
  n=0
  while [ $n -lt 2 ]; do
    n=$((n+1))
    tar cf - -C $S "$1" | $WIN "tar -xf - -C $DEST" && return 0
    log "push $1 try $n FAIL"
    sleep 30
  done
  return 1
}

# b1 一个人的宇宙（9.8G）
[ -f $S/b1.done ] || {
  if [ ! -f $S/b1.sha ]; then
    log "b1 czf START"
    tar czf $S/b1_universe.tar.gz -C Downloads 一个人的宇宙 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b1_universe.tar.gz > $S/b1.sha
    log "b1 czf rc=$rc size=$(stat -f%z $S/b1_universe.tar.gz)"
  else
    log "b1 czf 复用"
  fi
  push2 b1_universe.tar.gz && touch $S/b1.done && log "b1 OK→J:" || log "b1 PUSH_FAIL"
}

# b5 Downloads 零散工程+散文件（排除已备份6项+B1）
[ -f $S/b5.done ] || {
  if [ ! -f $S/b5.sha ]; then
    log "b5 list+czf"
    : > $S/b5.list
    (cd Downloads && for f in * .*; do
       [ "$f" = "." -o "$f" = ".." ] && continue
       [ -e "$f" ] || continue
       case "$f" in 一个人的宇宙|再见*|敕勒歌*|break*|沙丘*|执念*|温州面馆*) continue;; esac
       printf '%s\0' "Downloads/$f"
     done) >> $S/b5.list
    tar czf $S/b5_downloads_rest.tar.gz --null -T $S/b5.list 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b5_downloads_rest.tar.gz > $S/b5.sha
    log "b5 czf rc=$rc size=$(stat -f%z $S/b5_downloads_rest.tar.gz)"
  else
    log "b5 czf 复用"
  fi
  push2 b5_downloads_rest.tar.gz && touch $S/b5.done && log "b5 OK→J:" || log "b5 PUSH_FAIL"
}

# b0 Documents+Pictures+Movies+任务书（不含 staging，避免打包桶 tar）
[ -f $S/b0.done ] || {
  if [ ! -f $S/b0.sha ]; then
    log "b0 czf"
    tar czf $S/b0_misc.tar.gz -C /Users/zhaozicheng Documents Pictures Movies air_backup_task.md 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b0_misc.tar.gz > $S/b0.sha
    log "b0 czf rc=$rc size=$(stat -f%z $S/b0_misc.tar.gz)"
  else
    log "b0 czf 复用"
  fi
  push2 b0_misc.tar.gz && touch $S/b0.done && log "b0 OK→J:" || log "b0 PUSH_FAIL"
}

# b2 ~/Music/Logic（18G）
[ -f $S/b2.done ] || {
  if [ ! -f $S/b2.sha ]; then
    log "b2 czf"
    tar czf $S/b2_music_logic.tar.gz -C /Users/zhaozicheng/Music Logic 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b2_music_logic.tar.gz > $S/b2.sha
    log "b2 czf rc=$rc size=$(stat -f%z $S/b2_music_logic.tar.gz)"
  else
    log "b2 czf 复用"
  fi
  push2 b2_music_logic.tar.gz && touch $S/b2.done && log "b2 OK→J:" || log "b2 PUSH_FAIL"
}

# b3 Desktop 去掉 pgm（13G）
[ -f $S/b3.done ] || {
  if [ ! -f $S/b3.sha ]; then
    log "b3 list+czf"
    : > $S/b3.list
    (cd Desktop && for f in * .*; do
       [ "$f" = "." -o "$f" = ".." ] && continue
       [ -e "$f" ] || continue
       [ "$f" = "pgm" ] && continue
       printf '%s\0' "Desktop/$f"
     done) >> $S/b3.list
    tar czf $S/b3_desktop_rest.tar.gz --null -T $S/b3.list 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b3_desktop_rest.tar.gz > $S/b3.sha
    log "b3 czf rc=$rc size=$(stat -f%z $S/b3_desktop_rest.tar.gz)"
  else
    log "b3 czf 复用"
  fi
  push2 b3_desktop_rest.tar.gz && touch $S/b3.done && log "b3 OK→J:" || log "b3 PUSH_FAIL"
}

# b4 pgm（20G）
[ -f $S/b4.done ] || {
  if [ ! -f $S/b4.sha ]; then
    log "b4 czf"
    tar czf $S/b4_pgm.tar.gz -C Desktop pgm 2>>$S/airbak_chain.log
    rc=$?
    shasum -a 256 $S/b4_pgm.tar.gz > $S/b4.sha
    log "b4 czf rc=$rc size=$(stat -f%z $S/b4_pgm.tar.gz)"
  else
    log "b4 czf 复用"
  fi
  push2 b4_pgm.tar.gz && touch $S/b4.done && log "b4 OK→J:" || log "b4 PUSH_FAIL"
}

log "CHAIN2_END"
