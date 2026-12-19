#!/bin/bash
# uu_air_cmd.sh — 经 UU远程 端口映射隧道在艾尔执行命令（永久稳定通道）
# 前提: UU远程主程序在跑 + 「air-ssh」映射规则活着（本地2222 → 艾尔127.0.0.1:22）
# 用法: uu_air_cmd.sh "命令"     （命令含单引号需自行转义）
# 实测: UU_TUNNEL_SSH_OK / MacBookAir10,1 实锤（2026-12-20 04:0x）
set -e
CMD="$1"
[ -z "$CMD" ] && { echo "用法: uu_air_cmd.sh <命令>"; exit 1; }

# 保险：确保 UU 主程序活着（不在则拉起）
if ! powershell -NoProfile -Command "(Get-Process GameViewer -ErrorAction SilentlyContinue).Id" 2>/dev/null | grep -qE '[0-9]'; then
  powershell -NoProfile -Command "Start-Process 'C:\Program Files\Netease\GameViewer\bin\GameViewerLauncher.exe'"
  sleep 12
fi

/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o ConnectTimeout=10 \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
  -p 2222 zhaozicheng@127.0.0.1 "$CMD"
