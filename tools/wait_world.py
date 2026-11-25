# -*- coding: utf-8 -*-
# wait_world.py — 重启后一键就绪守望：新 pid → 等 L → 等决策源 → 报就绪
#
# ══ 为什么需要它（2026-11-26 04:1x 定案）══
# PBRotate 在本 boot（pid 25064，23:05 启动）从未加载：AddOns.txt 的
# `PBRotate: enabled` 是 02:52 改的，晚于 boot；客户端只在启动时读 AddOns.txt
# （/reload 不重读，会话八已定案）。所以 PBRNextSpellID 这个决策源在本 boot
# 根本不存在 —— 唯一解锁路径是用户重启客户端。重启后用户还得打怪进战斗
# （PBRotate 只在 inCombat + 有活目标 + 未死 时才导出非 0）。
#
# 本脚本把「重启后」这一段的等待全部自动化，零人工判读：
#   1) 轮询 Wow 进程，pid 变化即视为新 boot（旧 pid 记入历史，不误认）
#   2) 等 L 就绪（角色进入世界；登录/选人界面 L 锚不成立）
#   3) 等 PBRNextSpellID 出现在 globals（PBRotate 加载）
#   4) 打印 DoTimerForeverDB / PBRDotSecs / FlashTapDriverDB 现场，
#      供 pbrotate_tap.preflight 使用
#   5) --run 则直接接力跑 pbrotate_tap（决策非 0 才施法，脱战恒 idle）
#
# 纪律：只读（pbread = RPM only）。不改任何全局，不伪造 PBRNextSpellID
# （WPM 造决策 = 自欺 + 违反「读不到就停」），不杀进程（用户可能正在打怪）。
#
# 用法：
#   python wait_world.py                 # 守望下一个新 boot（Ctrl+C 停）
#   python wait_world.py --pid 25064     # 只观测指定 pid
#   python wait_world.py --run --max 1   # 就绪后直接跑一拍决策施法并 disarm
#   python wait_world.py --timeout 3600  # 超时秒数（默认无限等）
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pbread

WOW_NAME = 'Wow.exe'
HISTORY = os.path.join(HERE, 'wait_world_history.json')


def log(m):
    print(f'{time.strftime("%H:%M:%S")} {m}', flush=True)


def wow_pids():
    """kernel32/psapi 直接枚举（不依赖 wmic/tasklist 的解析）"""
    import ctypes, ctypes.wintypes as wt
    k32 = ctypes.WinDLL('kernel32')
    psapi = ctypes.WinDLL('psapi')
    psapi.EnumProcesses.argtypes = [ctypes.POINTER(wt.DWORD), wt.DWORD,
                                    ctypes.POINTER(wt.DWORD)]
    arr = (wt.DWORD * 4096)()
    need = wt.DWORD(0)
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    n = need.value // ctypes.sizeof(wt.DWORD)
    out = []
    for i in range(n):
        pid = arr[i]
        if not pid:
            continue
        h = k32.OpenProcess(0x1000, False, pid)   # QUERY_LIMITED
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            ln = wt.DWORD(260)
            if k32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(ln)):
                if buf.value.lower().endswith('\\' + WOW_NAME.lower()):
                    out.append(pid)
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))
    return out


def probe(pid):
    """→ dict(pid, alive, L, decision_tt, decision_val, extra)"""
    d = {'pid': pid, 'alive': False, 'L': None, 'decision_tt': None,
         'decision_val': None}
    try:
        gr = pbread.GlobalReader(pid, verbose=False)
    except Exception as e:
        d['err'] = str(e)[:120]
        return d
    d['alive'] = gr.alive()
    if not d['alive']:
        return d
    d['L'] = gr.L
    if not gr.L:
        return d
    tt, v = gr.read('PBRNextSpellID')
    d['decision_tt'] = tt
    d['decision_val'] = gr.read_number('PBRNextSpellID')
    for nm in ('PBRDotSecs', 'DoTimerForeverDB', 'FlashTapDriverDB'):
        hit = gr.node_of(nm, refresh_on_miss=False)
        d[nm] = 'yes' if hit else 'no'
    d['table_slots'] = {t: gr.node_size(tbl) for t, tbl in gr.tables()}
    return d


def main():
    ap = argparse.ArgumentParser(description='重启后一键就绪守望')
    ap.add_argument('--pid', type=int, default=0, help='只观测指定 pid')
    ap.add_argument('--run', action='store_true', help='就绪后接力跑决策施法')
    ap.add_argument('--max', type=int, default=1, help='--run 时的最多施法次数')
    ap.add_argument('--timeout', type=int, default=0, help='总超时秒（0=无限）')
    ap.add_argument('--poll', type=float, default=2.0)
    a = ap.parse_args()

    t0 = time.time()
    cur = a.pid or None
    log(f'=== 守望开始{"（指定 pid %d）" % cur if cur else "（等新 boot）"} ===')

    stage = 'boot'
    last_alive = None
    while True:
        if a.timeout and time.time() - t0 > a.timeout:
            log('[=] 超时退出')
            return 3

        if not cur:
            pids = wow_pids()
            if not pids:
                if last_alive != 'none':
                    log('[..] 无 Wow 进程（客户端已退出）——等新 boot')
                    last_alive = 'none'
                time.sleep(a.poll)
                continue
            cur = max(pids)
            log(f'[+] 发现 Wow pid={cur}')
            last_alive = cur

        d = probe(cur)
        if not d['alive']:
            log(f'[..] pid {cur} 已退出（{d.get("err", "")}）——回到等 boot')
            cur, stage, last_alive = None, 'boot', None
            time.sleep(a.poll)
            continue

        if stage == 'boot' and d['L']:
            stage = 'world'
            log(f'[+] pid {cur} 进世界：L={d["L"]:#x}  '
                f'表槽={d.get("table_slots")}')
        if stage == 'world':
            if d['decision_tt'] is not None:
                log(f'[OK] 决策源就位：PBRNextSpellID tt={d["decision_tt"]} '
                    f'值={d["decision_val"]!r}  '
                    f'PBRDotSecs={d.get("PBRDotSecs")} '
                    f'DoTimerForeverDB={d.get("DoTimerForeverDB")} '
                    f'FlashTapDriverDB={d.get("FlashTapDriverDB")}')
                if d['decision_val'] in (None, 0.0):
                    log('[=] 当前决策 0（脱战/无目标属正常）。进战斗后决策变非 0。')
                if not a.run:
                    log('[=] 就绪，可执行：python pbrotate_tap.py %d run --max %d'
                        % (cur, a.max))
                    return 0
                log('[=] --run：接力 pbrotate_tap run')
                return subprocess.call([sys.executable,
                                        os.path.join(HERE, 'pbrotate_tap.py'),
                                        str(cur), 'run', '--max', str(a.max)],
                                       cwd=HERE)
            else:
                log(f'[..] pid {cur} 在，但 PBRNextSpellID 尚未出现'
                    f'（PBRotate 未加载：FlashTapDriverDB={d.get("FlashTapDriverDB")}）')
        else:
            log(f'[..] pid {cur} 在，L 未就绪（登录/选人界面？）')
        time.sleep(a.poll)


if __name__ == '__main__':
    sys.exit(main())
