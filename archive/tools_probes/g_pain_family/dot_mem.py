"""目标 DoT 内存判定（纯内存，不依赖插件、不需 reload）。

路线：直接扫游戏进程堆的 32B aura 记录，找「剩余 < 时长」且时长匹配 DoT 的记录。
关键判据（2026-12-01 实测校准）：
  · 真实 debuff 记录必须 left < dur（剩余小于总时长）——玩家 buff 池里
    会出现 left > dur 的假匹配（结构错位/复本），必须排除。
  · DoT 时长：痛 18-23s / 瘟疫 24s / 拥抱 15-30s（实测区间，非理论值）。
  · caster id 记录在 dur-0x0C；未知 id 也保留（本服 id 体系待考古）。

用法：
    python tools/dot_mem.py            # 单次判定
    python tools/dot_mem.py -w 30      # 盯 30 秒

性能：全堆扫约 50s/次（太重）。首次定位成功后缓存热点窗口，
      后续只扫缓存区（秒级）。缓存失效（结果为空）自动回退全堆扫。
"""
import argparse
import ctypes
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aura_reader_v12 as R

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
CACHE = os.path.join(HERE, '.dot_mem_cache.json')

# DoT 三族：名字 + 实测时长区间（毫秒）
DOTS = [
    (589, '暗言术：痛', 18000, 30000),
    (2944, '噬灵瘟疫', 20000, 28000),
    (15286, '吸血鬼拥抱', 15000, 32000),
]
# 已知 rank id 族（PBRotate DOTS 表 + 本服实测补录）
RANK_HINT = {
    589: 589, 594: 589, 970: 589, 992: 589, 10892: 589,   # 10892 实测 dur=24000
    2944: 2944, 19276: 2944, 19277: 2944, 19278: 2944,    # 19278 实测 dur=24000
    15286: 15286, 15290: 15286,
}


def wow_pid():
    try:
        import psutil
    except ImportError:
        return 0
    for p in psutil.process_iter(['name']):
        try:
            if (p.info['name'] or '').lower() == 'wow.exe':
                return p.pid
        except Exception:
            continue
    return 0


def rd_into(h, va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size,
                               ctypes.byref(got))
    if not ok and got.value == 0:
        return b''
    return buf.raw[:got.value]


