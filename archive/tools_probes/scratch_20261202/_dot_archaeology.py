# -*- coding: utf-8 -*-
# _dot_archaeology.py — DoT 考古临时脚本
# 目的：全堆扫所有符合 v12 布局的候选记录，**不按已知 caster 白名单过滤**，
#       输出 caster_id / dur_ms / end_left_ms / serial / 状态位，并按 caster 聚类。
# 两轮扫描间隔 ~4s 对比 end_tick 是否递减 → 判活。
#
# v12 布局（相对 dur 字段）：
#   dur-0x0C : 施法 spellId
#   dur-0x08 : 未知
#   dur+0x00 : dur_ms
#   dur+0x04 : end_tick (GetTickCount 32 位)
#   dur+0x08 : 状态位（真记录 == 1）
#   dur+0x0C : serial（真记录集群 [2.8M, 4.0M]）
import ctypes, ctypes.wintypes as wt, struct, time, collections, sys
import numpy as np

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('PartitionId', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]

def find_wow_pid():
    TH32CS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD),
                    ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wt.DWORD),
                    ('cntThreads', wt.DWORD), ('th32ParentProcessID', wt.DWORD),
                    ('pcPriClassBase', ctypes.c_long), ('dwFlags', wt.DWORD),
                    ('szExeFile', ctypes.c_char * 260)]
    snap = k32.CreateToolhelp32Snapshot(TH32CS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k32.CloseHandle(snap)
            return pe.th32ProcessID
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return 0

PID = find_wow_pid()
if not PID:
    print('no wow'); sys.exit(1)
h = k32.OpenProcess(0x0410, False, PID)
print(f'pid={PID} h={h}', flush=True)

def regions_all():
    rs = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            rs.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return rs

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

SERIAL_LO, SERIAL_HI = 2_800_000, 4_000_000
DUR_LO, DUR_HI = 5000, 7200000
END_SLACK = 60000

def scan_all():
    """返回所有候选：[(caster_id, dur, end_tick, status, serial, addr)]"""
    now = k32.GetTickCount()
    out = []
    regions = regions_all()
    t0 = time.time()
    for base, size in regions:
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd(base + off, n)
            if not data:
                off += n
                continue
            usable = (len(data) // 4) * 4 - 8
            if usable <= 24:
                off += n
                continue
            arr = np.frombuffer(data[:usable], dtype='<u4')
            g = arr.astype(np.int64)
            dur = g[:-7]; end = g[1:-6]; st = g[2:-5]; ser = g[3:-4]
            m = (dur >= DUR_LO) & (dur <= DUR_HI)
            m &= (end > now) & (end <= now + dur + END_SLACK)
            m &= (st == 1)
            m &= (ser >= SERIAL_LO) & (ser <= SERIAL_HI)
            idx = np.nonzero(m)[0]
            if len(idx) == 0:
                off += n
                continue
            # 批量读 caster_id（dur-0x0C）
            for i in idx:
                dur_va = base + off + int(i) * 4
                cb = rd(dur_va - 0x0C, 4)
                if len(cb) != 4:
                    continue
                caster = struct.unpack('<I', cb)[0]
                out.append((caster, int(dur[i]), int(end[i]), int(st[i]),
                            int(ser[i]), dur_va))
            off += n
    print(f'scan done {time.time()-t0:.1f}s, {len(out)} candidates', flush=True)
    return out

def summarize(recs, now):
    by_caster = collections.defaultdict(list)
    for caster, dur, end, st, ser, va in recs:
        by_caster[caster].append((dur, end - now, ser, va))
    print(f'\n=== 共 {len(by_caster)} 个不同 caster id ===', flush=True)
    for caster in sorted(by_caster, key=lambda c: -len(by_caster[c])):
        lst = by_caster[caster]
        durs = collections.Counter(x[0] for x in lst)
        lefts = [x[1] for x in lst]
        sers = [x[2] for x in lst]
        print(f'\ncaster={caster}  条数={len(lst)}  dur分布={dict(durs)}')
        print(f'  剩余ms: min={min(lefts)} max={max(lefts)}')
        print(f'  serial: {min(sers)}..{max(sers)}')
        # 最多展示 6 条
        for dur, left, ser, va in lst[:6]:
            print(f'    dur={dur} left={left} ser={ser} va={hex(va)}')

def main():
    r1 = scan_all()
    now1 = k32.GetTickCount()
    summarize(r1, now1)
    print('\n\n======= 4s 后二次扫描（判活：end_tick 递减）=======', flush=True)
    time.sleep(4)
    r2 = scan_all()
    now2 = k32.GetTickCount()
    # 按 (caster, va) 匹配，对比 end_tick 差值
    m1 = {(c, va): (dur, end, ser) for c, dur, end, st, ser, va in r1}
    print('\n=== 存活判定（end_tick 应递减 ~4000ms）===', flush=True)
    alive = collections.Counter()
    for c, dur, end, st, ser, va in r2:
        key = (c, va)
        if key in m1:
            d = m1[key][1] - end
            alive[c] += 1
            if c not in (1006, 14818, 2791, 21562, 11334, 15473):
                print(f'  caster={c} va={hex(va)} dur={dur} end_dec={d}ms ser={ser}')
    print('\n现场对照：已知 buff caster=', alive)

if __name__ == '__main__':
    main()
