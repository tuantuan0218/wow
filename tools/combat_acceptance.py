# -*- coding: utf-8 -*-
"""combat_acceptance.py — 战斗验收只读审计（2026-12-13）。
给用户打完一场后一键出三判据结论（current.md 阻塞点0）：
  C1 插队：同段内决策行 `→ 按 8` 后 3s 且行距 ≤40 内却按了星(9)/填(0)/灭([) → FAIL
  C2 [不切] 持续：同段内聚簇后最长簇跨度>60s 或单簇≥5 条 → FAIL
  C3 <800ms 连击：段窗口内 latency_press.jsonl 相邻 gap∈(0,0.8)s 计数≠0 → FAIL
  C4 纯报告：按压/回执/拒绝/原因分类计数（不影响退出码）

日志是多天追加的：时间戳回退（HH:MM:SS 变小）即开新段。C1/C2/C3 一律段内
进行，跨段决策不得匹配按压（历史教训：log:4175 与 log:59615 跨 5.5 万行
被误配成插队）。默认只对末段出判据（验收口径）；--all-segments 离线分析。

只读，不改任何行为、不写日志。正则口径抄自 tools/latency_audit.py。

用法: python -X utf8 tools/combat_acceptance.py [--log PATH] [--lat PATH]
              [--since HH:MM[:SS]] [--tail N] [--all-segments]
退出码: 0=全 PASS；1=任一 FAIL；2=数据不足（末段无按压 / C3 无同代墙钟）
"""
import argparse
import json
import os
import re
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'dot_autopress.log')
LAT = os.path.join(HERE, 'latency_press.jsonl')

RE_TS = re.compile(r'^(\d\d):(\d\d):(\d\d)\s')
RE_PRESS = re.compile(r'\[PRESS\] #(\d+) 按 (\S+)（(.+?)）')
RE_REJ = re.compile(r'\[拒\] (.+?) 按后 (\d+)ms 被拒（早退）：(.+)')
RE_OK = re.compile(r'\[OK\] (.+?)(?: 已上账| 回执| 账已建立)')
RE_PRE = re.compile(r'\[PRE\]')
RE_BUQIE = re.compile(
    r'\[不切\] 本地 ready=(\S+) 但插件点名 (\S+)\((\d+)\)（观察）')
RE_DECIDE = re.compile(r'→ 按 (\S)')  # 决策目标键（单字符，剥「（优先于…）」尾注）


def to_sec(line):
    m = RE_TS.match(line)
    if not m:
        return None
    h, mi, s = map(int, m.groups())
    return h * 3600 + mi * 60 + s


def fmt(sec):
    return f'{int(sec // 3600):02d}:{int(sec % 3600 // 60):02d}:{int(sec % 60):02d}'


def parse_hhmm(s):
    parts = s.split(':')
    if len(parts) == 2:
        parts.append('0')
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(f'--since 需要 HH:MM[:SS]，得到 {s!r}')
    h, mi, se = (int(p) for p in parts)
    return h * 3600 + mi * 60 + se


