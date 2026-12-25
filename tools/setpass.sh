#!/bin/bash
# setpass.sh — 经 sudo 重置 zhaozicheng 密码为 VncWow2026（owner 全量明文授权 2026-12-25）
exec > /Users/zhaozicheng/setpass.log 2>&1
sudo sysadminctl -resetPasswordFor zhaozicheng -newPassword 'VncWow2026'
echo "sysadminctl rc=$?"
sudo dscl . -authonly zhaozicheng VncWow2026
echo "authonly rc=$?"
