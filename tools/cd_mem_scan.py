# -*- coding: utf-8 -*-
"""cd_mem_scan.py — 战斗中 CD 真值考古扫描器（只读 RPM，零按键，零写内存）。

背景（PBCD_FINDINGS #17/#18）：战斗中段 Lua 三路全 SEC——法术层
GetSpellCooldown st/du 双机密、duration 对象 SEC、槽层 acd actives=0
→ cd_watch 只能诚实降级 999。#23 用户已授权只读进程内存；#24 实锤
aura 记录 end_tick 内存明文（Secret 只遮 addon API 不遮内存）。
本工具目标：定位「法术冷却记录」内存布局，给 cd_watch 战斗中真值。

两个假设：
  H1 冷却记录与 aura 记录共用 v12 timer 池（sid@dur-0x0C, dur, end, st,
     serial）——aura_reader 的 CASTER_NAME 白名单把它们丢掉了，pool 模式
     放开 caster 全报（含未知 caster = 候选冷却记录）。
  H2 冷却记录是独立容器（u32 spellId 邻近 tick/dur 对）→ grep 模式抓
     原始 spellId 命中 + 邻域 u32 上下文，靠战斗差分（出现/消失）定案。

用法：
  python cd_mem_scan.py pool            # 一次全景：v12 池形记录全报
  python cd_mem_scan.py grep            # 一次全景：目标 spellId 原始命中+邻域
  python cd_mem_scan.py watch [秒]      # 差分观察（默认 3600s），jsonl 落盘
                                        # cd_mem_watch.jsonl；战斗中跑是主用法
★纪律：只读（#23 授权范围）；不按键不抢前台；发现期 CPU 有界（秒数封顶）。
"""
import ctypes
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# 复用 aura_reader_v12 的 RPM 原语（模块级只读副作用：find_wow_pid + OpenProcess）
import aura_reader_v12 as ar

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# 法术 id → 名字（滚动目标集：旋转六技能 + 可 OOC 造 CD 的采样技能 + 对照 buff）
TARGETS = {
    1309633: '灭', 19278: '瘟疫', 15286: '拥抱', 10945: '震爆',
    19303: '星辰碎片', 17313: '鞭子',
    589: '痛', 17: '真言术：盾', 586: '渐隐术', 869: '心灵尖啸',
}
KNOWN_AURA_CASTERS = set(ar.CASTER_NAME.keys())

DUR_LO, DUR_HI = 5000, 7200000
END_SLACK = 60000
CTX = 10                      # grep 命中前后各取多少个 u32
POOL_CAP = 80                 # jsonl 单拍 pool/grep 增量条数上限（防垃圾洪泛）
OUT_JSONL = os.path.join(HERE, 'cd_mem_watch.jsonl')
PROBE_STATE = os.path.join(HERE, 'buffprobe_state.json')


def tick_delta(v, now):
    """GetTickCount 32 位环绕安全的差值（毫秒，带符号）。"""
    d = (int(v) - int(now)) & 0xFFFFFFFF
    return d - 0x100000000 if d >= 0x80000000 else d


def combat_flag():
    try:
        with open(PROBE_STATE, encoding='utf-8') as f:
            return bool(json.load(f).get('combat'))
    except Exception:
        return None


def _regions_pass():
    """私有区遍历骨架：拿 (base,off,n,data)。"""
    for base, size in ar.regions_all(private_only=True):
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = ar.rd(base + off, n)
            if data:
                yield base, off, n, data
            off += n


