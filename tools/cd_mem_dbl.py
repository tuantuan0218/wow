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
import struct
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


def spell_for(dur, fmt=None):
    """duration → 技能名。fmt 用于消除 ±30s 同窗歧义。

    ★2026-12-06 定案（拥抱曾整批消失的真实根因）：
      拥抱（PBRotate 内部账对，ds 格式）= 30.0~30.1s
      星辰碎片（UI 按钮冷却帧，se 格式）= 30.012s
      学习表录入「星辰碎片 30.0」后，单看 duration 两者不可分 → 学习表
      胜出 → ds 帧被判成星辰 → 调用端 `continue` 丢弃 → 拥抱从此无真值
      （日志实证：05:02 学习后 watchB-H 的拥抱计数全为 0）。
      故：格式即证据——ds+~30s = 拥抱，se+~30s = 星辰碎片。
    """
    if fmt == 'ds' and 29.0 <= dur <= 31.4:
        return '拥抱'                      # 账对格式，拥抱优先于星辰
    for d, nm in load_map():              # 学习表优先（可覆盖内置预设）
        if abs(dur - d) <= 0.35:
            return nm
    for d, nm in DUR2SPELL:
        if abs(dur - d) <= 0.25:
            return nm
    return None


def probe_epoch():
    """probe fresh → (wall_ts, epoch=wall_ts−gt)；插件侧 GetTime 真值，权威。
    ★2026-12-06：两次假采纳（+147228/+13020s）都发生在无 tape 复核窗口，
    probe 0.4s 一拍恒可用，优先级高于一切内存推算。"""
    try:
        with open(PROBE_STATE, encoding='utf-8') as f:
            st = json.load(f)
        w = st.get('wall_ts', 0)
        g = st.get('gt')
        if not w or g is None or time.time() - w > PROBE_FRESH:
            return None
        return (float(w), float(w) - float(g))
    except Exception:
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


def tape_last_plague_wall():
    """tape 尾部最后一次瘟疫回执（seg1 跳升）的墙钟；无则 None。

    ±0.5s 精度（tape 拍频 0.4s）——足够纪元锚定（epoch 误差 1s = left 误差 1s）。
    """
    try:
        with open(os.path.join(HERE, 'bp_tape.jsonl'), encoding='utf-8') as f:
            lines = f.readlines()[-300:]
        prev = None
        last = None
        for line in lines:
            try:
                r = json.loads(line)
            except Exception:
                continue
            ds = r.get('dotsecs') or ''
            if len(ds) != 6:
                continue
            cur = int(ds[2:4])
            if prev is not None and cur > prev and prev > 10:
                last = r['wall_ts']
            elif prev is None and cur >= 20:
                last = r['wall_ts']
            prev = cur
        return last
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


def newest_plague_start(known_map):
    """当前已知 ds 对里最新一份瘟疫 start（duration 指纹 23.7~24.6，免纪元）。"""
    ps = [v[1] for v in known_map.values() if 23.7 <= v[0] <= 24.6]
    return max(ps) if ps else None


def judge_epoch_jump(med, cur, agree, tape_anchor=None, plague_newest=None,
                    wall=None, gt_floor=30.0, probe_anchor=None):
    """纪元跳变闸门 → (verdict, detail)；verdict ∈ {'adopt','track','noise'}。

    ★2026-12-06 定案（watchH 14 次假采纳事故）：旧代码只要「共识 ≥2 且
      偏离 >90s」就整段采纳，结果冷扫每拍都把陈旧残留对算成「新施放」，
      med 每次都比 cur 大 ~一个冷扫周期（实测 +90.3/+91.0/+156.4…），
      采纳后 gt_now 被逐步压小（60→85 一路缩），真帧 left 超 dur+3 被丢、
      known 又被短 gt 清窗 → 收官产物 cd_mem.json 成 spells={} pairs=0。

    真纪元变更只有两种：
      ① /reload → GetTime 归零（epoch 大幅跳，gt 同步变很小）
      ② 重启游戏 → 新会话 epoch = 新墙钟 - 小 gt
    两者都只能靠「跳变足够大（>3000s）」或「tape 瘟疫回执硬对应复核」
    与噪声区分；小而持续的增量漂移 = 表噪声，一律拒绝。
    """
    if cur is None:
        return 'adopt', '无基准，首标定'
    # ★gt 死区保险丝（2026-12-06 前移）：采纳后 gt 逼近 0 = 纪元不可信。
    #   真正的 /reload/重启场景由 probe 纪元每拍自愈（probe 在时闸门被否决
    #   也能恢复），probe 掉线时保守拒采——宁慢勿污。
    if wall is not None and (wall - med) < gt_floor:
        return 'noise', f'采纳后 gt={wall - med:.0f}s 不可信（死区拦截）'
    jump = med - cur
    if abs(jump) <= 60:
        return 'track', f'微调 {jump:+.1f}s'
    if tape_anchor is not None and plague_newest is not None and \
            abs((tape_anchor - plague_newest) - med) <= 8.0:
        if probe_anchor is None or abs(med - probe_anchor) <= 5.0:
            return 'adopt', f'tape 瘟疫回执复核通过 {jump:+.1f}s'
        return 'noise', f'tape 复核过但与 probe 纪元矛盾 {med - probe_anchor:+.1f}s'
    if abs(jump) > 3000:
        if probe_anchor is not None:
            if abs(med - probe_anchor) <= 5.0:
                return 'adopt', f'大跳变且 probe 同源佐证 {jump:+.1f}s'
            return 'noise', (f'大跳变被 probe 纪元否决 '
                             f'(med-probe {med - probe_anchor:+.1f}s)')
        return 'adopt', f'GetTime 归零/重启式跳变 {jump:+.1f}s'
    return 'noise', f'拒绝连续漂移 {jump:+.1f}s（无 tape 复核，共识 {agree}）'


