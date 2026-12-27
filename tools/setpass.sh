#!/bin/bash
PW_FILE="$(dirname "$0")/../.longtask/_vnc_pw.txt"; PW=$(cat "$PW_FILE")
# setpass.sh — 经 sudo 重置 zhaozicheng 密码为 "$PW"（owner 全量明文授权 2026-12-25）
exec > /Users/zhaozicheng/setpass.log 2>&1
sudo sysadminctl -resetPasswordFor zhaozicheng -newPassword "$PW"
echo "sysadminctl rc=$?"
sudo dscl . -authonly zhaozicheng "$PW"
echo "authonly rc=$?"
