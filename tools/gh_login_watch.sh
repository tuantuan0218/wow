#!/bin/bash
# gh_login_watch.sh — 盯艾尔 v2 登录循环结果（GH_LOGIN_RESULT 唤醒）
while true; do
  sleep 60
  R=$(/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null zhaozicheng@192.168.1.12 "cat /tmp/gh_login_result.txt 2>/dev/null" 2>/dev/null)
  [ -n "$R" ] && { echo "GH_LOGIN_RESULT: $R"; break; }
done
