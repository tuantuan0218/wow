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
# ★灭已移出内置：服务端 CD 实测 27.97s（03:4x 三簇+节奏实证），10s 是 11-19
#   旧值——留着会让 10.0 垃圾对误标成灭。灭走学习表。
DUR2SPELL = [
    (24.071, '瘟疫'), (30.0, '拥抱'),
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


def scan_se(durs, gt_lo, gt_hi):
    """(start,end) 格式扫描：相邻 f64 对 end-start≈已知 CD（UI 冷却帧，×1 位点）。

    2026-12-05 03:5x 定案：灭/星辰等 R 页技能的冷却帧是 (start, end) 双
    GetTime 值，与 PBRotate 内部的 (dur, start) 是两套格式。
    durs=None → 不按 duration 过滤（未知技能首施放侦测用，配合窄 v1 窗）。
    → {addr: (dur, end)}
    """
    out = {}
    floor = max(5.0, gt_lo)   # ★(0.0,X) 反向零表海洋剔除（04:4x 卡死教训）
    cap = 60000               # 内层命中硬顶（防意外海洋拖死单拍）
    for base, size in ar.regions_all(private_only=True):
        if len(out) >= cap:
            break
        off = 0
        while off < size:
            if len(out) >= cap:
                break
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
                v1, v2 = a[:-1], a[1:]
                with np.errstate(over='ignore', invalid='ignore'):
                    diff = v2 - v1
                m = (v1 >= floor) & (v1 <= gt_hi)
                m &= (diff >= 1.2) & (diff <= 31.5)
                m &= (v2 >= floor) & (v2 <= gt_hi + 40)
                idx = np.nonzero(m)[0]
                if durs is not None:
                    for i in idx:
                        d = float(diff[i])
                        for t in durs:
                            if abs(d - t) <= 0.30:
                                va = base + off + shift + int(i) * 8
                                out[va] = (round(d, 3), round(float(v2[i]), 3))
                                break
                else:
                    for i in idx:
                        va = base + off + shift + int(i) * 8
                        out[va] = (round(float(diff[i]), 3),
                                   round(float(v2[i]), 3))
            off += n
    return out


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
    # 纪元种子：最后验证值（03:44:13 共识 59 采纳；其后 SE 簇 292-496 与战斗
    # 时间线吻合——03:4x 的多次 /reload 使 01:34:42 原始种子失效）
    EPOCH_SEED = 1796413389.8
    known = {}            # addr -> (dur, start)
    se_known = {}         # addr -> (dur, end)   （(start,end) 格式帧）
    printed_cand = set()  # 已打印过的学习候选（dur,start）去重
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
            # 宽窗全扫（/reload 把 GetTime 归零，固定窗会漏新纪元的对——
            # 03:1x 实战教训：/reload 后产线全瞎）。噪声三层剔：
            # gt≥30（静态表 gt=0.0 ×600 簇）+ 复制品≥2（真计时器按渲染位点复制）
            hits_all = scan_dbl(gt_lo=0.0, gt_hi=max(gt_now + 60, 70000.0))
            from collections import Counter
            rep = Counter((v[0], v[1]) for v in hits_all.values())
            hits = {a: v for a, v in hits_all.items()
                    if v[1] >= 5 and rep[(v[0], v[1])] >= 2}
            # SE 格式单趟宽网（(start,end) 全 diff，分类在评估段做）：
            # 04:4x 教训——se_fresh 独立全堆扫使单拍 19-28s，施放新鲜窗全错过
            se_hits = scan_se(None, max(0.0, gt_now - 400), gt_now + 60)
        else:
            hits = {a: known[a] for a in list(known)[:64]}   # OOC 待机：复读已知
            se_hits = {a: se_known[a] for a in list(se_known)[:80]}
        spells = {}
        unknown = []
        gcd = None
        cands = []            # 本拍纪元候选（改写对/新对，防污染后裁定）
        # ── 段1：纯收集（不做门/不做评估）+ 纪元候选 ─────────────────
        stash = []            # (fmt, addr, dur, anchor, is_new) anchor=cast时刻
        for addr, (dur, start) in hits.items():
            prev = known.get(addr)
            known[addr] = (dur, start)
            is_new = False
            if prev is not None and prev != (dur, start):
                cands.append(wall - start)          # 值被改写 = 刚施放
                is_new = True
            elif prev is None and baseline_done:
                # 新地址 = 本拍间隔内被写入（施放痕迹）→ 纪元候选。
                # 旧纪元残留/GC 搬家也在此进入，靠共识裁定。
                cands.append(wall - start)
                is_new = True
            stash.append(('ds', addr, dur, start, is_new))
        for addr, (dur, end) in list(se_hits.items())[:3000]:
            prev = se_known.get(addr)
            se_known[addr] = (dur, end)
            is_new = False
            if prev is not None and prev != (dur, end) and baseline_done:
                cands.append(wall - (end - dur))
                is_new = True
            elif prev is None and baseline_done:
                cands.append(wall - (end - dur))
                is_new = True
            stash.append(('se', addr, dur, end, is_new))
        # ── 纪元裁定先于评估（04:3x 教训：施放瞬间撞上纪元跳变时，旧
        #    gt_now 会把候选 left 算错并压掉学习候选——星辰首施放被吞实锤）
        if cands:
            med = statistics.median(cands)
            agree = sum(1 for x in cands if abs(x - med) <= 2)
            cur = statistics.median(epochs)
            if agree >= 2 and abs(med - cur) > 90:
                # ★≥2：SE 按钮冷却帧只有 ~2 副本（×1 位点×2 处），≥3 永远凑不齐
                epochs = [med]
                print(f'[dbl-watch] 纪元跳变采纳 → {med:.1f}（共识 {agree}）',
                      flush=True)
            elif cur is not None and abs(med - cur) <= 90:
                epochs.append(med)
                epochs = epochs[-8:]
        epoch = statistics.median(epochs)
        gt_now = wall - epoch
        # ── 段2：评估（用裁定后的 gt_now 算 left/门/学习候选）──────────
        for fmt, addr, dur, anchor, is_new in stash:
            if fmt == 'ds':
                left = round(anchor + dur - gt_now, 1)
                cast_t = anchor
            else:
                left = round(anchor - gt_now, 1)     # se: anchor=end
                cast_t = round(anchor - dur, 3)
            if left > dur + 3:                       # 未来 start 噪声
                continue
            nm = spell_for(dur)
            ent = {'dur': dur, 'start': round(cast_t, 3), 'left': left,
                   'ready': (left <= 0), 'addr': addr, 'fmt': fmt,
                   'seen': round(wall, 1)}
            if nm == 'GCD':
                if -0.5 <= left <= 1.6 and (
                        gcd is None or left > (gcd.get('left') or -99)):
                    gcd = ent
            elif nm:
                if nm not in spells or left > (spells[nm].get('left') or -99):
                    spells[nm] = ent
            else:
                # ★发现通道不受纪元毒化：新观测即入桶（left 在坏纪元下无意义）
                unknown.append(ent)
                if is_new and fmt == 'se':
                    key = (round(dur, 2), round(cast_t, 1))
                    if key not in printed_cand:
                        printed_cand.add(key)
                        print(f'[learn 候选·SE] dur={dur}s start={ent["start"]} '
                              f'← 刚施放；确认后 learn <技能名> {dur}', flush=True)
        baseline_done = True
        if gt_now is not None and len(known) > 256:
            known = {a: v for a, v in known.items() if v[1] >= gt_now - 600}
        if gt_now is not None and len(se_known) > 256:
            se_known = {a: v for a, v in se_known.items() if v[1] >= gt_now - 600}
        write_state({'ts': wall, 'pid': ar.PID, 'combat': c,
                     'epoch': epoch, 'gt_now': round(gt_now, 2),
                     'spells': spells, 'gcd': gcd,
                     'unknown': sorted(unknown,
                                       key=lambda e: -(e.get('seen') or 0))[:24],
                     'pairs': len(hits)})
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
        # 宽窗全扫（/reload 后 GetTime 归零，固定 gt 下限会漏新纪元的对）
        hits = scan_dbl(gt_lo=0.0, gt_hi=70000.0)
        # 复制品过滤：真计时器按渲染位点复制（×3~145 实证），噪声对多为 ×1
        from collections import Counter
        rep = Counter((v[0], v[1]) for v in hits.values())
        kept = {a: v for a, v in hits.items() if rep[(v[0], v[1])] >= 2}
        c = Counter(round(v[0], 3) for v in kept.values())
        print(f'once {time.time() - t0:.1f}s，对 {len(hits)}（复制品≥2 保留 '
              f'{len(kept)}），dur 分布：')
        for d, n in c.most_common(24):
            gts = sorted(set(round(v[1], 1) for v in kept.values()
                             if round(v[0], 3) == d))
            print(f'  dur={d} ×{n}  gt={gts[:6]}')
        # ★全量保存（动作条按钮冷却帧只有 ×1 渲染位点，replica≥2 会漏；
        #   静态噪声靠双快照 diff 抵消）。打印分布仍按复制品排序便于人工读。
        p = os.path.join(HERE, f'cd_mem_dbl_{time.strftime("%H%M%S")}.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'ts': time.time(), 'pid': ar.PID,
                       'hits': [{'addr': a, 'dur': v[0], 'gt': v[1]}
                                for a, v in hits.items()]},
                      f, ensure_ascii=False)
        print(f'  → {p}（全量 {len(hits)}）')
    elif cmd == 'watch':
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 7200.0
        watch(secs)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
