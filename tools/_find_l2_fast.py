# -*- coding: utf-8 -*-
# _find_l2_fast.py <pid> — L 锚派生（2026-12-06；★2026-12-09 适配 71346：
# .data 范围不再硬编码 71309，改从目标进程 PE 头自动解析 .data section VA/VSize）
# 口径对齐旧 find_l2.py：region=全部 committed 可读（Protect 0x04/0x08/0x40，不限 Type/大小）
# 策略：全部驻留（38GB 空闲足够），tt=8 候选窗口落盘 npz 供离线迭代；
#       PBRDotSecs/BPState 字符串实例 → 头部 dump（实测 71309 tt/头布局）→
#       对 hit−{0x10,0x18,0x20,0x28} 做指针 np.isin 单遍扫
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else r'D:\tdsh\wow\tools\l2_fast_71309.json'
NPZ = OUT.replace('.json', '_cands.npz')
t0 = time.time()
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x043A, False, PID)
assert h, 'OpenProcess fail'

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), mods, ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f'pid={PID} BASE={BASE:#x}', flush=True)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# ---- 1) 收集全部可读区（旧 find_l2 口径）----
chunks = []   # (base, np.uint64 arr)
addr = 0
mbi = MBI()
while addr < 0x7FFFFFFEFFFF:
    if k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)) == 0:
        break
    rsz = int(mbi.RegionSize)
    base_ = int(mbi.BaseAddress or 0)
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x04, 0x08, 0x40) and base_ != BASE:
        raw = rd(base_, rsz)
        if len(raw) == rsz:
            chunks.append((base_, np.frombuffer(raw, dtype=np.uint64)))
    addr = base_ + rsz
    if addr <= base_:
        break
tot = sum(a.nbytes for _, a in chunks)
print(f'可读区块 {len(chunks)} 个，总量 {tot/2**30:.2f} GB，采集 {time.time()-t0:.0f}s', flush=True)

# ---- 2) tt=8 候选窗口落盘（离线迭代用）+ 逐级计数 ----
wins = []
stage = {'tt8': 0, 'ptr4': 0, 'tb': 0}
for ci_, (base_, arr) in enumerate(chunks):
    k3 = np.nonzero((arr & np.uint64(0xFF)) == np.uint64(8))[0]
    stage['tt8'] += len(k3)
    k3 = k3[(k3 >= 2) & (k3 + 6 < arr.shape[0])]
    if not len(k3):
        continue
    w = np.stack([arr[k3-2], arr[k3-1], arr[k3], arr[k3+1], arr[k3+2],
                  arr[k3+3], arr[k3+4], arr[k3+5], arr[k3+6]], axis=1).astype(np.uint64)
    wins.append(w)
if wins:
    W = np.concatenate(wins)
    np.savez_compressed(NPZ, W=W)
    print(f'候选窗口 {W.shape[0]} → {NPZ}', flush=True)
    # 离线过滤：窗口列 = [k-2, k-1, tt槽(k), k+1, k+2, top(k+3), bs(k+4), g(k+5), ci(k+6)]
    top, bs, g, ci = W[:, 5], W[:, 6], W[:, 7], W[:, 8]
    m1 = ((top > 0x10000) & (top < 0x800000000000) & (bs > 0x10000) & (bs < 0x800000000000)
          & (g > 0x10000) & (g < 0x800000000000) & (ci > 0x10000) & (ci < 0x800000000000))
    stage['ptr4'] = int(m1.sum())
    m2 = m1 & (bs <= top) & ((top - bs) < np.uint64(0x400000))
    stage['tb'] = int(m2.sum())
    surv_idx = np.nonzero(m2)[0]
    print(f"逐级: tt8={stage['tt8']} 指针4={stage['ptr4']} top/base={stage['tb']}", flush=True)
    # 地址重算：按 chunk 重扫（快，只需 nonzero）
    survivors = []
    for base_, arr in chunks:
        k3 = np.nonzero((arr & np.uint64(0xFF)) == np.uint64(8))[0]
        k3 = k3[(k3 >= 2) & (k3 + 6 < arr.shape[0])]
        for k in k3:
            k = int(k)
            top, bs, g = arr[k+3], arr[k+4], arr[k+5]
            ci = arr[k+6]
            if not ((0x10000 < top < 0x800000000000) and (0x10000 < bs < 0x800000000000)
                    and (0x10000 < g < 0x800000000000) and (0x10000 < ci < 0x800000000000)):
                continue
            if not (bs <= top and (top - bs) < np.uint64(0x400000)):
                continue
            survivors.append((base_ + 8*k - 0x10, int(g)))
