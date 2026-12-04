# -*- coding: utf-8 -*-
"""cd_mem_dbl.py — 战斗中 CD 真值产线：Cooldown 帧 f64 对 (duration, start)。

定案（2026-12-05 02:5x，对拍铁证）：
  · 客户端战斗中照样渲染冷却转圈 = UI 层 Cooldown 对象存真实值，
    Secret 只封 Lua API 读、不封存储（PBCD_FINDINGS #17/#18 的 Lua 三路
    SEC 是 API 层掩码，内存真值不设防）。
  · 内存形态 = f64 对 (duration, start)：duration=CD 秒（瘟疫 24.071 实测，
    与回执账 24s 一致），start=GetTime() 秒（纪元=UI 加载，实测 01:34:42，
    与 Wow 进程 01:33:40 启动+登录自洽）。
  · CD 过期后值仍在（持久帧，OOC 可读可跟踪）；每次施放成 3+ 份副本。

用法：
  python cd_mem_dbl.py once            # 单次全扫（诊断）
  python cd_mem_dbl.py watch [秒]      # 产线：战斗门控差分 → cd_mem.json
                                       #（OOC 只盯已知对，近零负载）
纪元自标定：每个新对出现时 epoch=wall-start（滑动中位数，/reload 后自动重标）。
"""
import ctypes
import json
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aura_reader_v12 as ar

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

DUR_LO, DUR_HI = 1.40, 30.60
GT_LO, GT_HI = 2500.0, 60000.0
OUT_JSON = os.path.join(HERE, 'cd_mem.json')
PROBE_STATE = os.path.join(HERE, 'buffprobe_state.json')
PROBE_FRESH = 3.0

# duration → 技能（内置预设；用户学习表 cd_mem_map.json 优先且可覆盖）
DUR2SPELL = [
    (24.071, '瘟疫'), (30.0, '拥抱'), (10.0, '灭'),
    (8.0, '震爆'), (1.5, 'GCD'),
]
MAP_FILE = os.path.join(HERE, 'cd_mem_map.json')
_map_cache = {'mtime': None, 'pairs': []}


def load_map():
    """学习表热加载（mtime 变了才重读）——learn 命令写入后 watcher 免重启生效。"""
    try:
        mt = os.path.getmtime(MAP_FILE)
    except OSError:
        if _map_cache['mtime'] is not None:
            _map_cache['mtime'] = None
            _map_cache['pairs'] = []
        return []
    if _map_cache['mtime'] == mt:
        return _map_cache['pairs']
    try:
        with open(MAP_FILE, encoding='utf-8') as f:
            data = json.load(f)
        pairs = sorted(((float(v), k) for k, v in data.items()),
                       key=lambda x: -x[0])
        _map_cache['mtime'] = mt
        _map_cache['pairs'] = pairs
        return pairs
    except Exception:
        return []


def spell_for(dur):
    for d, nm in load_map():              # 学习表优先（可覆盖内置预设）
        if abs(dur - d) <= 0.35:
            return nm
    for d, nm in DUR2SPELL:
        if abs(dur - d) <= 0.25:
            return nm
    return None


def combat_flag():
    try:
        with open(PROBE_STATE, encoding='utf-8') as f:
            st = json.load(f)
        if time.time() - st.get('wall_ts', 0) > 5:
            return None
        return bool(st.get('combat'))
    except Exception:
        return None


def scan_dbl(gt_lo=GT_LO, gt_hi=GT_HI, dur_extra=None):
    """全私有堆 f64 对扫描（对齐 + 4B 错位）。返回去重后的 (addr,dur,start)。"""
    out = {}
    for base, size in ar.regions_all(private_only=True):
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = ar.rd(base + off, n)
            if not data:
                off += n
                continue
            for shift in (0, 4):
                buf = data[shift:]
                usable = (len(buf) // 8) * 8
                if usable < 16:
                    continue
                a = np.frombuffer(buf[:usable], dtype='<f8')
                m = (a >= DUR_LO) & (a <= DUR_HI)
                if dur_extra is not None:
                    m &= (a >= dur_extra[0]) & (a <= dur_extra[1])
                for i in np.nonzero(m)[0]:
                    lo, hi = max(0, i - 2), min(len(a), i + 3)
                    for j in range(lo, hi):
                        if j == i:
                            continue
                        v2 = a[j]
                        if gt_lo <= v2 <= gt_hi:
                            va = base + off + shift + int(i) * 8
                            out[va] = (round(float(a[i]), 3),
                                       round(float(v2), 3))
                            break
            off += n
    return out


def write_state(obj):
    tmp = OUT_JSON + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False)
        os.replace(tmp, OUT_JSON)
    except Exception:
        pass


