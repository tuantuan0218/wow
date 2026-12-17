# -*- coding: utf-8 -*-
"""latency_probe.py — 『nxt 决策变化 → 对应按键落地』端到端延迟实测。

为什么单独一个脚本（2026-12-08 用户报「判断速度太慢」）：
  链路等待是**叠加**的，各有各的常数：
    L1 Lua decide 拍子   PBRotate TICK=0.25s（_G.PBRNextSpellID 只在拍子上变）
    L2 读通道            pbread 节点缓存（命中 ~0.02ms / 未命中会全表 walk，秒级）
    L3 Python 轮询        dot_autopress --poll=0.12s（默认）
    L4 按压门            COOLDOWN=1.2s / pending 核账封锁 / blind_wait 5s 起步
    L5 SendInput→游戏识别 press_vk hold=4ms + 客户端处理
  不先量就调参数＝盲调。

口径（单一真值，不做推断）：
  · 只采样 _G.PBRNextSpellID（read_number；**只读存在的名**——读不存在的名会
    触发全表 walk，实测 1.8~3.4s/次，会把采样率压到 0.6Hz，必砍）。
  · 每次值**变化**打一条样本（wall 墙钟 + 本次读耗时）。
  · 与 dot_autopress 的按压事件配对：读 latency_press.jsonl
    （dot_autopress 在每次 PRESS 时追加的毫秒精度行，纯增量、不改行为）。
  · 配对规则：
        nxt != 0  → 按该 nxt 对应的技能键（5/6/7/8）
        nxt == 0  → 插件点名"无技能"，dot_autopress 走规则C：9(星辰)/0(填充)/[(灭)
                    → 与「最近一次 nxt 变成 0」的时刻配对
  · 输出：
        nxt_change_gap_ms   nxt 相邻变化间隔（L1 拍子 + 决策节奏）
        nxt_to_press_ms     决策→按键（L1+L2+L3+L4）
        press_to_ack_ms     按键→回执（L5 + 回执通道）

用法：
    python -X utf8 tools/latency_probe.py -w 60            # 采样 60s
    python -X utf8 tools/latency_probe.py -w 60 --poll 0.02
    python -X utf8 tools/latency_probe.py --selfcheck      # 只测采样率，不采样
    python -X utf8 tools/latency_probe.py --report         # 重算并打印上次报告
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

SAMPLE_OUT = os.path.join(HERE, 'latency_samples.jsonl')
REPORT_OUT = os.path.join(HERE, 'latency_report.json')
PRESS_JSONL = os.path.join(HERE, 'latency_press.jsonl')
AUTOPRESS_LOG = os.path.join(HERE, 'dot_autopress.log')

# nxt(spellID) → 该技能按键字符
KEY_OF_NXT = {589: '5', 2944: '6', 15286: '7', 8092: '8'}
# 规则C 触发的伪 id（PBRotate 永不提名这些，nxt=0 时由 dot_autopress 自行判定）
KEY_OF_RULE_C = {'9': 9009, '0': 9000, '[': 9001}
NAME_OF_KEY = {'5': '痛', '6': '噬灵瘟疫', '7': '吸血鬼拥抱', '8': '心灵震爆',
               '9': '星辰碎片', '0': '填充技', '[': '暗言术：灭'}


def read_press_events(after_wall: float):
    """→ [(wall_ts, key, skill_id, nxt_at_press)]；优先 JSONL，缺失回落日志。"""
    out = []
    if os.path.exists(PRESS_JSONL):
        try:
            with open(PRESS_JSONL, encoding='utf-8') as f:
                for ln in f:
                    ln = ln.strip()
                    if not ln:
                        continue
                    try:
                        d = json.loads(ln)
                    except json.JSONDecodeError:
                        continue
                    w = d.get('wall') or 0
                    if w < after_wall:
                        continue
                    out.append((float(w), str(d.get('key')), d.get('skill'),
                                d.get('nxt')))
        except OSError:
            pass
    return out


def read_ack_events(after_wall: float):
    """→ [(wall_ts, 技能名)]：从 dot_autopress.log 的 [OK] 行取（1s 粒度，仅作参考）。"""
    import re
    out = []
    pat = re.compile(r'^(\d\d:\d\d:\d\d)\s+\[OK\] (\S+)')
    try:
        with open(AUTOPRESS_LOG, encoding='utf-8', errors='replace') as f:
            lines = f.readlines()[-8000:]
    except OSError:
        return out
    day = time.strftime('%Y-%m-%d', time.localtime(after_wall))
    for ln in lines:
        m = pat.match(ln)
        if not m:
            continue
        try:
            hh, mm, ss = (int(x) for x in m.group(1).split(':'))
        except ValueError:
            continue
        t = time.mktime(time.strptime(f'{day} {hh:02d}:{mm:02d}:{ss:02d}',
                                      '%Y-%m-%d %H:%M:%S'))
        if t < after_wall - 43200:
            t += 86400
        if t >= after_wall:
            out.append((t, m.group(2)))
    return out


def selfcheck(pid: int, poll: float, secs: float = 3.0) -> float:
    """实测采样率（reads/秒）。≥40 才允许上战场采数据。"""
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    gr.read_number('PBRNextSpellID')      # 预热：建缓存
    t0 = time.time()
    n = 0
    while time.time() - t0 < secs:
        gr.read_number('PBRNextSpellID')
        n += 1
        time.sleep(poll)
    rate = n / (time.time() - t0)
    print(f'[latency] selfcheck: {n} 次读 / {time.time()-t0:.2f}s = {rate:.1f} 读/秒'
          f'  （要求 ≥40）')
    return rate


def main():
    ap = argparse.ArgumentParser(description='nxt→按键 端到端延迟实测')
    ap.add_argument('-w', '--watch', type=float, default=60.0, help='采样秒数')
    ap.add_argument('--poll', type=float, default=0.02,
                    help='采样间隔（默认 0.02s，远小于 Lua 的 0.25s 拍子）')
    ap.add_argument('--pid', type=int, default=0, help='显式 Wow pid')
    ap.add_argument('--selfcheck', action='store_true', help='只测采样率')
    ap.add_argument('--report', action='store_true', help='重算并打印上次报告')
    a = ap.parse_args()

    if a.report:
        # 支持从磁盘重算（流式落盘后不需要内存里的 samples）
        samples = []
        try:
            with open(SAMPLE_OUT, encoding='utf-8') as f:
                for ln in f:
                    ln = ln.strip()
                    if ln:
                        try:
                            samples.append(json.loads(ln))
                        except json.JSONDecodeError:
                            pass
        except OSError:
            pass
        build_report(samples, 0)
        print_report()
        return 0

    from pbread import GlobalReader
    from bp_tape import wow_pid

    pid = a.pid or wow_pid()
    if not pid:
        print('[latency] 找不到 Wow 进程', flush=True)
        return 2
    if a.selfcheck:
        rate = selfcheck(pid, a.poll)
        return 0 if rate >= 40 else 3

    gr = GlobalReader(pid)
    gr.read_number('PBRNextSpellID')      # 预热缓存
    print(f'[latency] pid={pid} 采样 {a.watch}s poll={a.poll}s → {SAMPLE_OUT}',
          flush=True)

    t0 = time.time()
    samples = []
    last = object()
    n_read = 0
    n_fail = 0
    # ★流式落盘：900s 采样中途被打断也不丢数据（旧版只在末尾写一次）
    fsm = open(SAMPLE_OUT, 'w', encoding='utf-8')
    while time.time() - t0 < a.watch:
        wk = time.time()
        try:
            v = gr.read_number('PBRNextSpellID')
            n_read += 1
        except Exception:
            v = None
            n_fail += 1
        if v is not None:
            v = int(v)
            if v != last:
                rec = {'nxt': v, 'wall': wk,
                       'read_ms': (time.time() - wk) * 1000.0}
                samples.append(rec)
                fsm.write(json.dumps(rec, ensure_ascii=False) + '\n')
                fsm.flush()
                last = v
        time.sleep(a.poll)
    fsm.close()
    print(f'[latency] 采 {len(samples)} 个变化样本（读 {n_read} 次 / 失败 {n_fail}，'
          f'采样率 {n_read/max(1e-9, time.time()-t0):.1f}/s）', flush=True)
    build_report(samples, a.watch)
    print_report()
    return 0


def build_report(nxt_samples, watch_s):
    if not nxt_samples:
        rep = {'ok': False,
               'err': '无 nxt 样本（脱战时 nxt 恒 0 不变；需战斗中采样）'}
    else:
        after = nxt_samples[0]['wall'] - 1.0
        presses = read_press_events(after)
        acks = read_ack_events(after)
        rows = []
        for w, key, skill, nxt_at in presses:
            if nxt_at is not None and int(nxt_at) != 0:
                want = KEY_OF_NXT.get(int(nxt_at))
                # nxt 当时点名了这个技能、按键也是它 → 直接按「该 nxt 变化」配
                cand = [s for s in nxt_samples
                        if s['wall'] <= w and s['nxt'] == int(nxt_at)]
            else:
                want = key
                # 规则C：与「最近一次 nxt 变成 0」配对
                cand = [s for s in nxt_samples if s['wall'] <= w and s['nxt'] == 0]
            if not cand:
                continue
            s = cand[-1]
            nm = NAME_OF_KEY.get(key, '')
            ack = next((t for t, an in acks
                        if t >= w - 0.2 and nm and (nm in an or an in nm)), None)
            rows.append({
                'key': key, 'nxt': s['nxt'], 'nxt_wall': s['wall'],
                'press_wall': w, 'nxt_to_press_ms': (w - s['wall']) * 1000.0,
                'press_to_ack_ms': ((ack - w) * 1000.0) if ack else None,
            })
        gaps = [(nxt_samples[i + 1]['wall'] - nxt_samples[i]['wall']) * 1000.0
                for i in range(len(nxt_samples) - 1)]

        def stat(xs):
            xs = sorted(x for x in xs if x is not None)
            if not xs:
                return None
            n = len(xs)
            return {'n': n, 'min': round(xs[0], 1),
                    'p50': round(xs[n // 2], 1),
                    'p90': round(xs[min(n - 1, int(n * 0.9))], 1),
                    'max': round(xs[-1], 1),
                    'mean': round(sum(xs) / n, 1)}

        rep = {
            'ok': True, 'watch_s': watch_s,
            'nxt_changes': len(nxt_samples),
            'presses': len(presses),
            'presses_paired': len(rows),
            'nxt_change_gap_ms': stat(gaps),
            'nxt_to_press_ms': stat([r['nxt_to_press_ms'] for r in rows]),
            'press_to_ack_ms': stat([r['press_to_ack_ms'] for r in rows]),
            'read_latency_ms': stat([s['read_ms'] for s in nxt_samples]),
            'rows': rows,
        }
    with open(REPORT_OUT, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    return rep


def print_report():
    try:
        with open(REPORT_OUT, encoding='utf-8') as f:
            r = json.load(f)
    except OSError:
        print('[latency] 没有报告（先跑一次采样）')
        return
    if not r.get('ok'):
        print(f"[latency] 报告不可用：{r.get('err')}")
        return
    print(f"\n=== nxt→按键 延迟报告（采样 {r['watch_s']}s）===")
    print(f"  nxt 变化样本 {r['nxt_changes']} 个；"
          f"按压 {r['presses']} 次，配对 {r['presses_paired']} 次")
    for label, key in (
            ('nxt 变化间隔 (L1 拍子)', 'nxt_change_gap_ms'),
            ('nxt→按键    (L1+L2+L3+L4)', 'nxt_to_press_ms'),
            ('按键→回执   (L5+回执通道)', 'press_to_ack_ms'),
            ('单次读耗时  (L2 读通道)', 'read_latency_ms')):
        s = r.get(key)
        if not s:
            print(f'  {label:30s} —（无样本）')
            continue
        print(f'  {label:30s} n={s["n"]:3d}  min={s["min"]:7.1f}  '
              f'p50={s["p50"]:7.1f}  p90={s["p90"]:7.1f}  max={s["max"]:7.1f}')
    print()


if __name__ == '__main__':
    sys.exit(main())
