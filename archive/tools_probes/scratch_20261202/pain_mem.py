"""痛在不在 —— 差分法（不要秒数，只要布尔）。

原理：不猜记录的字段语义，改用差分。
  ① 目标身上【没有】痛时扫一遍 → 记录集合 A（存地址指纹）
  ② 给目标挂上痛后再扫一遍 → 集合 B
  ③ B - A = 痛带来的新记录 → 这就是痛的记录特征
  ④ 之后只要在集合里看到这个特征 = 痛在身

判据全部放宽（不再用 serial/status 白名单，那是玩家 buff 考古出来的，
目标 debuff 可能不同容器/不同序列池）。只用最基本的形状：
  dur ∈ [3s, 40s]  且  end 是未来时间  且  剩余 <= 时长

用法：
    # 第一步：目标没挂痛时，采集基线
    python tools/pain_mem.py base

    # 第二步：挂上痛后，采集对比 → 自动输出痛的特征
    python tools/pain_mem.py diff

    # 第三步：之后随时查在不在
    python tools/pain_mem.py check
"""
import argparse
import ctypes
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, '.pain_mem_base.json')
k32 = ctypes.WinDLL('kernel32', use_last_error=True)

DUR_LO, DUR_HI = 3000, 40000     # 只关心 3-40 秒的短时记录
END_SLACK = 60000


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


def regions(h):
    """私有可写区（跳过 <64KB 的小块，减少无谓开销）。"""
    class MBI(ctypes.Structure):
        _fields_ = [('BaseAddress', ctypes.c_void_p),
                    ('AllocationBase', ctypes.c_void_p),
                    ('AllocationProtect', ctypes.c_ulong),
                    ('RegionSize', ctypes.c_size_t),
                    ('State', ctypes.c_ulong),
                    ('Protect', ctypes.c_ulong),
                    ('Type', ctypes.c_ulong)]
    out = []
    addr = 0
    while addr < 0x7fffffffffff:
        mbi = MBI()
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr),
                                  ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xCC):
            if mbi.RegionSize >= 65536:
                out.append((mbi.BaseAddress or 0, mbi.RegionSize))
        addr = (mbi.BaseAddress or 0) + mbi.RegionSize
    return out


def rd(h, va, n):
    b = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n,
                               ctypes.byref(got))
    if not ok and got.value == 0:
        return b''
    return b.raw[:got.value]


def scan(h):
    """→ [(addr, dur_ms, left_ms)]，极简形状过滤，不做 serial/status 白名单。"""
    now = k32.GetTickCount()
    hits = []
    for base, size in regions(h):
        off = 0
        while off < size:
            n = min(4 * 1024 * 1024, size - off)
            data = rd(h, base + off, n)
            if not data:
                off += n
                continue
            usable = (len(data) // 4) * 4 - 4
            if usable <= 8:
                off += n
                continue
            arr = np.frombuffer(data[:usable], dtype='<u4')
            g = arr.astype(np.int64)
            # 只看 dur 与 end 两个相邻字段（不假设后续布局）
            dur = g[:-1]
            end = g[1:]
            m = (dur >= DUR_LO) & (dur <= DUR_HI)
            m &= (end > now) & (end <= now + dur + END_SLACK)
            for i in np.nonzero(m)[0]:
                va = base + off + int(i) * 4
                hits.append((va, int(dur[i]), int(end[i]) - now))
            off += n
    return hits


def key_of(addr, dur):
    """指纹：地址量化到 4KB 页 + dur。地址每次重登会变，但同一会话内稳定。"""
    return f'{(addr >> 12)}:{(addr & 0xFFF) // 4}:{dur}'


def main():
    ap = argparse.ArgumentParser(description='痛在不在（差分法，纯内存）')
    ap.add_argument('mode', choices=['base', 'diff', 'check'])
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        print('[FAIL] OpenProcess 失败')
        return 1

    t0 = time.time()
    hits = scan(h)
    el = time.time() - t0
    cur = {}
    for va, dur, left in hits:
        cur[key_of(va, dur)] = {'va': va, 'dur': dur, 'left': left}
    print(f'[扫描 {el:.1f}s] 命中 {len(cur)} 条 3-40 秒短时记录 '
          f'（{len(hits)} 个位置）')

    if args.mode == 'base':
        with open(STORE, 'w', encoding='utf-8') as f:
            json.dump({'keys': list(cur), 'ts': time.time()}, f)
        print(f'[基线已存] {len(cur)} 条 → {STORE}')
        print('下一步：给目标挂上痛，然后跑 `pain_mem.py diff`')
        return 0

    if args.mode == 'diff':
        try:
            with open(STORE, encoding='utf-8') as f:
                old = set(json.load(f)['keys'])
        except (OSError, ValueError, KeyError):
            print('[FAIL] 无基线，先跑 `pain_mem.py base`（目标身上没痛时）')
            return 1
        new = set(cur) - old
        print(f'\n[差分] 新增 {len(new)} 条（挂痛后多出来的）')
        if not new:
            print('  ⚠ 无新增——可能：① 基线时痛已在身 ② 扫描范围漏了'
                  ' ③ 痛的记录不满足 dur 3-40s 形状')
            return 2
        # 找 dur 最接近 23s / 18s（痛实测时长）的
        cand = [(k, cur[k]) for k in new]
        cand.sort(key=lambda x: abs(x[1]['dur'] - 23000))
        print('  最可能是痛的记录：')
        for k, v in cand[:6]:
            print(f'    dur={v["dur"]:>6} 剩={v["left"]/1000:>5.1f}s  '
                  f'va={hex(v["va"])}')
        best = cand[0][1]
        with open(STORE, 'w', encoding='utf-8') as f:
            json.dump({'pain_dur': best['dur'],
                       'pain_va': best['va'],
                       'ts': time.time()}, f)
        print(f'\n[已学习] 痛特征: dur={best["dur"]} va={hex(best["va"])}')
        print('之后用 `pain_mem.py check` 查在不在')
        return 0

    # check
    try:
        with open(STORE, encoding='utf-8') as f:
            m = json.load(f)
        pdur = m.get('pain_dur')
    except (OSError, ValueError, KeyError):
        print('[FAIL] 还没学习痛特征，先 base → diff')
        return 1
    if pdur is None:
        print('[FAIL] 基线文件里没有 pain_dur（diff 尚未成功）')
        return 1
    hit = [v for k, v in cur.items() if abs(v['dur'] - pdur) <= 3000]
    print(f'\n[判定] 以 dur≈{pdur}ms 为痛特征，命中 {len(hit)} 条')
    if hit:
        best = max(hit, key=lambda v: v['left'])
        print(f'  ✓ 痛在身  （剩 {best["left"]/1000:.1f}s）')
        return 0
    print('  ✗ 痛不在身')
    return 2


if __name__ == '__main__':
    sys.exit(main())
