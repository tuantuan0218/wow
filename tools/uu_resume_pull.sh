#!/bin/bash
# uu_resume_pull.sh — UU 通道(air-uu=127.0.0.1:2222)断点续传拉取
# 用法: uu_resume_pull.sh <air绝对路径> <本地输出文件>
# 原理: tail -c +$(已收+1) 续传到 .part，完成校验尺寸
set -u
SSH="ssh -T -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -p 2222 zhaozicheng@127.0.0.1"
SRC="$1"; OUT="$2"
[ -z "$SRC" ] || [ -z "$OUT" ] && { echo "用法: $0 <air路径> <本地输出>"; exit 1; }
RB=$($SSH "stat -f %z '$SRC'" 2>/dev/null) || { echo "[resume] 取远端尺寸失败"; exit 1; }
CUR=0
[ -f "$OUT.part" ] && CUR=$(wc -c < "$OUT.part" | tr -d ' ')
echo "[resume] $SRC -> $OUT remote=$RB local=$CUR"
while [ "$CUR" -lt "$RB" ]; do
  OFF=$((CUR + 1))
  $SSH "tail -c +$OFF '$SRC'" >> "$OUT.part" 2>/dev/null
  CUR=$(wc -c < "$OUT.part" | tr -d ' ')
  echo "[resume] progress $CUR/$RB"
  if [ "$CUR" -lt "$RB" ]; then
    # 断了：检查远端尺寸是否变化（变了就 abort，包被改动）
    RB2=$($SSH "stat -f %z '$SRC'" 2>/dev/null)
    [ "$RB2" != "$RB" ] && { echo "[resume] 远端尺寸变化 $RB->$RB2，中止"; exit 1; }
    sleep 2
  fi
done
if [ "$CUR" = "$RB" ]; then
  mv "$OUT.part" "$OUT"
  echo "[resume] OK $CUR bytes"
  $SSH "shasum -a 256 '$SRC'" 2>/dev/null
  sha256sum "$OUT"
else
  echo "[resume] 尺寸溢出/不符 local=$CUR remote=$RB"
  exit 1
fi
