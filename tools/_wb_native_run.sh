#!/bin/bash
# workerB: run native gate test inside ZCode binary as plain node (no GUI, no app open)
set -e
B64="__B64_PLACEHOLDER__"
echo "$B64" | base64 -D -i /dev/stdin -o /tmp/wb_native_test.js 2>/dev/null || { echo "$B64" > /tmp/wb_nt.b64; base64 -D -i /tmp/wb_nt.b64 -o /tmp/wb_native_test.js; }
ELECTRON_RUN_AS_NODE=1 '/Applications/ZCode.app/Contents/MacOS/ZCode' /tmp/wb_native_test.js 2>&1
echo "[native-test rc=$?]"