# -*- coding: utf-8 -*-
"""combat_acceptance.py — 战斗验收只读审计（2026-12-13）。
给用户打完一场后一键出三判据结论（current.md 阻塞点0）：
  C1 插队：决策行 → 按 8 后 3s 内却按了星(9)/填(0)/灭([) → FAIL
  C2 [不切] 持续：聚簇后最长簇跨度>60s 或单簇≥5 条 → FAIL
  C3 <800ms 连击：段窗口内 latency_press.jsonl 相邻 gap∈(0,0.8)s 计数≠0 → FAIL
  C4 纯报告：按压/回执/拒绝/原因分类计数（不影响退出码）

只读，不改任何行为、不写日志。正则口径抄自 tools/latency_audit.py。

用法: python -X utf8 tools/combat_acceptance.py [--log PATH] [--lat PATH]
                                       [--since HH:MM[:SS]] [--tail N]
退出码: 0=全 PASS；1=任一 FAIL；2=窗口内无 [PRESS]（数据不足）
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
RE_GATE = re.compile(r'插件无技能可打 ([\d.]+)s')
RE_GATE_KEY = re.compile(r'→ 按 (\S+)')
RE_DECIDE = re.compile(r'→ 按 (\S)')  # 决策目标键（单字符，剥掉「（优先于…）」尾注）
RE_Q = re.compile(r'\[\?\] ')
RE_PRE = re.compile(r'\[PRE\]')
RE_BUQIE = re.compile(r'\[不切\]')
RE_MB = re.compile(r'心爆(\d+)s')  # noqa: 旧 C1 锚（四舍五入显示，不可做判据，见 C1 注释）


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


def parse_lines(lines):
    """扫窗口行，产出结构化事件（口径与 latency_audit 一致）。"""
    ev = {
        'presses': [],      # (sec, key, name)
        'rejs': [],         # (sec_frac, name, why)
        'oks': [],          # (sec, name)
        'qs': [], 'pres': [],
        'buqie': [],        # [不切] 行秒
        'decisions': [],    # 决策行 (sec, mb_cd_sec)
        'ts': [],           # 全部带时间戳行（求窗口）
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
        if RE_BUQIE.search(ln):
            ev['buqie'].append(sec)
            continue
        # 决策行：不变量=决策目标与实际按键不一致；形如「… → 按 8」（震爆成品 CD=0
        # … → 按 8（优先于星辰/鞭子）、「插件点名 心灵震爆(8092) → 按 8」等）。
        # 注意：心爆{:.0f}s 是四舍五入显示（0.4s 也打 0s），不可做判据锚。
        kmd = RE_DECIDE.search(ln)
        if kmd and sec is not None:
            ev['decisions'].append((sec, kmd.group(1), pos))
            continue
        if RE_PRE.search(ln):
            ev['pres'].append(sec)
            continue
    return ev


# ── C1 插队 ──
def check_c1(presses, decisions):
    """决策行 → 按 8 后 3s 内却按了星(9)/填(0)/灭([) → 命中清单。"""
    hits = []
    for psec, key, name, ppos in presses:
        if key not in ('9', '0', '['):
            continue
        # 只看按压行之前（按文件序）的决策，且限定 3s 时间窗
        cands = [d for d in decisions
                 if d[0] is not None and d[2] < ppos
                 and 0 <= psec - d[0] <= 3.0]
        if cands and cands[-1][1] == '8':
            hits.append((psec, key, name, cands[-1][0]))
    return hits


# ── C2 [不切] 聚簇 ──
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


# ── C3 <800ms 连击 ──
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
    """窗口（log 首尾时间戳折当日 epoch）内相邻 gap∈(0,0.8)s 计数。"""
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


def run(lines, walls_all, day0=None):
    """核心审计：返回 (exit_code, results dict)。可注入 day0 供测试。"""
    ev = parse_lines(lines)
    if day0 is None:
        lt = time.localtime()
        day0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))

    n_press = len(ev['presses'])
    if n_press == 0:
        return 2, {'data_insufficient': True, 'n_press': 0, 'ev': ev}

    c1_hits = check_c1(ev['presses'], ev['decisions'])
    c2_info, c2_fail = check_c2(ev['buqie'])
    n_walls, spam_gaps = check_c3(walls_all, ev['ts'], day0)
    c3_fail = len(spam_gaps) != 0
    # log 窗口有按压但 jsonl 压墙钟记录为 0 → C3 判数据不足（不同代），不 PASS
    c3_insufficient = (n_walls == 0)

    rej_cls = Counter(classify_rej(why) for _, _, why in ev['rejs'])
    results = {
        'data_insufficient': False, 'n_press': n_press, 'ev': ev,
        'c1_hits': c1_hits, 'c1_fail': bool(c1_hits),
        'c2_info': c2_info, 'c2_fail': c2_fail,
        'n_walls': n_walls, 'spam_gaps': spam_gaps, 'c3_fail': c3_fail,
        'c3_insufficient': c3_insufficient, 'rej_cls': rej_cls,
    }
    any_fail = bool(c1_hits) or c2_fail or c3_fail
    any_insufficient = c3_insufficient
    if any_fail:
        exit_code = 1
    elif any_insufficient:
        exit_code = 2
    else:
        exit_code = 0
    return exit_code, results


def report(results):
    out = []
    if results['data_insufficient']:
        out.append('数据不足：窗口内无 [PRESS] 按压行——请先打一场再验收。')
        return '\n'.join(out)
    ev = results['ev']
    out.append(f"窗口内 [PRESS] 按压 {results['n_press']} 次。")

    out.append('\n=== C1 插队（决策按 8 却 3s 内按了星/填/灭）===')
    if results['c1_hits']:
        for psec, key, name, dsec in results['c1_hits']:
            out.append(f'  FAIL {fmt(psec)} 按 {key}（{name}）← 决策 {fmt(dsec)} → 按 8')
    else:
        out.append('  PASS 无插队（决策按 8 后未按星辰/填充/灭）')

    out.append('\n=== C2 [不切] 持续性（≤30s 聚簇）===')
    info = results['c2_info']
    if info is None:
        out.append('  PASS 窗口内无 [不切] 行')
    else:
        cnt, span, first, last = info
        verdict = 'FAIL' if results['c2_fail'] else 'PASS'
        out.append(f'  {verdict} 最长簇 {cnt} 条，跨度 {span:.0f}s '
                   f'（{fmt(first)}–{fmt(last)}）')

    out.append('\n=== C3 <800ms 连击（段窗口 latency_press.jsonl）===')
    n, spam = results['n_walls'], results['spam_gaps']
    verdict = ('FAIL' if spam else
               ('数据不足' if results['c3_insufficient'] else 'PASS'))
    if results['c3_insufficient']:
        out.append('  数据不足：窗口内 jsonl 压墙钟记录 0 条（latency_press.jsonl 与 log 时间不同代）')
    out.append(f'  {verdict} 窗口内按压 {n} 次，<800ms 连击 {len(spam)} 次')
    for g in spam[:10]:
        out.append(f'    gap={g * 1000:.0f}ms')

    out.append('\n=== C4 报告（不影响退出码）===')
    out.append(f"  [OK] {len(ev['oks'])}  [拒] {len(ev['rejs'])}  "
               f"[?] {len(ev['qs'])}  [PRE] {len(ev['pres'])}")
    if results['rej_cls']:
        cls = '，'.join(f'{k} {v}' for k, v in
                        results['rej_cls'].most_common())
        out.append(f'  拒绝原因分类：{cls}')
    return '\n'.join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description='战斗验收只读审计')
    ap.add_argument('--log', default=LOG, help='dot_autopress.log 路径')
    ap.add_argument('--lat', default=LAT, help='latency_press.jsonl 路径')
    ap.add_argument('--since', type=parse_hhmm, default=None,
                    help='只取该时刻（当日 HH:MM[:SS]）之后的行')
    ap.add_argument('--tail', type=int, default=4000)
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    lines = read_window_lines(a.log, since=a.since, tail=a.tail)
    walls = load_walls(a.lat)
    code, results = run(lines, walls)
    print(report(results))
    print(f'\n退出码 {code}（0=全 PASS，1=任一 FAIL，2=数据不足）')
    return code


if __name__ == '__main__':
    sys.exit(main())
