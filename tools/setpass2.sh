#!/bin/bash
exec > /Users/zhaozicheng/setpass2.log 2>&1
sudo fdesetup status
echo "---dscl passwd---"
sudo dscl . -passwd /Users/zhaozicheng VncWow2026 </dev/null
echo "passwd rc=$?"
sudo dscl . -authonly zhaozicheng VncWow2026
echo "authonly rc=$?"
