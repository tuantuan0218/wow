# -*- coding: utf-8 -*-
"""bnet_login.py — 艾尔 WoW 登录界面自动登录(密码到位即插即跑)。

前置: STAGE=login(适龄页已点掉), WoW 前台(cua activate 已实证)。
链路: 点账号框→typeText 账号→点密码框→typeText 密码→点登入。
凭据: 账号 155878451(WTF/Account 实证); 密码读 .longtask/_creds/bnet_*.txt
      (最新一个, 明文一行; 不入库不上卡不进聊天记录)。
坐标: 窗182 bounds 用 listWindows 实时取, 禁硬编码。

用法: python tools/bnet_login.py [--dry-run]
  dry-run: 只打印将要执行的步骤与坐标换算, 不发任何输入。
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, r'D:\tdsh\wow\tools')
from cua_bridge import call  # noqa: E402

WORK = r'D:\tdsh\wow\.longtask'
CREDS = os.path.join(WORK, '_creds', 'bnet_*.txt')
ACCOUNT = '155878451'
WOW_APP = '/Applications/World of Warcraft/_forever_/World of Warcraft.app'

# 物理像素坐标(iter72 视觉实测, 窗口原点实时换算)
PHYS = {'account': (1438, 940), 'password': (1438, 1017), 'login': (1438, 1190)}


def load_password() -> str | None:
    files = sorted(glob.glob(CREDS))
    if not files:
        return None
    try:
        return open(files[-1], encoding='utf-8').read().strip()
    except OSError:
        return None


def window_origin() -> tuple:
    """窗182 的逻辑原点(bounds x,y)。"""
    r = call('listWindows', {'appHandle': '$APP_HANDLE'})
    wins = ((r.get('last') or {}).get('result')) or []
    for w in wins:
        if w.get('windowId') == '182':
            b = w.get('bounds') or {}
            return int(b.get('x', 59)), int(b.get('y', 65))
    raise RuntimeError('listWindows 无窗182')


def phys_to_win(pt: tuple, origin: tuple) -> tuple:
    """物理像素 → 窗口本地坐标: /2 再减原点。"""
    return (int(pt[0]) // 2 - origin[0], int(pt[1]) // 2 - origin[1])


def run(dry: bool = False) -> int:
    pwd = load_password()
    if not pwd:
        print('NO_CREDENTIALS: .longtask/_creds/bnet_*.txt 不存在——等 owner 供给')
        return 2
    origin = window_origin()
    pts = {k: phys_to_win(v, origin) for k, v in PHYS.items()}
    print('origin:', origin, 'points:', pts)
    if dry:
        print('DRY-RUN: 5 步(getApp+getState+click/type*4) 未发送')
        return 0
    steps = [
        {'method': 'getApp', 'params': {'selector': WOW_APP}},
        {'method': 'getState', 'params': {'appHandle': '$APP_HANDLE',
         'windowId': '182', 'maxElements': 2000, 'maxDepth': 24}},
    ]
    for key in ('account', 'password'):
        x, y = pts[key]
        steps.append({'method': 'mouseMove', 'params': {'appHandle': '$APP_HANDLE',
                      'windowId': '182', 'x': x, 'y': y, 'useSystemInput': True}})
        steps.append({'method': 'click', 'params': {'appHandle': '$APP_HANDLE',
                     'windowId': '182', 'x': x, 'y': y, 'useSystemInput': True}})
        steps.append({'method': 'typeText', 'params': {'appHandle': '$APP_HANDLE',
                     'text': ACCOUNT if key == 'account' else pwd}})
    x, y = pts['login']
    steps.append({'method': 'mouseMove', 'params': {'appHandle': '$APP_HANDLE',
                  'windowId': '182', 'x': x, 'y': y, 'useSystemInput': True}})
    steps.append({'method': 'click', 'params': {'appHandle': '$APP_HANDLE',
                 'windowId': '182', 'x': x, 'y': y, 'useSystemInput': True}})
    r = call('seq', {}, steps=steps)
    lines = r.get('steps') or []
    print('steps done:', len(lines))
    return 0 if len(lines) >= 10 else 1


if __name__ == '__main__':
    sys.exit(run(dry='--dry-run' in sys.argv))
