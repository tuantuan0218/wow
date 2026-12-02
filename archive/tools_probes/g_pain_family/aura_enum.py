"""目标 debuff 全堆枚举 —— 绕开 PBRotate 回执账，直接读游戏内存的 aura 记录。

为什么需要它：PBRotate 的 dotState 是「回执账」（施法成功才记账），
账与目标身上实际状态会脱节（FAILED 清账 / 归因兜底重写 / 刚换目标账为空）。
本工具直接扫进程堆的 32B aura 记录，不依赖任何插件记账。

用法：
    python tools/aura_enum.py              # 枚举当前所有活 aura 记录
    python tools/aura_enum.py -w 10        # 盯 10 秒，看哪条在变

判据（沿用 aura_reader_v12 的 v12 布局，经 11-28 考古定案）：
    dur      @ record+0x00  (u32, ms)
    end_tick @ record+0x04  (u32, GetTickCount 过期时刻)
    status   @ record+0x08  (u32, ==1 才是真记录)
    serial   @ record+0x0C  (u32, 真记录集群 [2.8M, 4.0M])
    caster   @ record-0x0C  (u32, 施法 spellId)

注意：本工具是**诊断用**，不做白名单过滤（会列出所有未知 id），
      所以输出量大；用它来考古「痛的记录长什么样」。
"""
import argparse
import ctypes
import struct
import sys
import time
from collections import defaultdict

import numpy as np

sys.path.insert(0, r'D:\tdsh\wow\tools')
import aura_reader_v12 as R

k32 = ctypes.WinDLL('kernel32', use_last_error=True)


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


def enum_all(h, now, dur_lo=None, dur_hi=None):
    """扫全堆 → {caster_id: [record...]}。不过滤白名单。"""
    dur_lo = R.DUR_LO if dur_lo is None else dur_lo
    dur_hi = R.DUR_HI if dur_hi is None else dur_hi
    out = defaultdict(list)
    regions = R.regions_all()
    for base, size in regions:
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            buf = ctypes.create_string_buffer(n)
            got = ctypes.c_size_t(0)
            ok = k32.ReadProcessMemory(
                h, ctypes.c_void_p(base + off), buf, n, ctypes.byref(got))
            if not ok and got.value == 0:
                off += n
                continue
            data = buf.raw[:got.value]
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
            m = (dur >= dur_lo) & (dur <= dur_hi)
            m &= (end > now) & (end <= now + dur + R.END_SLACK)
            m &= (st == 1)
            m &= (ser >= R.SERIAL_LO) & (ser <= R.SERIAL_HI)
            for i in np.nonzero(m)[0]:
                dur_va = base + off + int(i) * 4
                cb = ctypes.create_string_buffer(4)
                cgot = ctypes.c_size_t(0)
                if not k32.ReadProcessMemory(
                        h, ctypes.c_void_p(dur_va - 0x0C), cb, 4,
                        ctypes.byref(cgot)) or cgot.value != 4:
                    continue
                caster = struct.unpack('<I', cb.raw)[0]
                out[caster].append({
                    'va': dur_va,
                    'dur_ms': int(dur[i]),
                    'left_s': (int(end[i]) - now) / 1000.0,
                    'serial': int(ser[i]),
                    'status': int(st[i]),
                })
            off += n
    return out


def open_proc():
    pid = wow_pid()
    if not pid:
        return 0, None
    h = k32.OpenProcess(0x0410, False, pid)   # VM_READ | QUERY_INFORMATION
    return pid, (h or None)


def render_table(g, now, sort_by='dur'):
    rows = []
    for caster, recs in g.items():
        known = R.CASTER_NAME.get(caster)
        for r in recs:
            rows.append((caster, known, r))
    if sort_by == 'dur':
        rows.sort(key=lambda x: -x[2]['dur_ms'])
    else:
        rows.sort(key=lambda x: -x[2]['left_s'])
    print(f'{"caster":>10} {"名字":<12} {"dur":>10} {"剩余":>9} {"serial":>9} {"va":>16}')
    print('-' * 74)
    for caster, known, r in rows:
        nm = known or '<<未识别>>'
        print(f'{caster:>10} {nm:<12} {r["dur_ms"]:>10} '
              f'{r["left_s"]:>8.1f}s {r["serial"]:>9} {hex(r["va"]):>16}')
    print(f'\n共 {len(rows)} 条记录，{len(g)} 个不同 caster id')
    return rows


def main():
    ap = argparse.ArgumentParser(description='全堆 aura 记录枚举（诊断/考古）')
    ap.add_argument('-w', '--watch', type=float, default=0,
                    help='盯多少秒（默认单次快照）')
    ap.add_argument('-i', '--interval', type=float, default=2.0,
                    help='盯守采样间隔秒')
    ap.add_argument('--dur-lo', type=int, default=None)
    ap.add_argument('--dur-hi', type=int, default=None)
    args = ap.parse_args()

    pid, h = open_proc()
    if not h:
        print('[FAIL] 打不开 Wow.exe（未运行/权限不足）')
        return 1
    now = k32.GetTickCount()
    print(f'[INFO] Wow pid={pid}  扫描全堆（不过白名单过滤）')

    if args.watch <= 0:
        g = enum_all(h, now, args.dur_lo, args.dur_hi)
        render_table(g, now)
        return 0

    # 盯守模式：跟踪每个 (caster, va) 的剩余变化
    t0 = time.time()
    prev = {}
    while time.time() - t0 < args.watch:
        now = k32.GetTickCount()
        g = enum_all(h, now, args.dur_lo, args.dur_hi)
        cur = {}
        for caster, recs in g.items():
            for r in recs:
                cur[(caster, r['va'])] = r
        t = time.strftime('%H:%M:%S')
        added = set(cur) - set(prev)
        gone = set(prev) - set(cur)
        print(f'\n[{t}] {len(cur)} 条记录'
              f'{"（新增 " + str(len(added)) + "）" if added else ""}'
              f'{"（消失 " + str(len(gone)) + "）" if gone else ""}')
        interesting = []
        for k, r in cur.items():
            caster, va = k
            nm = R.CASTER_NAME.get(caster, '?')
            old = prev.get(k)
            mark = ''
            if old:
                d = r['left_s'] - old['left_s']
                if d > 0.5:
                    mark = f' ↑+{d:.1f}s(重挂)'
            elif k in added:
                mark = ' ★新出现'
            if r['dur_ms'] <= 30000 or caster in (589, 594, 970, 992,
                                                  2944, 19276, 15286, 15290) \
                    or mark:
                interesting.append((caster, nm, r, mark))
        for caster, nm, r, mark in sorted(interesting,
                                          key=lambda x: x[2]['dur_ms']):
            print(f'  {caster:>9} {nm:<12} dur={r["dur_ms"]:>7} '
                  f'剩={r["left_s"]:>6.1f}s{mark}')
        prev = cur
        time.sleep(args.interval)
    return 0


if __name__ == '__main__':
    sys.exit(main())
