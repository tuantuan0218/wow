# -*- coding: utf-8 -*-
"""cd_watch.py — 四技能 CD/状态监控（只读，零按键，零写内存）。

══ 2026-12-04 增量96 ══
用户需求：「痛还是监视光环，其他的都是有 CD 的技能」

══ 真值来源（三条通道，各有边界）══
  1. 瘟疫(2944) / 拥抱(15286) —— **PBRDotSecs 回执账 中两位/后两位**
     这两个技能 cd == 持续时间（24s / 30s），所以「账里还剩 N 秒」就是
     CD 还剩 N 秒，语义完全等价，不需要任何新通道。
  2. 心爆(8092) —— cd=0（实测回执间隔只有 GCD），**恒就绪**，只受 GCD 约束。
     GCD 从 PBRNextSpellID==0 推断（插件在 GCD 中会冻结导出 0）。
  3. 痛(589) —— cd=0，**不能用 CD 语义**。真值必须来自「目标身上在不在」。
     2026-12-04 实测结论（本脚本把这条写死成注释，防止未来再走弯路）：
       · 账：SUCCEEDED 才记账，痛被驱散/抵抗时账虚挂最长 24s
         （tape 实测账初值=24s；PBRotate dur=18 只是解析失败的回退基值，
         PAIN_WINDOW=16 是 v5 决策窗口，两者都不是虚挂上限）→ 不可信
       · 目标光环阶梯（BPState tseen/tgtdots）：战斗中全 ERR；
         脱战对野怪 target 也读不到；且 gt13315 有假阳性（把你收到的痛
         当成你的痛）
       · C_CooldownViewer（CDVProbe.CDVSTATE）：实测 hasAura 在**无目标**时
         仍返回 1，不反映目标状态，且 selfAura 恒 false → **不可用**
     所以痛只能标「账=疑似」（有账）；账空时是确定的「缺」，
     账有值时可能是「在」也可能是「被驱散但账还在」——诚实标注。

══ 显示 ══
  python -X utf8 tools/cd_watch.py           # 单拍快照
  python -X utf8 tools/cd_watch.py -w 30     # 连续 30 秒
  python -X utf8 tools/cd_watch.py --json    # 机器可读
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from bp_tape import read_ledger     # 账直读（pbread + 节点缓存）
from dot_check import parse_dotsecs

STATE = os.path.join(HERE, 'buffprobe_state.json')

GCD_MAX = 1.5          # GCD 上限（1.5s）；nxt==0 反推 GCD 时用

PAIN, PLAGUE, EMBRACE = 0, 1, 2


def read_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def snapshot(gr_box):
    """→ dict：四技能状态 + 诊断字段。"""
    st = read_state()
    dotsecs, nxt, harm = read_ledger(gr_box)
    trio = parse_dotsecs(dotsecs or '')
    now = time.time()
    age = (now - st['wall_ts']) if st and st.get('wall_ts') else 1e9

    out = {
        'wall': time.strftime('%H:%M:%S'),
        'age': round(age, 2),
        'combat': (st or {}).get('combat'),
        'has_target': (st or {}).get('has_target'),
        'frd': (st or {}).get('frd'),
        'dotsecs': dotsecs,
        'nxt': nxt,
        'harm': harm,
        'mana': (st or {}).get('mana'),
        'skills': {},
    }

    if trio is None:
        out['err'] = '账编码异常（PBRDotSecs 不可用）'
        return out

    pain, plague, embrace = trio

    # ── 瘟疫：cd == 持续时间，账即 CD 真值 ──────────────────────────
    out['skills']['瘟疫'] = {
        'id': 2944, 'key': '6',
        'cd_left': plague if plague > 0 else 0,
        'ready': plague == 0,
        'src': '账（cd==持续24s，等价）',
        'note': f'剩 {plague}s' if plague > 0 else '可放',
    }

    # ── 拥抱：同上 ────────────────────────────────────────────────
    out['skills']['拥抱'] = {
        'id': 15286, 'key': '7',
        'cd_left': embrace if embrace > 0 else 0,
        'ready': embrace == 0,
        'src': '账（cd==持续30s，等价）',
        'note': f'剩 {embrace}s' if embrace > 0 else '可放',
    }

    # ── 心爆：cd=0，只看 GCD ──────────────────────────────────────
    # ★GCD 只在战斗中才有意义（2026-12-04 修正）：脱战/无目标时 plugin
    # 导出 0 是「未决策」而不是「GCD 中」，拿它判 GCD 是假阳性
    # （首拍实测：脱战+无目标却显示「✗ GCD 中」）。
    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    gcd_known = bool(out['combat']) and out['has_target'] and nxt not in (None, '')
    gcd = gcd_known and nx in (None, 0)
    out['skills']['心爆'] = {
        'id': 8092, 'key': '8',
        'cd_left': 0,
        'ready': not gcd,
        'src': 'cd=0（无真 CD）',
        'note': ('GCD 中' if gcd else
                 '可放' if gcd_known else '可放（GCD 未知：脱战/无目标）'),
    }

    # ── 痛：无法用 CD 语义，诚实标注 ──────────────────────────────
    if pain > 0:
        out['skills']['痛'] = {
            'id': 589, 'key': '5',
            'cd_left': pain,
            'ready': False,
            'src': '回执账（疑似在身）',
            'note': f'账剩 {pain}s ⚠ 被驱散时账仍会虚挂（初值24s），无法确认',
            'verified': False,
        }
    else:
        out['skills']['痛'] = {
            'id': 589, 'key': '5',
            'cd_left': 0,
            'ready': True,
            'src': '回执账（确定缺）',
            'note': '账无痛 → 确定缺失',
            'verified': True,
        }
    return out


def show(s):
    """人看的一屏输出。"""
    if s.get('err'):
        print(f"[{s['wall']}] {s['err']}")
        return
    tgt = '有' if s['has_target'] else '无'
    comb = '战斗中' if s['combat'] else '脱战'
    line = (f"[{s['wall']}] {comb} 目标={tgt} frd={s['frd']} "
            f"法力={s['mana']} 账={s['dotsecs']} nxt={s['nxt']}")
    print(line)
    for name in ('痛', '瘟疫', '拥抱', '心爆'):
        k = s['skills'][name]
        mark = '✓可放' if k['ready'] else '✗'
        warn = '' if k.get('verified', True) else ' ⚠不可验'
        print(f"  {k['key']}  {name:<4} {mark:<6} {k['note']}{warn}   «{k['src']}»")


def main():
    ap = argparse.ArgumentParser(description='四技能 CD/状态监控（只读）')
    ap.add_argument('-w', '--watch', type=float, default=0, help='连续观察秒数，0=单拍')
    ap.add_argument('--poll', type=float, default=0.5, help='轮询间隔')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
    a = ap.parse_args()

    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    gr_box = [None, 0]
    t0 = time.time()
    last_key = None
    while True:
        s = snapshot(gr_box)
        if a.json:
            print(json.dumps(s, ensure_ascii=False))
        else:
            # 连续模式下只在状态变化时打印，避免刷屏
            if a.watch > 0:
                key = (s.get('dotsecs'), s.get('nxt'), s.get('has_target'),
                       s.get('combat'))
                if key != last_key:
                    show(s)
                    last_key = key
            else:
                show(s)
        if a.watch <= 0 or time.time() - t0 > a.watch:
            break
        time.sleep(a.poll)
    return 0


if __name__ == '__main__':
    sys.exit(main())
