# -*- coding: utf-8 -*-
# _scan_svc_71346.py — 71346 StartupService/uncensor 位扫描（2026-12-09）
# 原理：svc_rva 是 .data 里的槽，存 StartupService 对象指针 P；
#   P+0x88 起 16 字节 == "overrideArchive\0"（强锚，唯一性高）；
#   P+0x120 (SVC_VOFF) = 默认值数值字段（和谐态=1）；
#   P+{0x08,0x50,0x118,0x160} = 值字符串指针槽（和谐态指向 '1' 字面量）。
#   uncensor_rva 与 svc_rva 相差 0xB8（ini 4 客户端恒成立）→ 验证 byte==1。
# 只读，不写内存。用法：python _scan_svc_71346.py <pid>
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 26996
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x043A, False, PID)
assert h, 'OpenProcess fail'

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), mods, ctypes.sizeof(mods), ctypes.byref(need), 0x03)
mi = MI()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f'pid={PID} BASE={BASE:#x} SizeOfImage={mi.SizeOfImage:#x}')

def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# .data section
e = struct.unpack('<I', rd(BASE + 0x3C, 4))[0]
pe = rd(BASE + e, 0x400)
nsec = struct.unpack('<H', pe[6:8])[0]
opt = struct.unpack('<H', pe[20:22])[0]
DATA_VA = DATA_SZ = 0
TEXT_VA = TEXT_SZ = 0
for i in range(nsec):
    s = rd(BASE + e + 24 + opt + i * 40, 40)
    name = s[:8].rstrip(b'\x00')
    vsz, vaddr, rsz, raddr = struct.unpack('<IIII', s[8:24])
    if name == b'.data': DATA_SZ, DATA_VA = vsz, vaddr
    if name == b'.text': TEXT_SZ, TEXT_VA = vsz, vaddr
print(f'.text VA={TEXT_VA:#x} VSize={TEXT_SZ:#x}; .data VA={DATA_VA:#x} VSize={DATA_SZ:#x}')

t0 = time.time()
data = rd(BASE + DATA_VA, DATA_SZ)
print(f'.data 读入 {len(data)/2**20:.1f} MB, {time.time()-t0:.1f}s')
assert len(data) == DATA_SZ

NEEDLE = b'overrideArchive\x00'
cands = []
off = 0
while True:
    j = data.find(NEEDLE, off)
    if j < 0:
        break
    cands.append(j)
    off = j + 1
print(f'"overrideArchive" 字符串实例: {len(cands)} 处 (VA: ' + ', '.join(hex(BASE+DATA_VA+c) for c in cands[:10]) + ')')

# 反向：找 .data 中的 8 字节值 == (字符串实例地址 - 0x88) 的对象地址？不——
# svc 槽存的是服务对象 P，P+0x88 是指针槽？不对：pin.cs 读 svc+0x88 的 16 字节直接比对
# "overrideArchive"（ReadBytes(svc+0x88,16)），即名字内联在服务对象偏移 0x88 处。
# 所以：P == 字符串实例地址 - 0x88，且 P 应可被 .data 中某 8 字节槽指向。
svc_objs = [c - 0x88 for c in cands]
print(f'候选服务对象 P (=inst-0x88): {[hex(BASE+DATA_VA+p) for p in svc_objs]}')

good = []
for p in svc_objs:
    pva = BASE + DATA_VA + p
    # SVC_VOFF=0x120 处 u32 默认值
    v120 = struct.unpack('<I', rd(pva + 0x120, 4))[0]
    # 槽位指针
    slot_ptrs = {s: q(pva + s) for s in (0x08, 0x50, 0x118, 0x160)}
    slot_b = {s: (rd(v, 2) if v else b'') for s, v in slot_ptrs.items()}
    print(f'P={pva:#x} +0x120={v120} slots=' +
          ' '.join(f'{s:#x}->{v:#x}({slot_b[s][:1]!r})' for s, v in slot_ptrs.items()))
    if v120 == 1:
        good.append(pva)

# 找 .data 中指向 good P 的 8 字节槽（= svc_rva 候选）
import numpy as np
darr = np.frombuffer(data[:len(data)//8*8], dtype=np.uint64)
for p in good:
    hits = np.nonzero(darr == np.uint64(p))[0]
    for i in hits:
        rva = DATA_VA + 8 * int(i)
        # 验证 uncensor = svc_rva + 0xB8 处 byte == 1（和谐态）
        u_rva = rva + 0xB8
        uva = BASE + u_rva
        ub = rd(uva, 1)
        # 也试 svc_rva - 0xB8 方向
        u_rva2 = rva - 0xB8
        ub2 = rd(BASE + u_rva2, 1)
        print(f'>>> svc_rva 候选 {rva:#x} (P={p:#x})')
        print(f'    uncensor 假设 A: svc+0xB8 = {u_rva:#x} byte={ub.hex() if ub else "?"}')
        print(f'    uncensor 假设 B: svc-0xB8 = {u_rva2:#x} byte={ub2.hex() if ub2 else "?"}')

# sig 参考：71309 sig_rva=0x30E9B3；71346 .text 里 0F 94 C3 的分布（只统计，不定点）
text = rd(BASE + TEXT_VA, min(TEXT_SZ, 0x8000000))
pat = b'\x0f\x94\xc3'
cnt = 0; first = []
o = 0
while True:
    j = text.find(pat, o)
    if j < 0: break
    cnt += 1
    if len(first) < 5: first.append(hex(TEXT_VA + j))
    o = j + 1
print(f'.text 中 0F94C3 出现 {cnt} 次, 前 5 处: {first}（仅参考；pin 将改用 svc 锚判就绪）')
print(f'总耗时 {time.time()-t0:.1f}s')
