# -*- coding: utf-8 -*-
"""cd_watch.py — 动作条键位 CD 监控（只读，零按键，零写内存）。

══ 2026-12-04 增量100（键位定案）══
  用户口径：5=灭  6=瘟疫  7=拥抱  8=震爆  9=星辰碎片  0=鞭子（填充）
  （旧口径「5=痛」作废——动作条已改；痛不在这些键上，账 seg0 仅供参考）

══ 通道现状（诚实清单）══
  · 6 瘟疫 / 7 拥抱：**回执账即真值**（cd == 持续时间 24s/30s，剩余=CD）
  · 5 灭（本服 ID 1309595）：走 PixelBridge 新增的 `_G.PBSWDCD` 逐拍导出
    （GetSpellCooldown 五字段实测明文）——**需 /reload 生效**，未生效前
    如实标「通道未导出」
  · 9 星辰碎片：PBRotate/PixelBridge 都没记它 → **暂无通道**（要加需改
    Lua + /reload，立项另说）
  · 8 震爆 / 0 鞭子：本服无真 CD（震爆实测 cd=0；鞭子引导无 CD），
    只看 GCD；GCD 只在「战斗中+有目标」时从 nxt==0 推断（脱战的
    nxt=0 是「未决策」不是 GCD）
  · 痛：已按用户要求不监控不施放；账 seg0 仍存在仅供对照

══ 用法 ══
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

# 键位（2026-12-04 用户定案；bindings: 5..9,0 = MULTIACTIONBAR6BUTTON1..6）
# 灭本服 ID = 1309595（PixelBridge MUX_SWD_SPELL），CD 走 _G.PBSWDCD
# （需 /reload 后生效；未生效前读不到 → 如实标「通道未导出」）
# 星辰碎片：无任何通道（PBRotate/PixelBridge 都没记它）→ 如实标「暂无」
KEYS = {
    '灭':       {'key': '5', 'ids': [1309595], 'src': 'PBSWDCD'},
    '瘟疫':     {'key': '6', 'ids': [2944],    'src': '账 seg1'},
    '拥抱':     {'key': '7', 'ids': [15286],   'src': '账 seg2'},
    '震爆':     {'key': '8', 'ids': [8092],    'src': 'cd=0 只看GCD'},
    '星辰碎片':  {'key': '9', 'ids': [],       'src': '无通道'},
    '鞭子':     {'key': '0', 'ids': [15407],   'src': '无CD填充 只看GCD'},
}
SHOW_ORDER = ('灭', '瘟疫', '拥抱', '震爆', '星辰碎片', '鞭子')


def read_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def _swdcd(gr):
    """→ (状态, 秒数)。状态：'ok' / 'noapi' / 'unexported'..

    ★区分三种空：
      · 未导出（/reload 前）→ _G.PBSWDCD 不存在 → 'unexported'
      · 已导出但 API 缺失 → 值为 "--"（PixelBridge.lua:62 的约定）→ 'noapi'
      · 已导出但字段机密 → "999" → ('ok', 999)
    不区分就会让「API 缺失」永远提示用户反复 /reload。
    """
    if gr is None:
        return 'unexported', None
    try:
        v = gr.read_string('PBSWDCD')
    except Exception:
        return 'unexported', None
    if v is None or v == '':
        return 'unexported', None
    if v == '--':
        return 'noapi', None
    if v.isdigit() and len(v) == 3:
        return 'ok', int(v)
    return 'unexported', None


def snapshot(gr_box):
    """→ dict：键位状态 + 诊断字段。"""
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
        'mana': (st or {}).get('mana'),
        'skills': {},
    }

    # GCD：只在「战斗中+有目标」时 nxt==0 才是 GCD（脱战的 0=未决策）
    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    gcd_known = bool(out['combat']) and out['has_target'] \
        and nxt not in (None, '')
    gcd = gcd_known and nx in (None, 0)
    out['gcd'] = 'GCD 中' if gcd else (
        '可放' if gcd_known else 'GCD 未知（脱战/无目标）')

    # ── 5 灭：PBSWDCD（需 /reload；未导出/API缺失/机密 三种分开标）────
    st_sw, sw = _swdcd(gr_box[0])
    if st_sw == 'unexported':
        out['skills']['灭'] = {
            'key': '5', 'cd_left': None, 'ready': None,
            'src': 'PBSWDCD',
            'note': '⚠ 通道未导出——游戏内 /reload 一次即生效',
        }
    elif st_sw == 'noapi':
        out['skills']['灭'] = {
            'key': '5', 'cd_left': None, 'ready': None,
            'src': 'PBSWDCD',
            'note': '⚠ 通道已导出但 C_Spell.GetSpellCooldown 缺失（客户端不支持）',
        }
    elif sw == 999:
        # ★诚实标注：999=不可读（secret），不是「0 秒可放」
        out['skills']['灭'] = {
            'key': '5', 'cd_left': None, 'ready': None,
            'src': 'PBSWDCD',
            'note': '字段机密不可读（999）',
        }
    else:
        out['skills']['灭'] = {
            'key': '5', 'cd_left': sw, 'ready': sw == 0,
            'src': 'PBSWDCD（GetSpellCooldown 明文）',
            'note': f'剩 {sw}s' if sw > 0 else '可放',
        }

    # ── 6 瘟疫 / 7 拥抱：账即真值 ─────────────────────────────────
    if trio is None:
        for name in ('瘟疫', '拥抱'):
            out['skills'][name] = {
                'key': KEYS[name]['key'], 'cd_left': None, 'ready': None,
                'src': '账', 'note': '账编码异常',
            }
    else:
        plague, embrace = trio[1], trio[2]
        out['skills']['瘟疫'] = {
            'key': '6', 'cd_left': plague, 'ready': plague == 0,
            'src': '账（cd==持续24s，等价）',
            'note': f'剩 {plague}s' if plague > 0 else '可放',
        }
        out['skills']['拥抱'] = {
            'key': '7', 'cd_left': embrace, 'ready': embrace == 0,
            'src': '账（cd==持续30s，等价）',
            'note': f'剩 {embrace}s' if embrace > 0 else '可放',
        }

    # ── 8 震爆 / 0 鞭子：无真 CD，只看 GCD ────────────────────────
    for name in ('震爆', '鞭子'):
        out['skills'][name] = {
            'key': KEYS[name]['key'], 'cd_left': 0, 'ready': not gcd,
            'src': KEYS[name]['src'],
            'note': ('GCD 中' if gcd else
                     '可放' if gcd_known else '可放（GCD 未知：脱战/无目标）'),
        }

    # ── 9 星辰碎片：无通道 ────────────────────────────────────────
    out['skills']['星辰碎片'] = {
        'key': '9', 'cd_left': None, 'ready': None,
        'src': '无通道（插件未记此技能）',
        'note': '暂无法监控（需立项加导出 + /reload）',
    }
    return out


def show(s):
    """人看的一屏输出。"""
    if s.get('err'):
        print(f"[{s['wall']}] {s['err']}")
        return
    tgt = '有' if s['has_target'] else '无'
    comb = '战斗中' if s['combat'] else '脱战'
    print(f"[{s['wall']}] {comb} 目标={tgt} frd={s['frd']} "
          f"法力={s['mana']} 账={s['dotsecs']} GCD={s['gcd']}")
    for name in SHOW_ORDER:
        k = s['skills'][name]
        mark = '✓可放' if k['ready'] is True else (
            '✗' if k['ready'] is False else '？')
        print(f"  {k['key']}  {name:<5} {mark:<6} {k['note']}   «{k['src']}»")


def main():
    ap = argparse.ArgumentParser(description='键位 CD 监控（只读）')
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
