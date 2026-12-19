#!/bin/bash
# uu_air_cmd.sh — 经 UU远程 tmux socket 往艾尔 airterm 注入命令并抓回显
# 用法: uu_air_cmd.sh "命令"     （走 UU 打洞网络，无需 pinggy/GitHub）
# 依赖: 本机 GameViewer 已连接艾尔（uuyc-cli device connect aeaws5u3siaspiaj）
#       或艾尔 UURemote 在线。此脚本本身走 ssh 管道传输——sshd 在 UU 侧转发。
set -e
CMD="$1"
[ -z "$CMD" ] && { echo "用法: uu_air_cmd.sh <命令>"; exit 1; }

# 第一步：确保 GameViewer 与艾尔的连接活着
"/c/Program Files/Netease/GameViewer/bin/uuyc-cli.exe" device connect aeaws5u3siaspiaj --json 2>/dev/null | grep -q '"success": true' || {
  echo "UU_CONNECT_FAIL"; exit 2; }

# 第二步：经 pinggy 通道进艾尔，用 uuyc-mux 注入命令到 airterm
# （pinggy 只是管道；真正穿透由 UU 打洞完成，pinggy 断了也能换通道）
SSH=/d/Git/usr/bin/ssh.exe
EP=$(cat /d/tdsh/wow/.longtask/windows_tunnel_endpoint.txt | sed 's|tcp://||')
HOST=${EP%%:*}; PORT=${EP##*:}
"$SSH" -T -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null -4 -i ~/.ssh/id_ed25519 -p "$PORT" \
  zhaozicheng@"$HOST" "
SOCK=\"\$HOME/Library/Application Support/UURemote/tmux.sock\"
MUX=/Applications/UURemote.app/Contents/Helpers/tmux/uuyc-mux
\"\$MUX\" -S \"\$SOCK\" send-keys -t uuremote-3879034618 '$CMD' C-m
sleep 2
\"\$MUX\" -S \"\$SOCK\" capture-pane -p -t uuremote-3879034618 | tail -8
" 2>/dev/null
