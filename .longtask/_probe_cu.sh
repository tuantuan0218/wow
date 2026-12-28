#!/bin/bash
ps aux | grep -iE "dsh|harness|computer|cua" | grep -v grep | head -10
echo ---
lsof -iTCP -sTCP:LISTEN -P -n 2>/dev/null | head -25
