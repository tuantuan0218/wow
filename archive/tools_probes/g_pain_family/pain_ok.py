"""痛在不在 —— 带防抖的判定（修正单拍误报）。

问题（2026-12-01 实测）：
  PBRDotSecs 会在痛还有 20+ 秒时突然归零，然后 1-2 秒后又跳到 22-23s。
  8 次/150 秒的频率，蓝量充足（1694-2317/3433）→ 不是法力不足。
  单拍读「0」就报「不在」是错的。

判据（两层）：
  ① 本拍痛账 > 0        → 在身（直接采信）
  ② 本拍痛账 == 0       → 不立刻下结论，进入「待定」
      · 若 2 秒内又出现 >= 15s  → 判为「误清」（目标身上痛一直在）
      · 若 2 秒内仍是 0        → 判为「真掉」（目标身上确实没了）

用法：
    python tools/pain_ok.py          # 单次（含 2 秒观察窗）
    python tools/pain_ok.py -w 60    # 连续盯 60 秒
    python tools/pain_ok.py --fast   # 跳过观察窗（老行为，会误报）
"""
import argparse
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')

OBSERVE_S = 2.0        # 归零后的观察窗（秒）
REAPPEAR_MIN = 15      # 观察窗内重现 >= 此值 → 判误清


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


def parse(s):
    if not isinstance(s, str):
        return None
    p = s.split('|')
    if len(p) < 13 or p[0] not in ('v9', 'v10'):
        return None
    try:
        f = [float(x) for x in p[1:12]]
    except ValueError:
        return None
    ht = None
    if len(p) >= 16 and p[15] in ('0', '1'):
        ht = (p[15] == '1')
    return {'combat': bool(f[10]), 'dead': bool(f[9]), 'mana': f[5],
            'manamax': f[6], 'hp': f[7], 'has_target': ht}


def trio_of(s):
    if not isinstance(s, str) or len(s) != 6 or not s.isdigit():
        return None
    return int(s[0:2]), int(s[2:4]), int(s[4:6])


def read_once(gr):
    try:
        d = parse(gr.read_string('BPState'))
        t = trio_of(gr.read_string('PBRDotSecs'))
        return d, t
    except Exception:
        return None, None


def judge(gr, observe=True):
    """→ (结论, 痛秒数, 详情 dict)
    结论: 'in'(在身) / 'out'(不在) / 'blank'(误清后仍在) / 'unknown'(不可判)
    """
    d, t = read_once(gr)
    if not d or not t:
        return 'unknown', None, {'why': 'BPState/PBRDotSecs 读不到'}
    if d['dead']:
        return 'unknown', None, {'why': '角色已死亡', **d}
    if not d['combat']:
        return 'unknown', None, {'why': '脱战（账被 oocVerify 清/残留）', **d}
    if d['has_target'] is False:
        return 'unknown', None, {'why': '战斗中但无目标', **d}
    pain = t[0]
    if pain > 0:
        return 'in', pain, {'trio': t, **d}
    if not observe:
        return 'out', 0, {'trio': t, **d}
    # 归零 → 观察窗内是否重现
    t0 = time.time()
    peak = 0
    while time.time() - t0 < OBSERVE_S:
        time.sleep(0.3)
        _, t2 = read_once(gr)
        if t2 and t2[0] > peak:
            peak = t2[0]
        if peak >= REAPPEAR_MIN:
            return 'blank', peak, {'trio': t2, 'peak': peak, **d,
                                   'why': f'{OBSERVE_S:.0f}s 内重现 {peak}s '
                                          f'→ 账被误清，目标身上一直在'}
    if peak > 0:
        return 'blank', peak, {'trio': t2, 'peak': peak, **d,
                               'why': f'{OBSERVE_S:.0f}s 内重现 {peak}s（不足 '
                                      f'{REAPPEAR_MIN}s）→ 疑误清但证据弱'}
    return 'out', 0, {'trio': t, **d, 'why': '观察窗内未重现 → 确实不在'}


TAG = {'in': '在身', 'out': '不在', 'blank': '在身（账被误清）',
       'unknown': '?'}


def show(code, sec, info, quiet=False):
    ts = time.strftime('%H:%M:%S')
    line = f'[{ts}] 痛: {TAG[code]}'
    if sec:
        line += f'  ({sec}s)'
    if info.get('mana') is not None:
        line += f'  蓝={info["mana"]:.0f}/{info.get("manamax", 0):.0f}'
    if info.get('trio'):
        t = info['trio']
        line += f'  账: 痛{t[0]}s 瘟{t[1]}s 拥{t[2]}s'
    print(line)
    if info.get('why') and not quiet:
        print('        ' + info['why'])


def main():
    ap = argparse.ArgumentParser(description='痛在不在（带防抖）')
    ap.add_argument('-w', '--watch', type=float, default=0)
    ap.add_argument('-i', '--interval', type=float, default=1.5)
    ap.add_argument('--fast', action='store_true',
                    help='跳过观察窗（单拍，会误报）')
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 3
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    print(f'[INFO] Wow pid={pid}  防抖={not args.fast}'
          f'（归零后观察 {OBSERVE_S:.0f}s）')

    if args.watch <= 0:
        code, sec, info = judge(gr, observe=not args.fast)
        show(code, sec, info)
        return {'in': 0, 'blank': 0, 'out': 2}.get(code, 3)

    t0 = time.time()
    stats = {'in': 0, 'out': 0, 'blank': 0, 'unknown': 0}
    while time.time() - t0 < args.watch:
        code, sec, info = judge(gr, observe=not args.fast)
        stats[code] = stats.get(code, 0) + 1
        show(code, sec, info, quiet=(code == 'unknown'))
        time.sleep(args.interval)
    print(f'\n[汇总] 在身 {stats["in"]} / 误清 {stats["blank"]} / '
          f'不在 {stats["out"]} / 不可判 {stats["unknown"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
