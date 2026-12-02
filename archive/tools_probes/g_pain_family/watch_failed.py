"""盯 PBRotate 的 FAILED 诊断（等痛连发死循环复现）。

用法：
    python tools/watch_failed.py            # 盯到出现 FAILED 记录为止
    python tools/watch_failed.py -t 300     # 最多盯 300 秒

做三件事：
  1. 轮询 pbread 读 PBRNextSpellID / PBRDotSecs，实时显示战斗态与痛的账
  2. 检测「痛连续重按」模式（next=589 连续出现 ≥3 次，间隔≈GCD）
  3. 一旦 SavedVariables 落盘且含 FAILED 记录，打印四参原文（这是修法的判据）

为什么要等 SV 落盘：hist 只在 /reload 或退出游戏时写 SavedVariables，
游戏运行中 hist 在 Lua 内存里（pbread 读不到局部变量 hist，它没有 _G 导出）。
所以运行中靠 #1/#2 观察行为，结束时靠 #3 拿参数。
"""
import argparse
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SV = (r'D:\World of Warcraft\_forever_\WTF\Account'
      r'\155878451#2\SavedVariables\PBRotate.lua')


def wow_pid():
    try:
        import psutil
    except ImportError:
        return 0
    for p in psutil.process_iter(['name']):
        try:
            if (p.info['name'] or '').lower() == 'wow.exe':
                return p.pid
        except Exception:
            continue
    return 0


def parse_bp(s):
    if not isinstance(s, str) or not s.startswith('v9|'):
        return None
    p = s.split('|')
    if len(p) < 13:
        return None
    try:
        f = [float(x) for x in p[1:12]]
    except ValueError:
        return None
    return {'combat': bool(f[10]), 'dead': bool(f[9]),
            'hp': f[7], 'hpmax': f[8]}


def trio_of(s):
    if not isinstance(s, str) or len(s) != 6 or not s.isdigit():
        return None
    return int(s[0:2]), int(s[2:4]), int(s[4:6])


def sv_mtime():
    try:
        return os.path.getmtime(SV)
    except OSError:
        return 0


def grab_failed():
    """从 SavedVariables 抓 FAILED 诊断行（四参原文）。"""
    try:
        with open(SV, encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
    except OSError as e:
        return [], f'SV 读取失败: {e}'
    out = []
    for ln in lines:
        if 'FAILED' in ln:
            out.append(ln.strip().rstrip(',').strip('"'))
    return out, ''


def main():
    ap = argparse.ArgumentParser(description='盯 PBRotate FAILED 诊断')
    ap.add_argument('-t', '--timeout', type=float, default=0,
                    help='最长盯多少秒（0=一直盯）')
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    print(f'[INFO] Wow pid={pid}  盯 PBRotate FAILED 诊断')
    print('[提示] 请进战斗打怪，让痛反复触发（这才会产生 FAILED 记录）\n')

    t0 = time.time()
    pain_run = 0          # 连续 next=589 的拍数
    max_run = 0
    run_stamps = []
    last_sv = sv_mtime()
    combat_seen = False

    try:
        while True:
            if args.timeout > 0 and time.time() - t0 > args.timeout:
                print(f'\n[INFO] 到达 {args.timeout}s 上限')
                break
            try:
                bp = parse_bp(gr.read_string('BPState'))
                nxt = gr.read_number('PBRNextSpellID')
                trio = trio_of(gr.read_string('PBRDotSecs'))
            except Exception as e:
                print(f'[..] 读取异常 {e}')
                time.sleep(1)
                continue

            if bp and bp['combat']:
                combat_seen = True
            if nxt == 589:
                pain_run += 1
                run_stamps.append(time.time())
                if pain_run > max_run:
                    max_run = pain_run
            else:
                if pain_run >= 3:
                    gap = (run_stamps[-1] - run_stamps[0]) / max(pain_run - 1, 1)
                    print(f'  ⚠ 痛连按 {pain_run} 次，平均间隔 {gap:.2f}s '
                          f'({"← GCD量级，死循环特征" if 3.5 <= gap <= 4.5 else ""})')
                pain_run = 0
                run_stamps = []

            flag = ''
            if bp:
                if bp['dead']:
                    flag = ' DEAD'
                elif not bp['combat']:
                    flag = ' OOC'
                else:
                    flag = ' COMBAT'
            t = trio if trio else (0, 0, 0)
            print(f'[{time.strftime("%H:%M:%S")}]{flag:<7} next={nxt!s:<6} '
                  f'痛={t[0]:2d} 瘟={t[1]:2d} 拥={t[2]:2d}')

            # SV 落盘检测（退出/reload 才会写）
            m = sv_mtime()
            if m != last_sv:
                last_sv = m
                rows, err = grab_failed()
                if err:
                    print(f'  {err}')
                elif rows:
                    print(f'\n{"="*60}')
                    print(f'★★ 抓到 FAILED 诊断 {len(rows)} 条（四参原文）★')
                    for r in rows[-20:]:
                        print(f'  {r}')
                    print(f'{"="*60}\n')
                    print('[下一步] 把上面 b= 的值告诉我：若 b 是 589/594/970/992 等'
                          '痛的 rank id → 可按 spellID 清账；若是小整数(failedType)'
                          ' → 需换参数位。')
                    return 0
                else:
                    print('  [SV 已更新但无 FAILED 记录——这轮没触发痛失败]')

            time.sleep(1)
    except KeyboardInterrupt:
        print('\n[中断]')

    print(f'\n[汇总] 最长痛连按 {max_run} 次'
          f'{"（≥3 次且间隔≈4s = 死循环证据）" if max_run >= 3 else ""}')
    if not combat_seen:
        print('[WARN] 全程未进战斗——需要打怪才能复现')
    rows, _ = grab_failed()
    if rows:
        print(f'\n[FAILED 记录] {len(rows)} 条:')
        for r in rows[-20:]:
            print(f'  {r}')
    else:
        print('[INFO] SV 里仍无 FAILED 记录——请在游戏内 /reload 或退出后再跑本脚本')
    return 0


if __name__ == '__main__':
    sys.exit(main())
