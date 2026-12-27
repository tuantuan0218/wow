#!/bin/bash
# air_cua_check.sh — 艾尔 CUA 三关体检（只读，零按键注入）。
# 关1: GUI 会话（console 用户 + WindowServer 活）
# 关2: 本机截屏（screencapture 可出图 → TCC 屏录已授）
# 关3: CUA 截屏（dsh headless 可截 → CUA 可用）
export PATH="$HOME/.local/bin:$PATH"
fail=0
# 关1
u=$(stat -f %Su /dev/console 2>/dev/null)
pgrep -x WindowServer >/dev/null && ws=OK || ws=DEAD
if [ -n "$u" ] && [ "$u" != "loginwindow" ] && [ "$ws" = OK ]; then
  echo "G1 GUI_SESSION: PASS user=$u ws=$ws"
else
  echo "G1 GUI_SESSION: FAIL user=${u:-none} ws=$ws"; fail=1
fi
# 关2
tmp2=/private/tmp/agcua_g2_$$.png
screencapture -x "$tmp2" >/dev/null 2>&1
if [ -s "$tmp2" ]; then
  echo "G2 SCREENCAPTURE: PASS $(stat -f %z "$tmp2")B"
else
  echo "G2 SCREENCAPTURE: FAIL (TCC 屏录未授权, owner 侧授眼)"; fail=1
fi
rm -f "$tmp2"
# 关3
tmp3=/private/tmp/agcua_g3_$$.png
dsh --profile headless "用你的截屏工具把屏幕保存为 $tmp3，只回复 OK 或 FAIL" >/dev/null 2>&1
if [ -s "$tmp3" ]; then
  echo "G3 CUA_CAPTURE: PASS $(stat -f %z "$tmp3")B"
else
  echo "G3 CUA_CAPTURE: FAIL (CUA 无法出图)"; fail=1
fi
rm -f "$tmp3"
echo "AIR_CUA_CHECK: $([ $fail = 0 ] && echo ALL_PASS || echo HAS_FAIL)"
exit $fail
