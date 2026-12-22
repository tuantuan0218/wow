#!/bin/bash
# air_probe.sh — one-shot probe of Mac (air) installer/lock state via LAN ssh alias
S='/d/Git/usr/bin/ssh.exe'
MSYS_NO_PATHCONV=1 "$S" -o BatchMode=yes -o ConnectTimeout=8 zhaozicheng@air "$1"
