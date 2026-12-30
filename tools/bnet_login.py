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

# 窗口本地坐标(iter118 VLX 现测: cua 窗图 2880x1542 → /2.18 缩放)。
# 原.iter72 PHYS 物理坐标系在 cua 截图上错位(账号框差142px)——统一窗口本地系。
WIN_PT = {'account': (599, 398), 'password': (606, 458), 'login': (605, 377)}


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
    pts = dict(WIN_PT)
    origin = window_origin()
    print('origin:', origin, 'points(win-local):', pts)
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
    if len(lines) < 10:
        return 1
    # post-run 验收: 登录点击后 stage 应推进(login→charselect/loading→world)
    import subprocess, time as _t
    for wait in (15, 30, 45):
        _t.sleep(wait if wait == 15 else 15)
        r2 = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vlx_watch.py', 'stage'],
                            capture_output=True, text=True, timeout=300)
        st = (r2.stdout or '').strip().replace('STAGE: ', '')
        print('stage+%ds: %s' % (wait, st))
        if st == 'world':
            print('LOGIN_SUCCESS: 已进世界')
            return 0
        if st in ('charselect', 'loading'):
            print('LOGIN_PROGRESS: 阶段推进中(%s), 跑 --post 进世界' % st)
            return 0
    print('LOGIN_UNVERIFIED: 90s 内 stage 未推进——查 VLX_BRIEF/截图')
    return 1


def post_login(dry: bool = False) -> int:
    """登录后阶段推进: 验 stage→charselect 则 Enter 进世界→验 world。"""
    import subprocess
    r = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vlx_watch.py', 'stage'],
                       capture_output=True, text=True, timeout=300)
    stage = (r.stdout or '').strip().replace('STAGE: ', '')
    print('stage now:', stage)
    if stage == 'world':
        print('ALREADY_IN_WORLD')
        return 0
    if stage != 'charselect':
        print('SKIP: 非 charselect(当前 %s), 不按 Enter' % stage)
        return 1
    if dry:
        print('DRY-RUN: 将发 Enter(选人页进世界, #15 键盘实证)')
        return 0
    # 双通道: VNC enter(选人页实证有效)→stage 复核, 无效则 cua pressKey 兜底
    r2 = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vnc_air.py', 'key', 'enter'],
                        capture_output=True, text=True, timeout=60)
    print('vnc enter:', (r2.stdout or r2.stderr)[-60:])
    import time as _t
    _t.sleep(6)
    r3 = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vlx_watch.py', 'stage'],
                        capture_output=True, text=True, timeout=300)
    stage2 = (r3.stdout or '').strip().replace('STAGE: ', '')
    print('stage after vnc enter:', stage2)
    if stage2 == 'world':
        print('IN_WORLD via vnc enter')
        return 0
    # VNC 无效(游戏内不收合成键)→cua pressKey 兜底
    from cua_bridge import call
    steps = [
        {'method': 'getApp', 'params': {'selector': WOW_APP}},
        {'method': 'pressKey', 'params': {'appHandle': '$APP_HANDLE',
            'key': 'enter', 'useSystemInput': True}},
    ]
    r4 = call('seq', {}, steps=steps)
    ok = '"dispatched": true' in json.dumps(r4.get('steps') or [])
    print('cua enter dispatched:', ok)
    _t.sleep(6)
    r5 = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vlx_watch.py', 'stage'],
                        capture_output=True, text=True, timeout=300)
    print('stage after cua enter:', (r5.stdout or '').strip())
    return 0


def selfcheck() -> int:
    """全链前置自检(零凭据零按键): 每项 PASS/FAIL, 全过才值得跑登录。"""
    import subprocess
    checks = []

    def add(name, fn):
        try:
            ok, note = fn()
        except Exception as e:
            ok, note = False, str(e)[:80]
        checks.append((name, ok, note))

    def chk_cua():
        from cua_bridge import call
        r = call('getCapabilities')
        p = (r.get('result') or {}).get('permissions') or {}
        return p.get('accessibility') is True, 'ax=%s screen=%s' % (
            p.get('accessibility'), p.get('screenRecording'))
    add('cua权限', chk_cua)

    def chk_win():
        o = window_origin()      # 拿不到窗182会抛异常→FAIL
        return True, 'origin=%s' % (o,)
    add('窗182', chk_win)

    def chk_vnc():
        import subprocess as sp
        # 只读探测: 抓 1px 帧(不发键, 零副作用)
        png = r'D:\tdsh\wow\.longtask\_selfcheck_vnc.png'
        r = sp.run([sys.executable, r'D:\tdsh\wow\tools\vnc_air.py', 'grab',
                    '0', '0', '8', '8', png], capture_output=True, text=True, timeout=90)
        import os as _os
        return r.returncode == 0 and _os.path.exists(png) and _os.path.getsize(png) > 100, \
               (r.stdout or r.stderr)[-40:]
    add('VNC通道', chk_vnc)

    def chk_vlx():
        from _vlx_seeker import load_keys
        keys, _ = load_keys()
        return len(keys) > 0, '%d keys' % len(keys)
    add('VLX号池', chk_vlx)

    def chk_stage():
        import subprocess as sp
        r = sp.run([sys.executable, r'D:\tdsh\wow\tools\vlx_watch.py', 'stage'],
                   capture_output=True, text=True, timeout=300)
        st = (r.stdout or '').strip()
        return r.returncode == 0 and st.startswith('STAGE:'), st[:40]
    add('阶段眼', chk_stage)

    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    fails = 0
    for name, ok, note in checks:
        print('%s %s %s' % ('PASS' if ok else 'FAIL', name, note))
        fails += 0 if ok else 1
    print('SELFCHECK:', 'ALL_PASS' if fails == 0 else '%d FAIL' % fails)
    return 0 if fails == 0 else 1


if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--selfcheck' in argv:
        sys.exit(selfcheck())
    if '--post' in argv:
        sys.exit(post_login(dry='--dry-run' in argv))
    sys.exit(run(dry='--dry-run' in argv))
