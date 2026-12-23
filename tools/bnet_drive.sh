#!/usr/bin/env bash
# bnet_drive.sh — 战网部署 Ralph 循环驱动（v1：sudo校验→提权续跑→巡检→GUI兜底决策）
# 用法: bash tools/bnet_drive.sh <pw-file>   (pw 文件首行=Mac sudo 密码；不入库，走 stdin)
# 铁律: 密码不外贴；每步产出写 .longtask/bnet_drive.log
set -u
PW_FILE="${1:?usage: bnet_drive.sh <pw-file>}"
PW="$(head -1 "$PW_FILE" | tr -d '\r\n')"
LOG=".longtask/bnet_drive.log"
say() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }

# 1) sudo 校验
SUDO_OK=$(printf '%s\n' "$PW" | ssh -o ConnectTimeout=25 -o BatchMode=yes zhaozicheng@air "tr -d '\r' | bash -s" <<'REMOTE'
read -r P
if printf '%s\n' "$P" | sudo -S -k -v 2>/dev/null; then echo SUDO_OK; else echo SUDO_FAIL; fi
REMOTE
) || SUDO_FAIL
if [ "$SUDO_OK" != "SUDO_OK" ]; then say "FATAL sudo 校验失败"; exit 9; fi
say "[1/5] sudo ok"

# 2) 提权续跑 Setup（协议参数来自 bna_2 日志 respawn 原文）
ssh -o ConnectTimeout=25 -o BatchMode=yes zhaozicheng@air "tr -d '\r' | bash -s" <<REMOTE | tee -a "$LOG"
read -r P
printf '%s\n' "\$P" | sudo -S -k -v 2>/dev/null || { echo SUDO_FAIL; exit 9; }
mkdir -p ~/bin
cat > ~/bin/bnet_elevate.sh <<'EOS'
#!/bin/bash
exec "/Users/zhaozicheng/Downloads/bns/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup" --cmdver=2 --elevated --locale=zhCN --mode=setup --region=CN --session=16591544525676386718
EOS
chmod +x ~/bin/bnet_elevate.sh
launchctl asuser \$(id -u zhaozicheng) sudo -u zhaozicheng nohup /Users/zhaozicheng/bin/bnet_elevate.sh >/tmp/bnet_elevate.log 2>&1 &
sleep 6
pgrep -fl "Battle.net-Setup" || echo "SETUP_NOT_RUNNING"
L=\$(ls -t /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-*.log | head -1)
echo "LOG=\$L"; tail -12 "\$L"
REMOTE

# 3) 巡检：安装产物 + 新日志判定
ssh -o ConnectTimeout=25 -o BatchMode=yes zhaozicheng@air "tr -d '\r' | bash -s" <<'REMOTE' | tee -a .longtask/bnet_drive.log
echo "==PRODUCT=="
ls -la /Applications/Battle.net.app/Contents/MacOS/ 2>/dev/null || echo "NO_APP_YET"
echo "==PROC=="
pgrep -fl "Battle.net"
echo "==LATEST_LOG=="
L=$(ls -t /Users/Shared/Battle.net/Setup/bna_2/Logs/battle.net-setup-*.log | head -1)
tail -6 "$L"
REMOTE

say "[3/5] 巡检完成，按输出判定下一步（GUI 兜底见 bnet_drive_notes）"
