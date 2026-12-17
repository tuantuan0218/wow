# -*- coding: utf-8 -*-
"""cd_watch.py — 动作条键位 CD 监控（只读，零按键，零写内存）。

══ 2026-12-04 CD 判断问题定案（键位真相 + 三法术层通道）══
  键位真义（SLOTDUMP 全 192 槽 + SLOTBARS frame 探针 + 宏缓存实锤）：
    键 5-0 是**翻页宏**（/changeactionbar N，槽 157-162），翻页后按 **R**
    （bind R = ACTIONBUTTON7）施放该页 pos7 的旋转技能：
      5→页1 → R=灭(1309633)      6→页2 → R=瘟疫(19278)
      7→页3 → R=拥抱(15286)      8→页4 → R=震爆(10945)
      9→页5 → R=星辰碎片(19303)  0→页6 → R=鞭子宏(引导)
    键 3/4 = 痛/盾宏（各页同位）。键位真相每 1s 见 _G.SLOTDUMP。
  法术 ID 以 SLOTDUMP 实证为准（服务端换过 ID：灭 1309595→1309633）。

══ 通道清单 ══
  · 5 灭（1309633）：_G.PBSWDCD（PixelBridge 法术层 GetSpellCooldown）
  · 6 瘟疫（19278）/ 7 拥抱（15286）：**回执账即真值**（cd==持续 24s/30s）
  · 8 震爆（10945）：_G.PBMBCD（法术层活通道；无 CD 恒 000，有 CD 如实递减）
    + GCD 门：GCD 只在「战斗中+有目标」时从 nxt==0 推断（脱战 nxt=0=未决策）
  · 9 星辰碎片（19303）：_G.PBSTARCD + _G.PBSTARID（名字/动作条运行期解析，
    四态分开：未导出 / "--"=API缺失 / "-"=未解析到 / "999"=机密 / NNN=秒）
  · 0 鞭子（17313）：引导无 CD，只看 GCD
  · 痛：不监控不施放（用户定案）；账 seg0 仅供参考
  ★999 语义：法术层在战斗中机密（PBCD_FINDINGS #17）→ ready=None 不谎报可放。
  ★未导出（/reload 前）与 API 缺失（"--"）必须分开——混了会反复误导 /reload。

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

# 键位（2026-12-04 翻页方案实锤：5..9,0 = MULTIACTIONBAR6BUTTON1..6 = 翻页宏；
# 翻页后 R=ACTIONBUTTON7 施放。ids = SLOTDUMP 实证的服务端真 ID）
KEYS = {
    '灭':       {'key': '5', 'ids': [1309633], 'src': 'PBSWDCD'},
    '瘟疫':     {'key': '6', 'ids': [19278],   'src': '账 seg1'},
    '拥抱':     {'key': '7', 'ids': [15286],   'src': '账 seg2'},
    '震爆':     {'key': '8', 'ids': [10945],   'src': 'PBMBCD'},
    '星辰碎片':  {'key': '9', 'ids': [19303],  'src': 'PBSTARCD'},
    '鞭子':     {'key': '0', 'ids': [17313],   'src': '无CD引导 只看GCD'},
}
SHOW_ORDER = ('灭', '瘟疫', '拥抱', '震爆', '星辰碎片', '鞭子')


def read_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


CD_MEM = os.path.join(HERE, 'cd_mem.json')


def read_cd_mem(max_age=30.0):
    """内存冷却帧产线（cd_mem_dbl watch 写入）——战斗中真值来源。

    fresh 判定：文件 ts 距今 ≤ max_age（产线拍间隔 ~13s，战斗中 1s）。
    watcher 未跑/已死 → None → 全部回退旧通道（脱战 Lua 层照常，战斗中回
    999 诚实降级）。
    """
    try:
        with open(CD_MEM, encoding='utf-8') as f:
            st = json.load(f)
        if time.time() - st.get('ts', 0) > max_age:
            return None
        return st
    except Exception:
        return None


def _spell_cd(gr, gname):
    """读 _G.<gname> 法术层 CD 串 → (状态, 秒数)。

    ★四种空分开（PBSWDCD/PBSTARCD/PBMBCD 共用）：
      · 未导出（/reload 前/全局不存在）→ 'unexported'
      · 已导出但 API 缺失 → "--" → 'noapi'
      · 星辰碎片未解析到技能（名字+动作条都找不到）→ "-" → 'unresolved'
      · 已导出但字段机密 → "999" → ('ok', 999)（消费端必须当不可判）
      · 正常 → "NNN" → ('ok', N)
    不区分就会让「API 缺失」永远提示用户反复 /reload。
    """
    if gr is None:
        return 'unexported', None
    try:
        v = gr.read_string(gname)
    except Exception:
        return 'unexported', None
    if v is None or v == '':
        return 'unexported', None
    if v == '--':
        return 'noapi', None
    if v == '-':
        return 'unresolved', None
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
    st_sw, sw = _spell_cd(gr_box[0], 'PBSWDCD')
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
            'src': 'PBSWDCD（1309633 法术层）',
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

    # ── 8 震爆：PBMBCD 法术层活通道 + GCD 门；未导出回退纯 GCD ──────
    st_mb, mb = _spell_cd(gr_box[0], 'PBMBCD')
    gcd_note = ('GCD 中' if gcd else
                '可放' if gcd_known else '可放（GCD 未知：脱战/无目标）')
    if st_mb == 'ok' and mb != 999:
        out['skills']['震爆'] = {
            'key': '8', 'cd_left': mb, 'ready': (mb == 0) and not gcd,
            'src': 'PBMBCD（10945 法术层）',
            'note': f'剩 {mb}s' if mb > 0 else gcd_note,
        }
    elif st_mb == 'ok':                       # 999 = 机密，不谎报可放
        out['skills']['震爆'] = {
            'key': '8', 'cd_left': None, 'ready': None,
            'src': 'PBMBCD（法术层）', 'note': '字段机密不可读（999）',
        }
    elif st_mb == 'noapi':
        out['skills']['震爆'] = {
            'key': '8', 'cd_left': None, 'ready': None,
            'src': 'PBMBCD', 'note': '⚠ C_Spell.GetSpellCooldown 缺失（API 缺失）',
        }
    else:                                     # unexported：回退旧 GCD 语义
        out['skills']['震爆'] = {
            'key': '8', 'cd_left': 0, 'ready': not gcd,
            'src': 'PBMBCD 未导出→GCD',
            'note': '⚠ 通道未导出（/reload 生效）·' + gcd_note,
        }

    # ── 0 鞭子：引导无 CD，只看 GCD ─────────────────────────────────
    out['skills']['鞭子'] = {
        'key': '0', 'cd_left': 0, 'ready': not gcd,
        'src': KEYS['鞭子']['src'],
        'note': gcd_note,
    }

    # ── 9 星辰碎片：PBSTARCD + PBSTARID（四态分开）───────────────────
    st_star, star = _spell_cd(gr_box[0], 'PBSTARCD')
    star_sid = None
    if gr_box[0] is not None:
        try:
            star_sid = gr_box[0].read_number('PBSTARID')
        except Exception:
            star_sid = None
    star_src = f'PBSTARCD（{int(star_sid)} 法术层）' if star_sid else 'PBSTARCD（法术层）'
    if st_star == 'unexported':
        out['skills']['星辰碎片'] = {
            'key': '9', 'cd_left': None, 'ready': None, 'src': star_src,
            'note': '⚠ 通道未导出——游戏内 /reload 一次即生效',
        }
    elif st_star == 'noapi':
        out['skills']['星辰碎片'] = {
            'key': '9', 'cd_left': None, 'ready': None, 'src': star_src,
            'note': '⚠ 通道已导出但 C_Spell.GetSpellCooldown 缺失（API 缺失）',
        }
    elif st_star == 'unresolved':
        out['skills']['星辰碎片'] = {
            'key': '9', 'cd_left': None, 'ready': None, 'src': star_src,
            'note': '未解析到技能（名字+动作条都找不到星辰碎片）',
        }
    elif star == 999:
        out['skills']['星辰碎片'] = {
            'key': '9', 'cd_left': None, 'ready': None, 'src': star_src,
            'note': '字段机密不可读（999）',
        }
    else:
        out['skills']['星辰碎片'] = {
            'key': '9', 'cd_left': star, 'ready': star == 0, 'src': star_src,
            'note': f'剩 {star}s' if star > 0 else '可放',
        }
    # ── 内存冷却帧覆盖（2026-12-05 定案：Cooldown 帧 f64 对=战斗中真值）──
    # Secret 只封 Lua API 读不封 UI 存储；cd_mem_dbl watch 直读内存。
    # 只覆盖法术层三键（灭/震爆/星辰）；瘟疫/拥抱的账通道已等价真值。
    cm = read_cd_mem()
    if cm:
        for name in ('灭', '震爆', '星辰碎片'):
            ent = (cm.get('spells') or {}).get(name)
            if not ent or ent.get('left') is None:
                continue
            left = ent['left']
            out['skills'][name] = {
                'key': KEYS[name]['key'], 'cd_left': round(left, 1),
                'ready': left <= 0,
                'src': f'内存冷却帧（dur={ent["dur"]}s）',
                'note': f'剩 {round(left)}s' if left > 0 else '可放',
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
