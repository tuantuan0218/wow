#!/bin/bash
echo ===KILL_MODAL===
sudo -n pkill -f 'Blizzard Error' 2>/dev/null; echo "rc=$?"
echo ===BNS_CHECK===
ls -la /Users/zhaozicheng/Downloads/bns/ 2>/dev/null || echo NO_BNS_DIR
ls /Users/zhaozicheng/Downloads/ | head -10
echo ===DONE===
