#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""air_level_check.py — 艾尔侧只读等级尺子（零按键注入）。

读链（依次尝试，任一命中即返回）：
  1. WoWChatLog.txt 内 AutoGrind60 的 "HUD 已刷新: lvNN xpPP%" 行
  2. SavedVariables/AutoGrind60.lua（若插件版本落地该导出）
  3. 备用通道：VNC 眼 tools/vnc_air.py 已可用（本脚本暂不直接调用，读不到时在 READ_FAIL 中提示）

输出: SCORE: <lv>（读不到则 exit 2；>=60 exit 0；<60 exit 1）
"""
import re
import sys

sys.path.insert(0, r'D:\tdsh\wow\tools')
from air_ssh import run  # noqa: E402

WOW_ROOT = '/Applications/World of Warcraft/_forever_'
CHATLOG = WOW_ROOT + '/Logs/WoWChatLog.txt'
SAVED = (WOW_ROOT + '/WTF/Account/155878451#2/SavedVariables/AutoGrind60.lua')
GENERAL_LOG = WOW_ROOT + '/Logs/General.log'

RE_CHAT = re.compile(r'lv(\d+)\s+xp(\d+)%')
RE_SAVED = re.compile(r'\["agrLevel"\]\s*=\s*(\d+)')
RE_GENERAL = re.compile(r'AGSTATE\s+lv(\d+)\s+xp(\d+)%')


def parse_level_chat(text):
    """取最后一条 lvNN xpPP%。"""
    best = None
    for m in RE_CHAT.finditer(text or ''):
        best = int(m.group(1))
    return best


def parse_level_saved(text):
    m = RE_SAVED.search(text or '')
    return int(m.group(1)) if m else None


def _remote_read(path, tail=200000):
    rc, out, err = run("tail -c %d '%s' 2>/dev/null" % (tail, path))
    if rc == 0 and out.strip():
        return out
    return ''


def read_level():
    """返回 (level|None, source, note)。"""
    txt = _remote_read(CHATLOG)
    lv = parse_level_chat(txt)
    if lv:
        return lv, 'chatlog', CHATLOG
    txt = _remote_read(SAVED)
    lv = parse_level_saved(txt)
    if lv:
        return lv, 'savedvars', SAVED
    # v1.9e 读链：插件每 60s 裸抛 AGSTATE error → General.log [E][Lua] 行（2026-12-29 实证）
    txt = _remote_read(GENERAL_LOG)
    lv = None
    for m in RE_GENERAL.finditer(txt or ''):
        lv = int(m.group(1))
    if lv:
        return lv, 'general_log', GENERAL_LOG
    # iter81 第4读链: cua 活性检查(等级不可知但可判"客户端活着且在世界窗")——
    # 供监督面区分"客户端死了"vs"活着但读链缺"; 返回 None 不改变 SCORE 语义。
    try:
        from cua_bridge import call
        r = call('listWindows', {'appHandle': '$APP_HANDLE'})
        wins = ((r.get('last') or {}).get('result')) or []
        wow_win = [w for w in wins if w.get('isOnScreen') and w.get('title')]
        if wow_win:
            print('CUA_ALIVE: %s winId=%s' % (wow_win[0].get('title'), wow_win[0].get('windowId')))
    except Exception as e:
        print('CUA_CHECK_FAIL: %s' % str(e)[:120])
    return None, 'none', 'chatlog+savedvars+general_log 均无 lv 数据；备用通道：VNC 眼 tools/vnc_air.py 已可用'


def main():
    lv, src, note = read_level()
    if lv is None:
        print('SCORE: N/A')
        print('READ_FAIL: ' + note)
        return 2
    print('SCORE: %d' % lv)
    print('SOURCE: %s' % src)
    return 0 if lv >= 60 else 1


if __name__ == '__main__':
    sys.exit(main())