def scan(h, regions, now):
    """扫给定区域 → 记录列表。判据：left < dur（真 debuff）+ dur 落在 DoT 区间。"""
    out = []
    for base, size in regions:
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd_into(h, base + off, n)
            if not data:
                off += n
                continue
            usable = (len(data) // 4) * 4 - 8
            if usable <= 24:
                off += n
                continue
            arr = np.frombuffer(data[:usable], dtype='<u4')
            g = arr.astype(np.int64)
            dur = g[:-7]
            end = g[1:-6]
            st = g[2:-5]
            ser = g[3:-4]
            # 基础形状：dur 在 5-35s、end 在未来、状态位 1、serial 集群
            m = (dur >= 5000) & (dur <= 35000)
            m &= (end > now) & (end <= now + dur + R.END_SLACK)
            m &= (st == 1)
            m &= (ser >= R.SERIAL_LO) & (ser <= R.SERIAL_HI)
            for i in np.nonzero(m)[0]:
                dur_ms = int(dur[i])
                left_ms = int(end[i]) - now
                # ★核心判据：剩余必须小于时长（否则是别处的假匹配）
                if left_ms > dur_ms:
                    continue
                dur_va = base + off + int(i) * 4
                cb = rd_into(h, dur_va - 0x0C, 4)
                if len(cb) != 4:
                    continue
                caster = struct.unpack('<I', cb)[0]
                if caster > 100_000_000:      # 浮点垃圾
                    continue
                out.append({'caster': caster, 'dur_ms': dur_ms,
                            'left_s': left_ms / 1000.0,
                            'va': dur_va, 'serial': int(ser[i])})
            off += n
    return out


def classify(recs):
    """记录 → {base_id: [rec,...]}，按 DoT 时长区间归类。"""
    got = {}
    for r in recs:
        for base, name, lo, hi in DOTS:
            # 时长必须落在该 DoT 的实测区间
            if not (lo <= r['dur_ms'] <= hi):
                continue
            # rank 提示优先（同族 id 直接归）
            hint = RANK_HINT.get(r['caster'])
            if hint is not None and hint != base:
                continue          # 明确属于别的族，跳过
            got.setdefault(base, []).append(r)
    return got


def regions_for_scan(h):
    """优先用缓存热点窗口（秒级），无缓存/失效则全堆。"""
    try:
        with open(CACHE, encoding='utf-8') as f:
            c = json.load(f)
        ws = [(int(x['lo']), int(x['hi'] - x['lo'])) for x in c.get('wins', [])]
        if ws:
            return ws, True
    except (OSError, ValueError, KeyError):
        pass
    return R.regions_all(), False


def save_cache(recs):
    if not recs:
        return
    # 按地址聚成 2MB 窗口，最多留 8 个
    vas = sorted(r['va'] for r in recs)
    wins = []
    for va in vas:
        if wins and va - wins[-1]['hi'] < 2 * 1024 * 1024:
            wins[-1]['hi'] = va + 0x1000
        else:
            wins.append({'lo': va - 0x10000, 'hi': va + 0x10000})
    try:
        with open(CACHE, 'w', encoding='utf-8') as f:
            json.dump({'wins': wins[:8], 'ts': time.time()}, f)
    except OSError:
        pass


def judge(h, verbose=True):
    now = k32.GetTickCount()
    regions, cached = regions_for_scan(h)
    t0 = time.time()
    recs = scan(h, regions, now)
    el = time.time() - t0
    if not recs and cached:
        # 缓存失效 → 回退全堆扫
        if verbose:
            print(f'  （缓存窗口空，回退全堆扫…）')
        recs = scan(h, R.regions_all(), now)
        el = time.time() - t0
    else:
        save_cache(recs)
    got = classify(recs)
    if verbose:
        print(f'  [扫描 {el:.1f}s, {"热窗口" if cached else "全堆"}, '
              f'原始候选 {len(recs)} 条]')
    return got, recs


def render(got):
    print('  ── 目标 DoT（内存真值，纯堆扫描）──')
    any_ = False
    for base, name, lo, hi in DOTS:
        rs = got.get(base, [])
        if rs:
            any_ = True
            best = max(rs, key=lambda r: r['left_s'])
            print(f'  ✓ {name:<10} 在身，剩 {best["left_s"]:5.1f}s '
                  f'(dur={best["dur_ms"]} caster={best["caster"]})')
        else:
            print(f'  ✗ {name:<10} 未找到')
    if not any_:
        print('  （三条全未找到——目标身上可能确实没有 DoT，'
              '或记录不在当前扫描范围）')
    return any_


def main():
    ap = argparse.ArgumentParser(description='目标 DoT 内存判定')
    ap.add_argument('-w', '--watch', type=float, default=0)
    ap.add_argument('-i', '--interval', type=float, default=3.0)
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        print('[FAIL] OpenProcess 失败')
        return 1
    print(f'[INFO] Wow pid={pid}  纯内存通道（无插件依赖）')

    if args.watch <= 0:
        got, _ = judge(h)
        ok = render(got)
        return 0 if ok else 2

    t0 = time.time()
    hits = 0
    n = 0
    while time.time() - t0 < args.watch:
        n += 1
        print(f'\n[{time.strftime("%H:%M:%S")}] 第 {n} 次')
        got, _ = judge(h)
        if render(got):
            hits += 1
        time.sleep(args.interval)
    print(f'\n[汇总] {n} 次采样，{hits} 次找到 DoT')
    return 0


if __name__ == '__main__':
    sys.exit(main())
