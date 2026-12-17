# -*- coding: utf-8 -*-
"""cd_mem_analyze.py — 解析 cd_mem_watch.jsonl 的战斗窗口差分（冷却记录候选）。"""
import ctypes
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
J = os.path.join(HERE, 'cd_mem_watch.jsonl')

NAMES = {1309633: '灭', 10945: '震爆', 19303: '星辰', 17313: '鞭子',
         19278: '瘟疫', 15286: '拥抱', 589: '痛', 586: '渐隐', 869: '尖啸'}

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32


def tick_delta(v, now):
    d = (int(v) - int(now)) & 0xFFFFFFFF
    return d - 0x100000000 if d >= 0x80000000 else d


def main():
    with open(J, encoding='utf-8') as f:
        rows = [json.loads(l) for l in f if l.strip()]
    cb = [r for r in rows if r.get('combat')]
    print(f"总拍 {len(rows)}，战斗拍 {len(cb)}"
          + (f"，窗口 {cb[0]['wall']}~{cb[-1]['wall']}" if cb else "（无！）"))
    # ---- trk 字段级轨迹（v2/v3 自动跟踪的候选动态，冷却布局的主证据）----
    n_chg = 0
    for r in rows:
        for e in r.get('trk', []):
            if e.get('ev') == 'chg':
                n_chg += 1
                diffs = ', '.join(f"[{d['i']}]{d['old']}→{d['new']}"
                                  for d in e.get('diff', [])[:10])
                print(f"[{r['wall']}|c={r.get('combat')}] chg "
                      f"{NAMES.get(e['sid'], e['sid'])}@0x{e['addr']:X}  {diffs}")
            elif e.get('ev') == 'gone':
                print(f"[{r['wall']}] gone "
                      f"{NAMES.get(e['sid'], e['sid'])}@0x{e['addr']:X} "
                      f"（{e.get('first')}→{e.get('last')}）")
    print(f"---- trk 变化事件 {n_chg} 个 ----")
    if not cb:
        return 1
    now = k32.GetTickCount()
    seen_addr = {}
    for r in rows:
        if not r.get('combat'):
            continue
        for g in r.get('grep_new', []):
            sid = g['sid']
            if sid not in NAMES:
                continue
            ctx = g['ctx']
            ticks = [(j, round(tick_delta(v, now) / 1000, 1))
                     for j, v in enumerate(ctx)
                     if abs(tick_delta(v, now)) < 7200000]
            durs = [(j, v) for j, v in enumerate(ctx) if 1000 <= v <= 2400000]
            print(f"[{r['wall']}] +{NAMES[sid]}@0x{g['addr']:X} "
                  f"tick={ticks} dur={durs}")
            print(f"        ctx={['0x%X' % (v & 0xFFFFFFFF) for v in ctx]}")
            seen_addr[g['addr']] = (r['wall'], NAMES[sid])
        for p in r.get('pool_new', []):
            print(f"[{r['wall']}] +POOL caster={p['caster']}"
                  f"({NAMES.get(p['caster'], ar_name(p['caster']))})"
                  f"@0x{p['addr']:X} dur={p['dur_ms']} left={p['end_left_ms']}"
                  f" serial={p['serial']}")
    # 消失事件（grep_gone 只存 sid/addr）
    gone = {}
    for r in rows:
        for g in r.get('grep_gone', []):
            if g.get('sid') in NAMES and g['addr'] in seen_addr:
                gone.setdefault(g['addr'], r['wall'])
    if gone:
        print("---- 候选消失（出现→消失 ≈ 冷却窗口）----")
        for a, (tw, nm) in seen_addr.items():
            if a in gone:
                print(f"  {nm}@0x{a:X} 出现 {tw} → 消失 {gone[a]}")
    return 0


def ar_name(caster):
    try:
        import aura_reader_v12 as ar
        return ar.CASTER_NAME.get(caster, '?')
    except Exception:
        return '?'


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    sys.exit(main())
