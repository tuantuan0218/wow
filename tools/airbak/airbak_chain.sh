#!/bin/sh
# airbak_chain.sh — 艾尔补备份全链（2026-12-23 晚）
# 桶序: b1 一个人的宇宙(D:) / b5 Downloads零散(D:) / b0 misc(D:) / b2 Music-Logic(I:抽取) / b3 Desktop去pgm(按大小) / b4 pgm(按大小)
# 通道: Mac本地gzip压缩 → tar流 经 Air→Windows sshd(Medium-IL) → bsdtar 落 D:/I:
# 铁律: 全程不碰 J:（260626 雕刻证据保护）
S=/Users/zhaozicheng/.air_backup_staging
cd /Users/zhaozicheng
WIN="ssh -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=no administrator@192.168.1.2"
log(){ echo "[$(date '+%m%d %H:%M:%S')] $*" >> $S/airbak_chain.log; }
echo "chain start $(date)" > $S/airbak_chain.log

# ---- b1 一个人的宇宙 (9.8G raw → tar.gz 文件 → D:) ----
[ -f $S/b1.done ] || {
  log "b1 START czf"
  tar czf $S/b1_universe.tar.gz -C Downloads 一个人的宇宙 2>>$S/airbak_chain.log
  log "b1 czf rc=$? size=$(stat -f%z $S/b1_universe.tar.gz)"
  shasum -a 256 $S/b1_universe.tar.gz > $S/b1.sha
  tar cf - -C $S b1_universe.tar.gz | $WIN "tar -xf - -C D:/tdsh/air_backup_20261223" && touch $S/b1.done && log "b1 OK→D:" || log "b1 PUSH_FAIL"
}

# ---- b5 Downloads 零散工程+散文件 (排除已备份6个+B1) → D: ----
[ -f $S/b5.done ] || {
  log "b5 START list"
  : > $S/b5.list
  (cd Downloads && for f in * .*; do
     [ "$f" = "." -o "$f" = ".." ] && continue
     [ -e "$f" ] || continue
     case "$f" in 一个人的宇宙|再见*|敕勒歌*|break*|沙丘*|执念*|温州面馆*) continue;; esac
     printf '%s\0' "Downloads/$f"
   done) >> $S/b5.list
  tar czf $S/b5_downloads_rest.tar.gz --null -T $S/b5.list 2>>$S/airbak_chain.log
  log "b5 czf rc=$? size=$(stat -f%z $S/b5_downloads_rest.tar.gz)"
  shasum -a 256 $S/b5_downloads_rest.tar.gz > $S/b5.sha
  tar cf - -C $S b5_downloads_rest.tar.gz | $WIN "tar -xf - -C D:/tdsh/air_backup_20261223" && touch $S/b5.done && log "b5 OK→D:" || log "b5 PUSH_FAIL"
}

# ---- b0 Documents+Pictures+Movies+staging+任务书 → D: ----
[ -f $S/b0.done ] || {
  log "b0 START"
  tar czf $S/b0_misc.tar.gz -C /Users/zhaozicheng Documents Pictures Movies .air_backup_staging air_backup_task.md 2>>$S/airbak_chain.log
  log "b0 czf rc=$? size=$(stat -f%z $S/b0_misc.tar.gz)"
  shasum -a 256 $S/b0_misc.tar.gz > $S/b0.sha
  tar cf - -C $S b0_misc.tar.gz | $WIN "tar -xf - -C D:/tdsh/air_backup_20261223" && touch $S/b0.done && log "b0 OK→D:" || log "b0 PUSH_FAIL"
}

# ---- b2 ~/Music/Logic (18G → 流式抽取 → I:) 双次重试 ----
[ -f $S/b2.done ] || {
  log "b2 START stream→I:"
  n=0
  while [ $n -lt 2 ]; do
    n=$((n+1))
    tar czf - -C /Users/zhaozicheng/Music Logic 2>>$S/airbak_chain.log | $WIN "tar -xzf - -C I:/air_backup_20261223" && { touch $S/b2.done; log "b2 OK (try $n)"; break; }
    log "b2 try $n FAIL"
    sleep 30
  done
}

# ---- b3 Desktop 去掉 pgm (13G → tar.gz 文件 → 按大小落 D:/I:) ----
[ -f $S/b3.done ] || {
  log "b3 START list"
  : > $S/b3.list
  (cd Desktop && for f in * .*; do
     [ "$f" = "." -o "$f" = ".." ] && continue
     [ -e "$f" ] || continue
     [ "$f" = "pgm" ] && continue
     printf '%s\0' "Desktop/$f"
   done) >> $S/b3.list
  tar czf $S/b3_desktop_rest.tar.gz --null -T $S/b3.list 2>>$S/airbak_chain.log
  log "b3 czf rc=$? size=$(stat -f%z $S/b3_desktop_rest.tar.gz)"
  shasum -a 256 $S/b3_desktop_rest.tar.gz > $S/b3.sha
  tar cf - -C $S b3_desktop_rest.tar.gz | $WIN "tar -xf - -C D:/tdsh/air_backup_20261223" && touch $S/b3.done && log "b3 OK→D:" || log "b3 PUSH_FAIL"
}

# ---- b4 pgm (20G → tar.gz 文件 → ≤13G落D: / ≤19G落I: / 否则留owner) ----
[ -f $S/b4.done ] || {
  log "b4 START czf"
  tar czf $S/b4_pgm.tar.gz -C Desktop pgm 2>>$S/airbak_chain.log
  SZ=$(stat -f%z $S/b4_pgm.tar.gz)
  log "b4 czf rc=$? size=$SZ"
  shasum -a 256 $S/b4_pgm.tar.gz > $S/b4.sha
  if [ $SZ -le 13000000000 ]; then
    tar cf - -C $S b4_pgm.tar.gz | $WIN "tar -xf - -C D:/tdsh/air_backup_20261223" && touch $S/b4.done && log "b4 OK→D:"
  elif [ $SZ -le 19000000000 ]; then
    tar cf - -C $S b4_pgm.tar.gz | $WIN "tar -xf - -C I:/air_backup_20261223" && touch $S/b4.done && log "b4 OK→I:"
  else
    log "b4 TOO_BIG size=$SZ → 留给 owner 决断"
  fi
}

log "CHAIN_END"
