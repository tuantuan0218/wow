#!/bin/bash
# agdoor.sh — 由 Harness App 上下文启动的门进程：轮询 /tmp/agcmd，逐条执行并落结果。
# (App 子进程继承其 TCC 授权 → 截屏/键鼠可用；owner 已授意)
while true; do
  if [ -s /tmp/agcmd ]; then
    : > /tmp/agout
    bash /tmp/agcmd >> /tmp/agout 2>&1
    mv /tmp/agcmd /tmp/agcmd.done
  fi
  sleep 1
done