def watch(seconds):
    t0 = time.time()
    # 纪元种子：最后验证值（03:44:13 共识 59 采纳；其后 SE 簇 292-496 与战斗
    # 时间线吻合——03:4x 的多次 /reload 使 01:34:42 原始种子失效）
    EPOCH_SEED = 1796552600.4  # ★2026-12-06 改：71309 新会话，probe 真值实算（wall 1796564804.4 − gt 12204）；旧值 1796413389.8 是 12-05 会话种子
    known = {}            # addr -> (dur, start)
    se_known = {}         # addr -> (dur, end)   （(start,end) 格式帧）
    printed_cand = set()  # 已打印过的学习候选（dur,start）去重
    epochs = [EPOCH_SEED]  # 最近 8 个 GetTime 零点（墙钟）
    baseline_done = False
    gt_latch = 0.0        # gt_now 单调下界（防假纪元把真帧清窗/丢弃）
    dropped = 0
    tail_until = 0.0
    last_full = 0.0       # 上次冷扫（全堆）墙钟
    COLD_COMBAT, COLD_IDLE = 90.0, 300.0   # 冷扫间隔：战斗 90s / 脱战 300s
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
        # ★probe 纪元自愈（2026-12-06）：probe fresh 时无条件以插件侧 GetTime
        #   真值校准 epochs——秒级修复任何历史污染，不依赖采纳门。
        _pe = probe_epoch()
        if _pe is not None and abs(_pe[1] - statistics.median(epochs)) > 0.5:
            epochs.append(_pe[1])
            epochs = epochs[-8:]
        if c:
            tail_until = wall + 30.0
        active = c or wall < tail_until
        epoch = statistics.median(epochs)
        gt_now = wall - epoch
        do_full = (not baseline_done) or (wall - last_full) >= (
            COLD_COMBAT if active else COLD_IDLE)
        if do_full:
            # ── 冷 tier：全堆扫（每 90/300s 一次，占空比 ~13%）────────
            # 宽窗全扫（ds 格式：PBRotate 内部对，复制品≥2）
            hits_all = scan_dbl(gt_lo=0.0, gt_hi=max(gt_now + 60, 70000.0))
            from collections import Counter
            rep = Counter((v[0], v[1]) for v in hits_all.values())
            hits = {a: v for a, v in hits_all.items()
                    if v[1] >= 5 and rep[(v[0], v[1])] >= 2}
            # ★纪元自动锚定：瘟疫 ds 对（duration 指纹，无需纪元）的最新
            #   start ↔ tape 最后一次瘟疫回执墙钟 → epoch = 墙钟 - start。
            #   今晚教训：表噪声「共识跳变」全是误触发——真实纪元从未变过，
            #   锚定只认「账回执 ↔ 同一次施放的内存对」这个硬对应。
            plague = [v[1] for v in hits_all.values()
                      if 23.7 <= v[0] <= 24.6]
            if plague:
                newest = max(plague)
                tw = tape_last_plague_wall()
                if tw:
                    e_new = tw - newest
                    if abs(e_new - epoch) > 5:
                        epochs.append(e_new)
                        epochs = epochs[-8:]
                        epoch = statistics.median(epochs)
                        gt_now = wall - epoch
            # SE 定向扫（duration 过滤在 numpy 内，内循环≈0，全纪元覆盖）
            se_targets = {round(d, 3) for d, _nm in DUR2SPELL}
            se_targets |= {round(d, 3) for d, _nm in load_map()}
            se_hits = scan_se(se_targets, 100.0, 70000.0)
            last_full = wall
        else:
            # ── 热 tier：已知地址 16B 直读（微秒级，零全堆 IO）────────
            # 冷却帧原地更新（addr 跨夜稳定实证）→ 热读即得实时 left；
            # ★advisor 06:17：热读必须复验 duration 指纹（±0.6 覆盖各技能
            #   实测变化带），否则地址释放/复用后可连续 90s 喂假 CD。
            hot_durs = {round(t, 3) for t, _nm in DUR2SPELL}
            hot_durs |= {round(t, 3) for t, _nm in load_map()}
            hits = {}
            for a, (d0, _s0) in list(known.items()):
                raw = ar.rd(a, 16)
                if len(raw) != 16:
                    continue
                d2, s2 = struct.unpack('<2d', raw)
                if 1.2 <= d2 <= 31.5 and 0.0 <= s2 <= 70000.0 \
                        and any(abs(d2 - t) <= 0.6 for t in hot_durs):
                    hits[a] = (round(d2, 3), round(s2, 3))
            se_hits = {}
            for a, (d0, _e0) in list(se_known.items()):
                raw = ar.rd(a, 16)
                if len(raw) != 16:
                    continue
                v1, v2 = struct.unpack('<2d', raw)
                dd = v2 - v1
                if 1.2 <= dd <= 31.5 and 0.0 <= v1 <= 70000.0 \
                        and any(abs(dd - t) <= 0.6 for t in hot_durs):
                    se_hits[a] = (round(dd, 3), round(v2, 3))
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
            plague_newest = newest_plague_start(known)
            verdict, detail = judge_epoch_jump(
                med, cur, agree, tape_last_plague_wall(), plague_newest,
                wall=wall,
                probe_anchor=(_pe[1] if _pe is not None else None))
            if verdict == 'adopt' and agree >= 2:
                epochs = [med]
                print(f'[dbl-watch] 纪元采纳 → {med:.1f}（{detail}）', flush=True)
            elif verdict == 'track':
                epochs.append(med)
                epochs = epochs[-8:]
            elif verdict == 'noise' and agree >= 2:
                print(f'[dbl-watch] 纪元噪声已拦：{detail}', flush=True)
        epoch = statistics.median(epochs)
        gt_now = wall - epoch
        # ── 段2：评估（用裁定后的 gt_now 算 left/门/学习候选）──────────
        hug_ds_start = None       # 本拍内拥抱 ds 帧的施放时刻（SE 影子归 还用）
        for fmt, addr, dur, anchor, is_new in stash:
            if fmt == 'ds':
                left = round(anchor + dur - gt_now, 1)
                cast_t = anchor
            else:
                left = round(anchor - gt_now, 1)     # se: anchor=end
                cast_t = round(anchor - dur, 3)
            if left > dur + 3:                       # 未来 start 噪声
                dropped += 1
                continue
            nm = spell_for(dur, fmt)
            if nm == '星辰碎片' and fmt == 'ds':
                continue   # 双保险：fmt 门已在 spell_for 内生效
            ent = {'dur': dur, 'start': round(cast_t, 3), 'left': left,
                   'ready': (left <= 0), 'addr': addr, 'fmt': fmt,
                   'seen': round(wall, 1)}
            if nm == '拥抱' and fmt == 'ds':
                hug_ds_start = cast_t                # 供 SE 星辰/拥抱 影子归属
            if nm == 'GCD':
                if -0.5 <= left <= 1.6 and (
                        gcd is None or left > (gcd.get('left') or -99)):
                    gcd = ent
            elif nm:
                if nm not in spells or left > (spells[nm].get('left') or -99):
                    spells[nm] = ent
            else:
                # ★发现通道不受纪元毒化：新观测即入桶（left 在坏纪元下无意义）
                if nm is None and fmt == 'se' and hug_ds_start is not None \
                        and 29.0 <= dur <= 31.0 \
                        and abs(cast_t - hug_ds_start) <= 2.5:
                    continue        # 拥抱的按钮帧影子（~30s）归还拥抱
                unknown.append(ent)
                if is_new and fmt == 'se':
                    key = (round(dur, 2), round(cast_t, 1))
                    if key not in printed_cand:
                        printed_cand.add(key)
                        print(f'[learn 候选·SE] dur={dur}s start={ent["start"]} '
                              f'← 刚施放；确认后 learn <技能名> {dur}', flush=True)
        baseline_done = True
        gt_latch = max(gt_latch, gt_now)     # 只升不降：假纪元不得清窗
        if len(known) > 256:
            known = {a: v for a, v in known.items() if v[1] >= gt_latch - 600}
        if len(se_known) > 256:
            se_known = {a: v for a, v in se_known.items() if v[1] >= gt_latch - 600}
        u_se = [e for e in unknown if e.get('fmt') == 'se'][:16]
        u_ds = [e for e in unknown if e.get('fmt') != 'se'][:8]
        write_state({'ts': wall, 'pid': ar.PID, 'combat': c,
                     'epoch': epoch, 'gt_now': round(gt_now, 2),
                     'spells': spells, 'gcd': gcd,
                     'unknown': u_se + u_ds,
                     'pairs': len(hits)})
        if active or not baseline_done:
            print(f"[{time.strftime('%H:%M:%S')}] combat={c} pairs={len(hits)} "
                  f"gt={gt_now:.1f} "
                  f"spells={ {k: v.get('left') for k, v in spells.items()} } "
                  f"gcd={gcd.get('left') if gcd else None} "
                  f"unknown={len(unknown)} drop={dropped}", flush=True)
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
