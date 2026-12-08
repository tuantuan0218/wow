# -*- coding: utf-8 -*-
"""latency_audit.py — 一键宏 CD 判断滞后量化（2026-12-09，用户报「明明已经冷却了还在按」）。

只读日志，不改任何行为。从 dot_autopress.log / latency_press.jsonl 量化滞后层：

  A. 盲按（对 CD 中/GCD 中技能的按压）：[PRESS] 后 2s 内出现同技能 CD 类 [拒]。
  B. 迟按下界：同一技能最后一次 CD 类被拒时刻 → 下一次 [OK] 回执时刻差值。
  C. 规则C门：星(9)/填(0) 按压行的「插件无技能可打 Ns」门值分布。
  D. 节拍层：latency_press.jsonl 相邻按压间隔分布（127ms 连击=GCD 内连按证据）。
  E. 盲按退避间隔轨迹。

用法: python tools/latency_audit.py [--tail 4000]
"""
import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'dot_autopress.log')
LAT = os.path.join(HERE, 'latency_press.jsonl')

RE_TS = re.compile(r'^(\d\d):(\d\d):(\d\d)\s')
RE_PRESS = re.compile(r'\[PRESS\] #(\d+) 按 (\S+)（(.+?)）')
RE_REJ = re.compile(r'\[拒\] (.+?) 按后 (\d+)ms 被拒（早退）：(.+)')
RE_OK = re.compile(r'\[OK\] (.+?)(?: 已上账| 回执| 账已建立)')
RE_GATE = re.compile(r'插件无技能可打 ([\d.]+)s')
RE_GATE_KEY = re.compile(r'→ 按 (\S+)')
RE_BLIND = re.compile(r'盲按间隔 (\d+)s')


def to_sec(line):
    m = RE_TS.match(line)
    if not m:
        return None
    h, mi, s = map(int, m.groups())
    return h * 3600 + mi * 60 + s


def fmt(sec):
    return f'{int(sec // 3600):02d}:{int(sec % 3600 // 60):02d}:{int(sec % 60):02d}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tail', type=int, default=4000)
    ap.add_argument('--log', default=LOG, help='覆盖日志路径（分段对比用）')
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    with open(a.log, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()[-a.tail:]

    presses = []          # (sec_int, key, name)
    rej_frac = []         # (sec_frac, name, ms, why)
    oks = []              # (sec_int, name)
    gates = []            # (key, gate_s)
    blind_waits = []      # (sec, wait)

    for ln in lines:
        sec = to_sec(ln)
        m = RE_PRESS.search(ln)
        if m:
            presses.append((sec, m.group(2), m.group(3)))
            continue
        m = RE_REJ.search(ln)
        if m:
            if sec is not None:
                rej_frac.append((sec + int(m.group(2)) / 1000.0,
                                 m.group(1), int(m.group(2)), m.group(3)))
            continue
        m = RE_OK.search(ln)
        if m:
            oks.append((sec, m.group(1)))
            continue
        m = RE_GATE.search(ln)
        if m:
            km = RE_GATE_KEY.search(ln)
            gates.append((km.group(1) if km else '?', float(m.group(1))))
            continue
        m = RE_BLIND.search(ln)
        if m and sec is not None:
            blind_waits.append((sec, int(m.group(1))))

    # ── A. 盲按 ──
    cd_rej = [(rf, name) for rf, name, _, why in rej_frac if '冷却未到' in why]
    blind_by_name = defaultdict(int)
    for psec, _key, pname in presses:
        for rf, rname in cd_rej:
            if rname == pname and 0.0 <= rf - psec <= 2.0:
                blind_by_name[pname] += 1
                break
    blind = sum(blind_by_name.values())
    total_p = len(presses)
    print('=== A. 盲按（按压→2s 内同技能 CD 类被拒）===')
    print(f'按压总数 {total_p}，盲按 {blind}（{100.0 * blind / max(total_p, 1):.1f}%）')
    for n, c in sorted(blind_by_name.items(), key=lambda x: -x[1]):
        ntot = sum(1 for p in presses if p[2] == n)
        print(f'  {n}: 盲按 {c}/{ntot}（{100.0 * c / max(ntot, 1):.0f}%）')

    # ── B. 迟按下界 ──
    print('\n=== B. 迟按下界（同技能最后 CD 拒 → [OK] 回执，>1s 才计）===')
    last_rej = {}
    for rf, name, _, _why in rej_frac:
        if '冷却未到' in _why:
            last_rej[name] = rf
    ok_seq = defaultdict(list)
    for sec, name in oks:
        if sec is not None:
            ok_seq[name].append(sec)
    b_meas = 0
    for name, rf in sorted(last_rej.items()):
        later = [s for s in ok_seq.get(name, []) if s >= rf - 0.5]
        if later:
            gap = min(later) - rf
            # >120s 视为跨战斗/跨场次 artifact（脱战后清账+重开），不计迟按
            if 1.0 < gap <= 120:
                b_meas += 1
                print(f'  {name}: 最后被拒 {fmt(rf)} → OK {fmt(min(later))} 差 {gap:.1f}s')
    if b_meas == 0:
        print('  （无 1-120s 的迟按样本）')

    # ── C. 规则C门值 ──
    print('\n=== C. 星(9)/填(0) 按压时「插件无技能可打 Ns」门值 ===')
    label = {'9': '星辰碎片', '0': '填充技', '[': '灭'}
    for k in ('9', '0', '['):
        vals = sorted(g for key, g in gates if key == k)
        if vals:
            print(f'  {label.get(k, k)}: n={len(vals)} min={vals[0]:.1f} '
                  f'中位={vals[len(vals) // 2]:.1f} max={vals[-1]:.1f} '
                  f'>2s 次数={sum(1 for v in vals if v > 2.0)}')

    # ── D. 按压节拍（只取本段窗口内，毫秒级）──
    try:
        # 段窗口：由日志首尾时间戳折成当日 epoch（本段内外数据不混）
        ts_lines = [to_sec(ln) for ln in lines if RE_TS.match(ln)]
        walls_all = []
        with open(LAT, encoding='utf-8') as f:
            for ln in f:
                try:
                    walls_all.append(json.loads(ln)['wall'])
                except Exception:
                    pass
        walls = walls_all
        if ts_lines:
            lt = time.localtime()
            day0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
            lo, hi = day0 + ts_lines[0], day0 + ts_lines[-1] + 1
            walls = sorted(w for w in walls_all if lo <= w <= hi)
            print(f'\n=== D. 相邻按压间隔（段窗口内 n={len(walls)}）===')
        else:
            print(f'\n=== D. 相邻按压间隔（全量 n={len(walls)}）===')
        gaps = sorted(b - a2 for a2, b in zip(walls, walls[1:]) if 0 < b - a2 < 30)
        if gaps:
            print(f'  中位={gaps[len(gaps) // 2] * 1000:.0f}ms  '
                  f'p90={gaps[int(len(gaps) * 0.9)] * 1000:.0f}ms  '
                  f'p99={gaps[int(len(gaps) * 0.99)] * 1000:.0f}ms')
            nspam = sum(1 for g in gaps if g < 0.8)
            print(f'  间隔<800ms 连击（同 GCD 内盲按连发）= {nspam}')
    except FileNotFoundError:
        print('\n=== D. latency_press.jsonl 不存在，跳过 ===')

    # ── E. 盲按退避轨迹 ──
    if blind_waits:
        print('\n=== E. 盲按退避间隔轨迹（最后 15 条）===')
        for sec, w in blind_waits[-15:]:
            print(f'  {fmt(sec)}  盲按间隔→{w}s')


if __name__ == '__main__':
    main()
