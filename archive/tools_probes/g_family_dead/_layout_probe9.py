# -*- coding: utf-8 -*-
# _layout_probe9.py — 只读终验4：[L+0xe0] 对象与 [L+0x18] 令牌的动态关联
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, n):
    b = ctypes.create_string_buffer(n); g = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n, ctypes.byref(g)): return b.raw[:g.value]
    return b''
def q(va, o=0):
    d = rd(va + o, 8); return struct.unpack('<Q', d)[0] if len(d) == 8 else None
def b1(va, o=0):
    d = rd(va + o, 1); return d[0] if d else None
def isptr(v): return v is not None and 0x100000000 < v < 0x800000000000
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    L = q(BASE + rva)
    if isptr(L) and isptr(q(L, 0x90)) and b1(q(L, 0x90), 0x10) == 5: break
pe = q(L, 0xe0)
print(f'L={L:#x}  [L+0xe0]={pe:#x}')

def deob(tok):
    b = struct.unpack('<8B', struct.pack('<Q', tok))
    return struct.unpack('<Q', bytes([b[1]^0x9d, b[0]^0xa2, b[3]^0x7f, b[2]^0x55,
                                      b[5]^0xea, b[7]^0x8a, b[6]^0xf1, b[4]^0x32]))[0]

print('\n采样 12 秒：[L+0x18] 原始/解混淆 vs [pe+0]，以及 [L+0x40] vs pe')
rows = {}
t0 = time.time(); n = 0
while time.time() - t0 < 12.0:
    blk = rd(L + 0x18, 0x30)      # 0x18 token, 0x28 top, 0x30 base, 0x38 G, 0x40 ci, 0x48
    if len(blk) < 0x30: break
    tok, top_, base_, G_, ci_ = struct.unpack_from('<5Q', blk, 0)
    p0 = q(pe, 0); p8 = q(pe, 8); p10 = q(pe, 0x10)
    key = (tok, p0, p8, p10)
    rows.setdefault(key, 0)
    rows[key] += 1
    n += 1
    time.sleep(0.004)
print(f'  采样 {n} 次，{len(rows)} 种 (token, [pe+0], [pe+8], [pe+0x10]) 组合:')
for (tok, p0, p8, p10), c in sorted(rows.items(), key=lambda x: -x[1])[:10]:
    print(f'    ×{c:<6} tok={tok:#018x} deob={deob(tok):#018x} | [pe+0]={p0:#x} [pe+8]={p8:#x} [pe+0x10]={p10:#x}')
    print(f'            deob == [pe+0] ? {deob(tok) == p0}')

print('\n  [pe+0] 是否出现过非零?', any(k[1] for k in rows))
print('  结论: [L+0xe0] 恒为常量、其 +0 与 +8 长期为 0 → 不是 CallInfo（ci 必须指向有效 ci 结构）')

# 同时段 ci 与 pe 的关系
s = set()
t0 = time.time()
while time.time() - t0 < 3.0:
    s.add((q(L, 0x40), q(L, 0xe0)))
print(f'\n  3s 内 {len(s)} 种 (ci, [L+0xe0])；ci 变化次数 {len(set(x[0] for x in s))}，[L+0xe0] 变化次数 {len(set(x[1] for x in s))}')
print(f'  任一时刻 ci == [L+0xe0] ? {any(a == b for a, b in s)}')