def read_window_lines(path, since=None, tail=4000):
    """读日志窗口：--since 只取该时刻之后的行；否则取尾 tail 行。"""
    with open(path, encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    if since is not None:
        return [ln for ln in lines
                if (to_sec(ln) or -1) >= since]
    return lines[-tail:] if tail else lines


def split_segments(lines):
    """按时间戳回退切段：当前行 HH:MM:SS < 前一行 → 开新段（多天追加日志）。"""
    segments = []
    cur, prev = [], None
    for ln in lines:
        sec = to_sec(ln)
        if sec is not None and prev is not None and sec < prev:
            segments.append(cur)
            cur = []
        cur.append(ln)
        if sec is not None:
            prev = sec
    if cur:
        segments.append(cur)
    return segments


def parse_lines(lines):
    """扫一段日志行，产出结构化事件（口径与 latency_audit 一致）。"""
    ev = {
        'presses': [],      # (sec, key, name, pos)
        'rejs': [],         # (sec_frac, name, why)
        'oks': [],          # (sec, name)
        'qs': [], 'pres': [],
        'buqie': [],        # (sec, ready_str, named_id)
        'buqie_self': 0,    # 自匹配（DoT 缺失+点名补挂，正常）计数
        'decisions': [],    # 决策行 (sec, key, pos)
        'ts': [],           # 全部带时间戳行（求段窗口）
    }
    for pos, ln in enumerate(lines):
        sec = to_sec(ln)
        if sec is not None:
            ev['ts'].append(sec)
        m = RE_PRESS.search(ln)
        if m:
            ev['presses'].append((sec, m.group(2), m.group(3), pos))
            continue
        m = RE_REJ.search(ln)
        if m:
            if sec is not None:
                ev['rejs'].append((sec + int(m.group(2)) / 1000.0,
                                   m.group(1), m.group(3)))
            continue
        m = RE_OK.search(ln)
        if m:
            ev['oks'].append((sec, m.group(1)))
            continue
        bm = RE_BUQIE.search(ln)
        if bm:
            ev['buqie'].append((sec, bm.group(1), int(bm.group(3))))
            continue
        # 决策行：不变量=决策目标与实际按键不一致；形如「… → 按 8」（震爆成品
        # CD=0 … → 按 8（优先于星辰/鞭子）、「插件点名 心灵震爆(8092) → 按 8」等）。
        # 注意：心爆{:.0f}s 是四舍五入显示（0.4s 也打 0s），不可做判据锚。
        kmd = RE_DECIDE.search(ln)
        if kmd and sec is not None:
            ev['decisions'].append((sec, kmd.group(1), pos))
            continue
        if re.search(r'\[\?\] ', ln):
            ev['qs'].append(sec)
            continue
        if RE_PRE.search(ln):
            ev['pres'].append(sec)
            continue
    return ev


# ── C1 插队（段内） ──
def check_c1(ev, max_dt=3.0, max_lines=40):
    """同段内决策 → 按 8 后 3s 且行距 ≤max_lines 内按了 9/0/[ → 命中清单。"""
    hits = []
    for psec, key, name, ppos in ev['presses']:
        if key not in ('9', '0', '['):
            continue
        cands = [d for d in ev['decisions']
                 if d[0] is not None and d[2] < ppos
                 and 0 <= psec - d[0] <= max_dt
                 and ppos - d[2] <= max_lines]
        if cands and cands[-1][1] == '8':
            hits.append((psec, key, name, cands[-1][0]))
    return hits


# ── C2 [不切] 聚簇（段内） ──
def check_c2(buqie_secs, max_gap=30.0, min_span=60.0, min_count=5):
    """相邻间隔 ≤max_gap 归同簇；返回 (最长簇(条数,跨度,首,尾), 是否 FAIL)。"""
    if not buqie_secs:
        return None, False
    secs = sorted(buqie_secs)
    clusters = [[secs[0]]]
    for s in secs[1:]:
        if s - clusters[-1][-1] <= max_gap:
            clusters[-1].append(s)
        else:
            clusters.append([s])
    best = max(clusters, key=lambda c: (len(c), c[-1] - c[0]))
    span = best[-1] - best[0]
    fail = span > min_span or len(best) >= min_count
    return (len(best), span, best[0], best[-1]), fail


# ── C3 <800ms 连击（段内墙钟窗口） ──
def load_walls(path):
    walls = []
    try:
        with open(path, encoding='utf-8') as f:
            for ln in f:
                try:
                    walls.append(json.loads(ln)['wall'])
                except Exception:
                    pass
    except FileNotFoundError:
        pass
    return sorted(walls)


def check_c3(walls_all, ts_lines, day0, lo_bound=0.8):
    """段窗口（段首尾时间戳折当日 epoch）内相邻 gap∈(0,0.8)s 计数。"""
    walls = walls_all
    if ts_lines:
        lo = day0 + ts_lines[0]
        hi = day0 + ts_lines[-1] + 1
        walls = [w for w in walls_all if lo <= w <= hi]
    spam = [b - a for a, b in zip(walls, walls[1:]) if 0 < b - a < lo_bound]
    return len(walls), spam


def classify_rej(why):
    if '冷却未到' in why:
        return '冷却未到'
    if '瞬态' in why:
        return '瞬态'
    if '环境' in why:
        return '环境'
    return '其他'


def audit_segment(ev, walls_all, day0):
    """对单个段出判据结果。"""
    n_press = len(ev['presses'])
    c1_hits = check_c1(ev)
    # ★2026-12-13 第四刀：[不切] 自匹配过滤（与生产端 no_switch_hint 豁免同规则）
    #   点名 15286 且 ready 含 拥缺 / 点名 2944 且 ready 含 瘟缺 → DoT 缺失+
    #   插件点名补挂的正常行为，单独计数，不进 C2 聚簇；剩余才是真「不切」。
    true_secs, self_cnt = [], 0
    for bsec, ready, nid in ev['buqie']:
        if (nid == 15286 and '拥缺' in ready) or \
                (nid == 2944 and '瘟缺' in ready):
            self_cnt += 1
        else:
            true_secs.append(bsec)
    c2_info, c2_fail = check_c2(true_secs)
    n_walls, spam_gaps = check_c3(walls_all, ev['ts'], day0)
    rej_cls = Counter(classify_rej(why) for _, _, why in ev['rejs'])
    return {
        'n_press': n_press, 'ev': ev,
        'c1_hits': c1_hits, 'c1_fail': bool(c1_hits),
        'c2_info': c2_info, 'c2_fail': c2_fail,
        'n_walls': n_walls, 'spam_gaps': spam_gaps,
        'c3_fail': bool(spam_gaps),
        # log 段有按压但 jsonl 压墙钟记录 0 → C3 数据不足（不同代），不 PASS
        'c3_insufficient': (n_press > 0 and n_walls == 0),
        'buqie_self': self_cnt, 'buqie_true': len(true_secs),
        'rej_cls': rej_cls,
    }


def run(lines, walls_all, day0=None, all_segments=False):
    """核心审计：默认只对末段出判据；--all-segments 逐段分析。"""
    if day0 is None:
        lt = time.localtime()
        day0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))

    segments = split_segments(lines)
    if not segments:
        return 2, {'mode': 'last', 'no_data': True, 'segs': []}
    chosen = segments if all_segments else segments[-1:]
    segs = [audit_segment(parse_lines(seg), walls_all, day0)
            for seg in chosen]

    if not all_segments:
        # 默认验收口径：末段。末段无按压 → 数据不足。
        last = segs[-1]
        if last['n_press'] == 0:
            return 2, {'mode': 'last', 'no_press': True, 'segs': segs}
        any_fail = last['c1_fail'] or last['c2_fail'] or last['c3_fail']
        code = 1 if any_fail else (2 if last['c3_insufficient'] else 0)
        return code, {'mode': 'last', 'no_press': False, 'segs': segs}

    # --all-segments：跨段聚合
    any_fail = any(s['c1_fail'] or s['c2_fail'] or s['c3_fail'] for s in segs)
    any_insufficient = any(s['c3_insufficient'] for s in segs) or \
        any(s['n_press'] == 0 for s in segs)
    if any_fail:
        code = 1
    elif any_insufficient:
        code = 2
    else:
        code = 0
    return code, {'mode': 'all', 'no_press': False, 'segs': segs}


