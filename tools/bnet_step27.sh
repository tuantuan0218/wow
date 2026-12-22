#!/bin/bash
# bnet_step27.sh — 读安装器嵌入式配置
echo "== Settings.json =="
cat /tmp/bnet_setup_cn/Battle.net-Setup-CN.app/Contents/Resources/Settings.json; echo
echo "== 国际版对照 =="
cat /tmp/bnet_setup/Battle.net-Setup.app/Contents/Resources/Settings.json 2>/dev/null; echo
echo "== Info.plist 全文 =="
plutil -p /tmp/bnet_setup_cn/Battle.net-Setup-CN.app/Contents/Info.plist | head -40
