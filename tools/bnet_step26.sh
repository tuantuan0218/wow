#!/bin/bash
# bnet_step26.sh — 从 CN 二进制挖嵌入式 CDN 配置
BIN=/tmp/bnet_setup_cn/Battle.net-Setup-CN.app/Contents/MacOS/Battle.net-Setup
echo "-- netease/leihuo/blzdist 相关 --"
strings "$BIN" | grep -iE 'netease|leihuo|blzdist|oss|aliyun|necdn' | sort -u | head -20
echo "-- 完整 URL --"
strings "$BIN" | grep -oE '(https?://)?[a-z0-9.-]+\.(com|cn|net)[a-zA-Z0-9/._?=%-]*' | grep -viE 'apple|curl|mozilla|w3|openssl|unicode|ietf|sqlite|zlib|boost|github' | sort -u | head -40
echo "-- Resources 目录 --"
ls -la /tmp/bnet_setup_cn/Battle.net-Setup-CN.app/Contents/Resources/ | head -20
echo "-- 嵌入式数据探测（tpr/bnt001） --"
strings "$BIN" | grep -iE 'bnt001|tpr/' | head -10