else:
    survivors = []
    print('无 tt=8 候选', flush=True)
print(f'结构幸存 {len(survivors)}', flush=True)

# ---- 3) mainthread 交叉 ----
results = []
for la, g in survivors:
    if q(g + 0xD0) == la:
        results.append({'L': hex(la), 'g': hex(g)})
        print(f'  交叉命中 L={la:#x} g={g:#x}', flush=True)
print(f'mainthread 交叉: {len(results)}', flush=True)

# ---- 4) .data 裸扫（★71346：自动解析 .data section，不再硬编码 71309 范围）----
gset = {int(g) for _, g in survivors}
lset = {la for la, _ in survivors}
_e = struct.unpack('<I', rd(BASE + 0x3C, 4))[0]
_pe = rd(BASE + _e, 0x400)
_nsec = struct.unpack('<H', _pe[6:8])[0]
_opt = struct.unpack('<H', _pe[20:22])[0]
DATA_VA = DATA_SZ = 0
for _i in range(_nsec):
    _s = rd(BASE + _e + 24 + _opt + _i*40, 40)
    if _s[:8].rstrip(b'\x00') == b'.data':   # ★bugfix：原 _s[:6]==b'.data\x00\x00' 6v7 永不相等
        DATA_SZ, DATA_VA = struct.unpack('<II', _s[8:16])
        break
print(f'.data VA={DATA_VA:#x} VSize={DATA_SZ:#x}', flush=True)
data_raw = rd(BASE + DATA_VA, DATA_SZ) if DATA_VA else b''
slots = []
if data_raw:
    darr = np.frombuffer(data_raw[:len(data_raw)//8*8], dtype=np.uint64)
    for name, vals in (('g', gset), ('L', lset)):
        for v in vals:
            for i in np.nonzero(darr == np.uint64(v))[0]:
                slots.append({'rva': hex(DATA_VA + 8*int(i)), 'points_to': name, 'value': hex(v)})
print(f'.data 稳定槽: {len(slots)}', flush=True)

# ---- 5) 字符串锚：PBRDotSecs / BPState 实例 + 头部 dump + 指针回查 ----
NEEDLES = [b'PBRDotSecs', b'BPState']
insts = []   # (va, needle)
for base_, arr in chunks:
    raw = arr.tobytes()
    for nd in NEEDLES:
        off = 0
        while True:
            j = raw.find(nd, off)
            if j < 0:
                break
            insts.append((base_ + j, nd.decode()))
            off = j + 1
print(f'字符串实例: {[(hex(a), n) for a, n in insts]}', flush=True)
heads = []
for va, nd in insts:
    head = rd(va - 0x20, 0x20)
    heads.append({'va': hex(va), 'needle': nd, 'head_hex': head.hex()})
# 指针回查：候选 TString 对象头 = hit − {0x10,0x18,0x20,0x28}（+hit 本身）
ptrset = set()
for va, _ in insts:
    for d in (0, 0x10, 0x18, 0x20, 0x28):
        ptrset.add(va - d)
ptr_arr = np.array(sorted(ptrset), dtype=np.uint64)
ptr_hits = []
for base_, arr in chunks:
    mask = np.isin(arr, ptr_arr)
    for i in np.nonzero(mask)[0]:
        ptr_hits.append({'ptr_at': hex(base_ + 8*int(i)), 'points_to': hex(int(arr[i]))})
print(f'指针回查命中 {len(ptr_hits)}', flush=True)

out = {'pid': PID, 'base': hex(BASE), 'stage': stage,
       'mainthread_cross': results, 'data_slots': slots,
       'string_heads': heads, 'ptr_hits': ptr_hits[:300]}
json.dump(out, open(OUT, 'w'), indent=1)
print(f'WROTE {OUT}  总耗时 {time.time()-t0:.0f}s', flush=True)