def watch(seconds):
    t0 = time.time()
    # 纪元种子：tape 对拍（02:51:46 瘟疫上账 ↔ 内存对 start=4624.094）
    EPOCH_SEED = time.mktime(time.strptime('2026-12-05 02:51:46',
                                           '%Y-%m-%d %H:%M:%S')) - 4624.094
    known = {}            # addr -> (dur, start)
    epochs = [EPOCH_SEED]  # 最近 8 个 GetTime 零点（墙钟）
    baseline_done = False
    tail_until = 0.0
    print(f'[dbl-watch] {seconds}s 启动 pid={ar.PID} '
          f'epoch_seed={EPOCH_SEED:.1f}', flush=True)
    while time.time() - t0 < seconds:
        t1 = time.time()
        ok, _sw = ar.ensure_alive()
        if not ok:
            time.sleep(3)
            continue
        c = combat_flag()
        wall = time.time()
        if c:
            tail_until = wall + 30.0
        active = c or wall < tail_until
        epoch = statistics.median(epochs)
        gt_now = wall - epoch
        do_scan = active or not baseline_done
        if do_scan:
            if baseline_done:
                # 纪元已知：只看最近 5 分钟施放的 对（噪声≈0）
                hits = scan_dbl(gt_lo=max(GT_LO, gt_now - 300),
                                gt_hi=gt_now + 5)
            else:
                hits = scan_dbl()
        else:
            hits = {a: known[a] for a in list(known)[:64]}   # OOC 待机：复读已知
        spells = {}
        unknown = []
        gcd = None
        cands = []            # 本拍纪元候选（改写对/新对，防污染后裁定）
        for addr, (dur, start) in hits.items():
            prev = known.get(addr)
            known[addr] = (dur, start)
            if prev is not None and prev != (dur, start):
                cands.append(wall - start)          # 值被改写 = 刚施放
            elif prev is None and baseline_done:
                # 新地址：只有「宣称 5 分钟内施放」才算候选（GC 搬家的旧对排除）
                if start >= gt_now - 300:
                    cands.append(wall - start)
            left = round(start + dur - gt_now, 1) if gt_now else None
            # 门：只排除「start 在未来」的噪声对（cast timer 的 left 必 ≤ dur+斜差）。
            # 过期对必须保留——ready=true（可放）正来自过期的持久帧。
            if left is None or left > dur + 3:
                continue
            nm = spell_for(dur)
            ent = {'dur': dur, 'start': start, 'left': left,
                   'ready': (left <= 0), 'addr': addr}
            if nm == 'GCD':
                if -0.5 <= left <= 1.6 and (
                        gcd is None or left > (gcd.get('left') or -99)):
                    gcd = ent
            elif nm:
                if nm not in spells or left > (spells[nm].get('left') or -99):
                    spells[nm] = ent
            elif -0.5 <= left <= dur + 120:
                unknown.append(ent)   # 未名对只报新鲜的（首施放在这里现身）
                if left >= dur - 2:   # 刚施放（±2s）→ 高亮学习候选
                    print(f'[learn 候选] dur={dur}s start={start} '
                          f'← 刚施放、未命名；确认后执行 '
                          f'python tools/cd_mem_dbl.py learn <技能名> {dur}',
                          flush=True)
        # 纪元裁定：候选中位数；≥3 个共识且偏离 >90s → 跳变采纳（/reload 形态）
        if cands:
            med = statistics.median(cands)
            agree = sum(1 for x in cands if abs(x - med) <= 2)
            cur = statistics.median(epochs)
            if agree >= 3 and abs(med - cur) > 90:
                epochs = [med]
                print(f'[dbl-watch] 纪元跳变采纳 → {med:.1f}（共识 {agree}）',
                      flush=True)
            elif cur is not None and abs(med - cur) <= 90:
                epochs.append(med)
                epochs = epochs[-8:]
        baseline_done = True
        if gt_now is not None and len(known) > 256:
            known = {a: v for a, v in known.items() if v[1] >= gt_now - 600}
        write_state({'ts': wall, 'pid': ar.PID, 'combat': c,
                     'epoch': epoch, 'gt_now': round(gt_now, 2),
                     'spells': spells, 'gcd': gcd,
                     'unknown': unknown[:12], 'pairs': len(hits)})
        if active or not baseline_done:
            print(f"[{time.strftime('%H:%M:%S')}] combat={c} pairs={len(hits)} "
                  f"gt={gt_now:.1f} "
                  f"spells={ {k: v.get('left') for k, v in spells.items()} } "
                  f"gcd={gcd.get('left') if gcd else None} "
                  f"unknown={len(unknown)}", flush=True)
        time.sleep(max(0.5, (1.0 if active else 3.0) - (time.time() - t1)))
    print('[dbl-watch] 结束', flush=True)


def cmd_learn(args):
    """learn [名 秒 | 空=列表]：实测 duration 录入学习表（热生效）。"""
    data = {}
    if os.path.exists(MAP_FILE):
        try:
            with open(MAP_FILE, encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            data = {}
    if not args:
        print('当前学习表 cd_mem_map.json:', json.dumps(data, ensure_ascii=False))
        print('内置预设:', [(nm, d) for d, nm in DUR2SPELL])
        return 0
    if len(args) < 2:
        print('用法: learn <技能名> <实测秒数>')
        return 2
    name, dur = args[0], float(args[1])
    data[name] = dur
    with open(MAP_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    print(f'已录入 {name} = {dur}s → cd_mem_map.json（watcher 热生效，免重启）')
    return 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'once'
    if cmd == 'learn':
        return cmd_learn(sys.argv[2:])
    if not ar.h:
        ar.reopen()
    if not ar.h:
        print('no game')
        return 1
    if cmd == 'once':
        t0 = time.time()
        hits = scan_dbl()
        from collections import Counter
        c = Counter((h[0], ) for h in hits.values())
        print(f'once {time.time() - t0:.1f}s，对 {len(hits)}，dur 分布：')
        for d, n in c.most_common(20):
            print(f'  dur={d} ×{n}')
    elif cmd == 'watch':
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 7200.0
        watch(secs)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
