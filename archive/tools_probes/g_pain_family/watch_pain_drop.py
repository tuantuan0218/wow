"""盯「痛账异常归零」事件 —— 抓法力不足误清账的实证。

背景（2026-12-01 实测发现）：
  战斗中痛账会在还有 20+ 秒时突然归零，同期 mana 极低：
    01:48:53  痛账21s → 0   mana=15
    01:49:13  痛账20s → 0   mana=67
    01:49:23  痛账23s → 0   mana=59
  疑因：法力不足 → UNIT_SPELLCAST_FAILED → PBRotate 无条件清痛账（:133）。

本脚本抓的就是这个组合：
  上一拍 痛账 >= 8s  且  本拍 痛账 == 0  且  combat==1
  → 记录当时的 mana 值 + 时间戳

用法：
    python tools/watch_pain_drop.py            # 盯到事件为止
    python tools/watch_pain_drop.py -t 300     # 最多 5 分钟
    python tools/watch_pain_drop.py -t 300 --min-mana 500   # 只在低蓝时抓

产出：每条事件一行，末尾汇总 mana 分布，用于确认「法力不足」假设。
"""
import argparse
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')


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
    """→ (combat, dead, mana, has_target, pain_sec, trio) 或 None"""
    if not isinstance(s, str):
        return None
    p = s.split('|')
    if len(p) < 13 or p[0] not in ('v9', 'v10'):
        return None
    try:
        f = [float(x) for x in p[1:12]]
    except ValueError:
        return None
    return {'combat': bool(f[10]), 'dead': bool(f[9]),
            'mana': f[5], 'manamax': f[6], 'hp': f[7],
            'has_target': (p[15] == '1') if len(p) >= 16 else None,
            'ver': 9 if p[0] == 'v9' else 10}


def trio_of(s):
    if not isinstance(s, str) or len(s) != 6 or not s.isdigit():
        return None
    return int(s[0:2]), int(s[2:4]), int(s[4:6])


def main():
    ap = argparse.ArgumentParser(description='抓痛账异常归零（法力不足假设验证）')
    ap.add_argument('-t', '--timeout', type=float, default=0)
    ap.add_argument('--min-mana', type=float, default=0,
                    help='只在 mana 低于此值时才抓（默认 0=都抓）')
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    print(f'[INFO] Wow pid={pid}  盯「痛账高→突归零」事件')
    if args.min_mana > 0:
        print(f'[过滤] 只记录 mana < {args.min_mana:.0f} 的事件')
    print('[提示] 进战斗打怪即可；蓝不足时更容易复现\n')

    t0 = time.time()
    prev_pain = None
    prev_mana = None
    events = []
    ticks = 0

    while True:
        if args.timeout > 0 and time.time() - t0 > args.timeout:
            print(f'\n[INFO] 到达 {args.timeout:.0f}s 上限')
            break
        try:
            d = parse(gr.read_string('BPState'))
            trio = trio_of(gr.read_string('PBRDotSecs'))
        except Exception as e:
            print(f'[..] 读取异常 {e}')
            time.sleep(1)
            continue
        if not d or not trio:
            time.sleep(1)
            continue

        pain = trio[0]
        mana = d['mana']
        ticks += 1

        # 事件：上一拍痛 >= 8s，本拍归零，且战斗中
        if (prev_pain is not None and prev_pain >= 8
                and pain == 0 and d['combat'] and prev_pain == prev_pain):
            ev = {'ts': time.time(), 'prev_pain': prev_pain,
                  'prev_mana': prev_mana, 'mana': mana,
                  'hp': d['hp'], 'tri': trio}
            if args.min_mana <= 0 or mana <= args.min_mana:
                events.append(ev)
                print(f'  ★痛账异常归零  {time.strftime("%H:%M:%S", time.localtime(ev["ts"]))}')
                print(f'      前一拍: 痛={prev_pain}s  蓝={prev_mana:.0f}')
                print(f'      本  拍: 痛=0s       蓝={mana:.0f}  '
                      f'血={d["hp"]:.0f}  瘟疫={trio[1]}s 拥抱={trio[2]}s')
                if mana < 100:
                    print(f'      → 蓝量极低，高度符合「法力不足误清账」假设')
            else:
                print(f'  (跳过: mana={mana:.0f} > 阈值 {args.min_mana:.0f})')

        # 每隔 10 秒打一行心跳
        if ticks % 10 == 0:
            print(f'[{time.strftime("%H:%M:%S")}] '
                  f'comba={int(d["combat"])} 蓝={mana:.0f}/{d["manamax"]:.0f} '
                  f'痛={pain}s 瘟={trio[1]}s 拥={trio[2]}s')

        prev_pain = pain
        prev_mana = mana
        time.sleep(1)

    print(f'\n[汇总] 抓 {ticks} 拍，命中 {len(events)} 次异常归零')
    if events:
        manas = [e['mana'] for e in events]
        print(f'  归零时 mana 值: '
              f'{[f"{m:.0f}" for m in manas]}')
        print(f'  最小 {min(manas):.0f} / 最大 {max(manas):.0f} / '
              f'均值 {sum(manas)/len(manas):.0f}')
        if max(manas) < 200:
            print('\n  ✅ 强证据：所有归零都发生在低蓝区间 → '
                  '确认「法力不足 → 施法失败 → 误清账」')
            print('  → 修法：FAILED 时若 failedType 是法力不足则不清痛账')
        else:
            print('\n  ⚠ 部分归零发生在高蓝区间 → 原因不止法力不足，'
                  '需看 FAILED 的 c 参数（failedType）')
    else:
        print('  未命中——可能需要更长采样，或痛没被重复施放')
    return 0


if __name__ == '__main__':
    sys.exit(main())
