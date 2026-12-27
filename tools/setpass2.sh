#!/bin/bash
exec > /Users/zhaozicheng/setpass2.log 2>&1
sudo fdesetup status
echo "---dscl passwd---"
PW_FILE="$(dirname "$0")/../.longtask/_vnc_pw.txt"; PW=$(cat "$PW_FILE")
sudo dscl . -passwd /Users/zhaozicheng "$PW" </dev/null
echo "passwd rc=$?"
sudo dscl . -authonly zhaozicheng "$PW"
echo "authonly rc=$?"