def scan_pool(strict_serial):
    """v12 池形记录（放开 caster 白名单）→ [rec,...]。

    判据（沿 v12 骨架）：dur∈[5s,7200s] 且 end∈(now, now+dur+60s] 且 st==1；
    strict_serial=True 再加 serial∈[2.8M,4.0M]（生产池特征）。
    观察期用 False——冷却记录的 serial 区间未知，先放宽收集。
    """
    now = ar.k32.GetTickCount()
    out = []
    for base, off, _n, data in _regions_pass():
        usable = (len(data) // 4) * 4 - 8
        if usable <= 24:
            continue
        g = np.frombuffer(data[:usable], dtype='<u4').astype(np.int64)
        dur, end, st, ser = g[:-7], g[1:-6], g[2:-5], g[3:-4]
        m = (dur >= DUR_LO) & (dur <= DUR_HI)
        m &= (end > now) & (end <= now + dur + END_SLACK)
        m &= (st == 1)
        if strict_serial:
            m &= (ser >= ar.SERIAL_LO) & (ser <= ar.SERIAL_HI)
        for i in np.nonzero(m)[0]:
            dur_va = base + off + int(i) * 4
            cb = ar.rd(dur_va - 0x0C, 4)
            caster = struct.unpack('<I', cb)[0] if len(cb) == 4 else 0
            out.append({
                'addr': dur_va, 'caster': caster,
                'dur_ms': int(dur[i]), 'end_left_ms': int(end[i]) - now,
                'serial': int(ser[i]),
            })
    return out


def scan_grep():
    """目标 spellId 原始命中 + 邻域 u32 上下文 → [hit,...]"""
    ids = np.array(SCAN_IDS, dtype='<u4')
    out = []
    for base, off, _n, data in _regions_pass():
        usable = (len(data) // 4) * 4
        if usable < 4:
            continue
        a = np.frombuffer(data[:usable], dtype='<u4')
        for i in np.nonzero(np.isin(a, ids))[0]:
            va = base + off + int(i) * 4
            lo, hi = max(0, int(i) - CTX), min(len(a), int(i) + CTX + 1)
            out.append({'addr': va, 'sid': int(a[i]),
                        'ctx': a[lo:hi].astype(np.int64).tolist()})
    return out


def scan_both():
    """单趟合并：pool + grep 共用同一份 RPM 数据（watch 主路径，I/O 减半）。"""
    now = ar.k32.GetTickCount()
    ids = np.array(SCAN_IDS, dtype='<u4')
    pool, hits = [], []
    for base, off, _n, data in _regions_pass():
        usable = (len(data) // 4) * 4
        if usable < 4:
            continue
        a = np.frombuffer(data[:usable], dtype='<u4')
        if usable > 32:
            g = a.astype(np.int64)
            dur, end, st = g[:-7], g[1:-6], g[2:-5]
            m = (dur >= DUR_LO) & (dur <= DUR_HI)
            m &= (end > now) & (end <= now + dur + END_SLACK)
            m &= (st == 1)
            for i in np.nonzero(m)[0]:
                dur_va = base + off + int(i) * 4
                cb = ar.rd(dur_va - 0x0C, 4)
                caster = struct.unpack('<I', cb)[0] if len(cb) == 4 else 0
                pool.append({
                    'addr': dur_va, 'caster': caster,
                    'dur_ms': int(dur[i]), 'end_left_ms': int(end[i]) - now,
                    'serial': int(g[i + 3]),
                })
        for i in np.nonzero(np.isin(a, ids))[0]:
            va = base + off + int(i) * 4
            lo, hi = max(0, int(i) - CTX), min(len(a), int(i) + CTX + 1)
            hits.append({'addr': va, 'sid': int(a[i]),
                         'ctx': a[lo:hi].astype(np.int64).tolist()})
    return pool, hits


def classify_ctx(ctx, now):
    """邻域分类：tick 邻值（带符号 delta 秒）与 dur 邻值下标。"""
    ticks, durs = [], []
    for j, v in enumerate(ctx):
        d = tick_delta(v, now)
        if abs(d) < 7200000:
            ticks.append((j, round(d / 1000.0, 1)))
        if 1000 <= v <= 2400000:
            durs.append((j, v))
    return ticks, durs


def report_pool(recs):
    now = ar.k32.GetTickCount()
    known = [r for r in recs if r['caster'] in KNOWN_AURA_CASTERS]
    unknown = [r for r in recs if r['caster'] not in KNOWN_AURA_CASTERS]
    print(f"pool: {len(recs)} 条（已知buff {len(known)} / 未知caster {len(unknown)}）")
    for r in unknown[:30]:
        nm = TARGETS.get(r['caster'], ar.CASTER_NAME.get(r['caster'], ''))
        print(f"  @0x{r['addr']:X} caster={r['caster']}({nm or '?'}) "
              f"dur={r['dur_ms']}ms left={r['end_left_ms']}ms serial={r['serial']}")
    return known, unknown


def report_grep(hits):
    now = ar.k32.GetTickCount()
    by_sid = {}
    for h in hits:
        by_sid.setdefault(h['sid'], []).append(h)
    print(f"grep: {len(hits)} 命中，分布："
          + ' '.join(f"{TARGETS[s]}={len(v)}" for s, v in sorted(by_sid.items())))
    for sid, v in sorted(by_sid.items()):
        for h in v[:6]:
            ticks, durs = classify_ctx(h['ctx'], now)
            print(f"  {TARGETS[sid]}@0x{h['addr']:X} tick邻值={ticks} dur邻值={durs}")
    return by_sid


def _save(tag, obj):
    p = os.path.join(HERE, f'cd_mem_{tag}_{time.strftime("%H%M%S")}.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    print(f'  → {p}')
    return p


TRACK_SIDS = {1309633, 19278, 15286, 10945, 19303, 17313, 589}
WIN_SRC = {1309633, 19278, 15286, 10945, 19303, 17313, 589, 586, 869}
# ★v3 提速：盾 id=17 是小整数噪声（4344 命中里占 3843），扫描 ids 剔除它，
# per-hit ctx 提取的 Python 循环立减 ~90%（02:3x 掉帧事故主因之一）。
SCAN_IDS = [s for s in TARGETS if s != 17]


def _scan_windowed(hits, regions, pad_mb=8, cap_windows=24):
    """窗口化 grep：已知命中地址 ±pad_mb 合并窗口（快拍用，I/O 约为全堆 1/3）。"""
    ids = np.array(SCAN_IDS, dtype='<u4')
    addrs = sorted({g['addr'] for g in hits if g['sid'] in WIN_SRC})
    if not addrs:
        return []
    pad = pad_mb * 1024 * 1024
    wins = []
    for a in addrs:
        lo, hi = a - pad, a + pad
        if wins and lo <= wins[-1][1]:
            wins[-1] = (wins[-1][0], max(wins[-1][1], hi))
        else:
            wins.append((lo, hi))
    out = []
    for wlo, whi in wins[:cap_windows]:
        for base, size in regions:
            if base > whi or base + size < wlo:
                continue
            lo, hi = max(wlo, base), min(whi, base + size)
            if hi <= lo:
                continue
            data = ar.rd(lo, hi - lo)
            if not data:
                continue
            usable = (len(data) // 4) * 4
            if usable < 4:
                continue
            a = np.frombuffer(data[:usable], dtype='<u4')
            for i in np.nonzero(np.isin(a, ids))[0]:
                va = lo + int(i) * 4
                l2, h2 = max(0, int(i) - CTX), min(len(a), int(i) + CTX + 1)
                out.append({'addr': va, 'sid': int(a[i]),
                            'ctx': a[l2:h2].astype(np.int64).tolist()})
    return out


def watch(seconds):
    """v2 差分观察：窗口快扫 + 每10拍全扫保鲜 + rotation sid 候选字段级自动跟踪。"""
    t0 = time.time()
    prev_pool = {}
    prev_grep = {}
    tracked = {}        # addr -> {sid, first, last, last_ctx}
    regions = []
    last_full_hits = []
    npass = 0
    hb_last = 0.0
    tail_until = 0.0
    print(f'[watch2] {seconds}s 启动 pid={ar.PID}（Ctrl-C 停）', flush=True)
    with open(OUT_JSONL, 'a', encoding='utf-8') as f:
        while time.time() - t0 < seconds:
            t1 = time.time()
            npass += 1
            ok, _sw = ar.ensure_alive()
            if not ok:
                time.sleep(3)
                continue
            tick32 = ar.k32.GetTickCount()
            # ★v3 占空比：OOC 待机只轮询 tracked（≈零负载）；战斗中+30s 尾窗
            # 才窗口快扫；全扫只在 OOC 保鲜（20 拍一次）。02:3x 掉帧事故后定案。
            now_c = combat_flag()
            if now_c:
                tail_until = time.time() + 30.0
            active = now_c or time.time() < tail_until
            do_full = (not last_full_hits) or (npass % 20 == 0 and not active)
            if do_full:
                pool, grep = scan_both()
                last_full_hits = grep
                regions = ar.regions_all(private_only=True)
                mode = 'full'
            elif active or npass % 12 == 0:
                grep = _scan_windowed(last_full_hits, regions)
                pool = []
                mode = 'win'
            else:
                grep, pool, mode = [], [], 'idle'
            pnew = [r for r in pool if r['addr'] not in prev_pool][:POOL_CAP]
            gone_addrs = prev_pool.keys() - {r['addr'] for r in pool}
            pgone = [prev_pool[a] for a in list(gone_addrs)[:POOL_CAP]]
            gnew = [g for g in grep
                    if (g['addr'], g['sid']) not in prev_grep][:POOL_CAP]
            gone_keys = prev_grep.keys() - {(g['addr'], g['sid']) for g in grep}
            ggone = [{'sid': k[1], 'addr': k[0]} for k in list(gone_keys)[:POOL_CAP]]
            wall = time.strftime('%H:%M:%S')
            # 自动跟踪：rotation sid 新命中 → 抓 addr-40 起 24 u32 快照
            # ★v3b：不再截断——全部 rotation 命中进跟踪（Lua 核心区活跃记录
            #   曾被首轮 cap 挤掉，02:41 战斗快照漏轨迹的教训），cap 240 防失控。
            for g in gnew:
                if g['sid'] not in TRACK_SIDS:
                    continue
                if len(tracked) >= 240:
                    break
                data = ar.rd(g['addr'] - 40, 96)
                if len(data) < 96:
                    continue
                vals = np.frombuffer(data[:96], dtype='<u4').astype(np.int64).tolist()
                tracked[g['addr']] = {'sid': g['sid'], 'first': wall,
                                      'last': wall, 'last_ctx': tuple(vals)}
            # 跟踪轮询：字段级差分（哪个字段倒数/施放置位 一目了然）
            trk = []
            for addr in list(tracked.keys()):
                info = tracked[addr]
                data = ar.rd(addr - 40, 96)
                if len(data) < 96 or struct.unpack_from('<I', data, 40)[0] != info['sid']:
                    trk.append({'addr': addr, 'sid': info['sid'], 'ev': 'gone',
                                'first': info['first'], 'last': wall})
                    del tracked[addr]
                    continue
                vals = np.frombuffer(data[:96], dtype='<u4').astype(np.int64).tolist()
                if tuple(vals) != info['last_ctx']:
                    diff = [{'i': j, 'old': info['last_ctx'][j], 'new': vals[j]}
                            for j in range(24) if vals[j] != info['last_ctx'][j]]
                    trk.append({'addr': addr, 'sid': info['sid'], 'ev': 'chg',
                                'first': info['first'], 'wall': wall, 'diff': diff})
                    info['last_ctx'] = tuple(vals)
                info['last'] = wall
            if trk:
                f.write(json.dumps({'wall': wall, 'tick32': tick32, 'pid': ar.PID,
                                    'combat': now_c, 'trk': trk},
                                   ensure_ascii=False) + '\n')
                f.flush()
                for e in trk[:12]:
                    print(f"    [trk] {TARGETS.get(e['sid'], e['sid'])}"
                          f"@0x{e['addr']:X} {e['ev']}", flush=True)
            if pnew or pgone or gnew or ggone or time.time() - hb_last > 30:
                hb_last = time.time()
                rec = {'wall': wall, 'tick32': tick32, 'mode': mode,
                       'combat': now_c, 'pid': ar.PID,
                       'pool_n': len(pool), 'grep_n': len(grep),
                       'pool_new': pnew, 'pool_gone': pgone,
                       'grep_new': gnew, 'grep_gone': ggone,
                       'tracked': list(tracked.keys())}
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
                unk = [r for r in pnew if r['caster'] not in KNOWN_AURA_CASTERS]
                print(f"[{rec['wall']}][{mode}] combat={now_c} pool={len(pool)} "
                      f"grep={len(grep)} trk={len(tracked)} | +pool={len(pnew)}(未知{len(unk)}) "
                      f"-pool={len(pgone)} +grep={len(gnew)} -grep={len(ggone)}",
                      flush=True)
                for g in gnew[:20]:
                    ticks, durs = classify_ctx(g['ctx'], tick32)
                    print(f"    +grep {TARGETS.get(g['sid'], g['sid'])}"
                          f"@0x{g['addr']:X} tick={ticks} dur={durs}", flush=True)
            prev_pool = {r['addr']: r for r in pool}
            prev_grep = {(g['addr'], g['sid']): tuple(g['ctx']) for g in grep}
            time.sleep(max(0.5, 2.0 - (time.time() - t1)))
    print('[watch2] 结束', flush=True)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'pool'
    if not ar.h:
        ar.reopen()
    if not ar.h:
        print('no game')
        return 1
    if cmd == 'pool':
        recs = scan_pool(strict_serial=False)
        report_pool(recs)
        _save('pool', {'ts': time.time(), 'pid': ar.PID, 'records': recs})
    elif cmd == 'grep':
        hits = scan_grep()
        report_grep(hits)
        _save('grep', {'ts': time.time(), 'pid': ar.PID, 'hits': hits})
    elif cmd == 'watch':
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 3600.0
        watch(secs)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
