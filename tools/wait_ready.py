# -*- coding: utf-8 -*-
# wait_ready.py — 等 PBRotate 决策源上线（/reload 后由外部调用）
#
# 判据（按序）：
#   1. 进程存活 + L 可定位（角色已进世界）
#   2. 全局 PBRNextSpellID 存在且 tt=number（PBRotate 已加载并跑过一拍）
#   3. CastSpellByID 靶过白名单预检（可施法）
#
# 用法:
#   python wait_ready.py <pid>              # 等就绪，最多 180s
#   python wait_ready.py <pid> --timeout 60
import argparse, sys, time, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pbread
import unlocker


def probe(pid):
    """→ (level, msg)；level 0=就绪 1=部分 2=未就绪"""
    try:
        gr = pbread.GlobalReader(pid, verbose=False)
    except AssertionError as e:
        return 2, f'进程/模块不可用: {e}'
    if not gr.alive():
        return 2, '进程已死'
    if not gr.L:
        return 2, 'L 未找到（未进世界 / 正在加载）'
    tt, _v = gr.read('PBRNextSpellID')
    if tt is None:
        return 1, f'L 就绪（L={gr.L:#x}）但 PBRNextSpellID 不存在 → PBRotate 未加载/未启用'
    if tt != 3:
        return 1, f'PBRNextSpellID 存在但 tt={tt} 非 number（异常）'
    val = gr.read_number('PBRNextSpellID')
    ds = gr.read_string('PBRDotSecs')
    # 全局名（诊断）
    names = ['PBRDotSecs', 'PB_SKILL_MAP', 'FlashTapDriverDB', 'PixelBridgeDB']
    extra = ', '.join(f'{n}={gr.read(n)[0]}' for n in names)
    return 0, (f'PBRNextSpellID={val!r}  PBRDotSecs={ds!r}  '
               f'（tt: {extra}）')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid', type=int)
    ap.add_argument('--timeout', type=float, default=180.0)
    ap.add_argument('--interval', type=float, default=2.0)
    ap.add_argument('--no-precheck', action='store_true',
                    help='跳过施法靶白名单预检（省 1 次 gt 走查）')
    a = ap.parse_args()

    t0 = time.time()
    last = None
    while time.time() - t0 < a.timeout:
        lvl, msg = probe(a.pid)
        if msg != last:
            print(f'[{time.time() - t0:5.1f}s] {"就绪" if lvl == 0 else "等待"}: {msg}',
                  flush=True)
            last = msg
        if lvl == 0:
            if a.no_precheck:
                print('=== 决策源就绪（跳过靶预检）===')
                return 0
            print('=== 决策源就绪，跑施法靶预检 ===')
            r = unlocker.py(unlocker.PRECHECK, str(a.pid), 'CastSpellByID',
                            quiet=False)
            if '→ OK' in (r.stdout or ''):
                print('=== ✅ 全链就绪：可跑 pbrotate_tap.py <pid> run ===')
                return 0
            print('=== ⚠ 决策源就绪但靶预检未过（见上）===')
            return 1
        time.sleep(a.interval)
    print(f'=== 超时 {a.timeout}s 未就绪 ===')
    return 2


if __name__ == '__main__':
    sys.exit(main())
