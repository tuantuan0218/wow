#!/bin/bash
# air_pull_stream.sh — 单文件单流慢速拉取（针对艾尔 2.4G WiFi 低带宽优化）
# 用法: air_pull_stream.sh <air相对路径> <J盘输出目录> [--delete-remote]
set -u
SSH_BIN="ssh"; SSH_HOST="air-uu"
SRC="$1"; OUT_DIR="$2"; DEL=0
[ "${3:-}" = "--delete-remote" ] && DEL=1
[ -z "$SRC" ] && { echo "用法: $0 <air路径> <输出目录> [--delete-remote]"; exit 1; }
mkdir -p "$OUT_DIR"
NAME=$(basename "$SRC")
OUT="$OUT_DIR/${NAME}.stream"
SHA="$OUT.sha256"
# 单流 cat 拉取（ssh直通无tar开销）
echo "[pull] $SRC -> $OUT"
if ssh "$SSH_HOST" "cat '$SRC'" > "$OUT.part" 2>/dev/null; then
  RB=$(ssh "$SSH_HOST" "stat -f %z '$SRC'" 2>/dev/null)
  LB=$(wc -c < "$OUT.part" | tr -d ' ')
  if [ "$RB" = "$LB" ] && [ "$LB" -gt 0 ]; then
    mv "$OUT.part" "$OUT"
    S=$(sha256sum "$OUT" | awk '{print $1}')
    printf '%s  %s\n' "$S" "$NAME" > "$SHA"
    echo "[pull] OK $LB bytes, sha256=$S"
    if [ $DEL -eq 1 ]; then
      ssh "$SSH_HOST" "rm -f '$SRC'" && echo "[pull] 远端已删"
    fi
  else
    echo "[pull] 尺寸不符: 远端$RB vs 本地$LB，保留.part"
    exit 1
  fi
else
  echo "[pull] 传输失败，保留.part"
  exit 1
fi