def report(results):
    out = []
    if results.get('no_data'):
        out.append('数据不足：日志为空。')
        return '\n'.join(out)
    segs = results['segs']
    if results['mode'] == 'last' and results.get('no_press'):
        out.append('数据不足：末段无按压（请打一场后重跑）。')
        return '\n'.join(out)
    n_seg = len(segs)
    for si, seg in enumerate(segs):
        if results['mode'] == 'all':
            out.append(f'\n━━━ 段 {si + 1}/{n_seg} ━━━')
        ev = seg['ev']
        out.append(f"窗口内 [PRESS] 按压 {seg['n_press']} 次。")

        out.append('\n=== C1 插队（同段决策按 8 却 3s/40 行内按了星/填/灭）===')
        if seg['c1_hits']:
            for psec, key, name, dsec in seg['c1_hits']:
                out.append(f'  FAIL {fmt(psec)} 按 {key}（{name}）← 决策 {fmt(dsec)} → 按 8')
        else:
            out.append('  PASS 无插队（决策按 8 后未按星辰/填充/灭）')

        out.append('\n=== C2 [不切] 持续性（同段内 ≤30s 聚簇）===')
        info = seg['c2_info']
        out.append(f"  自匹配（DoT 缺失+点名补挂，正常）{seg['buqie_self']} 条，"
                   f"真不切 {seg['buqie_true']} 条")
        if info is None:
            out.append('  PASS 真不切不成簇')
        else:
            cnt, span, first, last = info
            verdict = 'FAIL' if seg['c2_fail'] else 'PASS'
            out.append(f'  {verdict} 真不切最长簇 {cnt} 条，跨度 {span:.0f}s '
                       f'（{fmt(first)}–{fmt(last)}）')

        out.append('\n=== C3 <800ms 连击（段窗口 latency_press.jsonl）===')
        n, spam = seg['n_walls'], seg['spam_gaps']
        if seg['c3_insufficient']:
            out.append('  数据不足：段窗口内 jsonl 压墙钟记录 0 条'
                       '（latency_press.jsonl 与 log 时间不同代）')
            verdict = '数据不足'
        else:
            verdict = 'FAIL' if spam else 'PASS'
        out.append(f'  {verdict} 段窗口内按压 {n} 次，<800ms 连击 {len(spam)} 次')
        for g in spam[:10]:
            out.append(f'    gap={g * 1000:.0f}ms')

        out.append('\n=== C4 报告（不影响退出码）===')
        out.append(f"  [OK] {len(ev['oks'])}  [拒] {len(ev['rejs'])}  "
                   f"[?] {len(ev['qs'])}  [PRE] {len(ev['pres'])}")
        if seg['rej_cls']:
            cls = '，'.join(f'{k} {v}' for k, v in
                            seg['rej_cls'].most_common())
            out.append(f'  拒绝原因分类：{cls}')
    return '\n'.join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description='战斗验收只读审计')
    ap.add_argument('--log', default=LOG, help='dot_autopress.log 路径')
    ap.add_argument('--lat', default=LAT, help='latency_press.jsonl 路径')
    ap.add_argument('--since', type=parse_hhmm, default=None,
                    help='只取该时刻（当日 HH:MM[:SS]）之后的行')
    ap.add_argument('--tail', type=int, default=4000)
    ap.add_argument('--all-segments', action='store_true',
                    help='离线分析：逐段出判据（默认只对末段验收）')
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    lines = read_window_lines(a.log, since=a.since, tail=a.tail)
    walls = load_walls(a.lat)
    code, results = run(lines, walls, all_segments=a.all_segments)
    print(report(results))
    print(f'\n退出码 {code}（0=全 PASS，1=任一 FAIL，2=数据不足）')
    return code


if __name__ == '__main__':
    sys.exit(main())
