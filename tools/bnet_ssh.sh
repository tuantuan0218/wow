#!/usr/bin/env bash
# bnet_ssh.sh — 统一的 Mac(艾尔) ssh stdin 执行器：bnet_ssh.sh <script-file>
# 铁律(2026-12-23 实测)：ssh 绝不能带 -n —— -n 把 stdin 钉死到 /dev/null，
# 远端 bash -s 永远读到 0 字节；必须 -T(禁tty) + 文件重定向/管道喂 stdin。
# 用裸 IP（不走 Host air 别名，避开 UserKnownHostsFile=/dev/null 的重警告）。
set -eu
F="${1:?usage: bnet_ssh.sh <script-file>}"
T=$(mktemp)
tr -d '\r' < "$F" > "$T"
exec ssh -T -o BatchMode=yes -o ConnectTimeout=25 zhaozicheng@192.168.1.12 "bash -s" < "$T"
