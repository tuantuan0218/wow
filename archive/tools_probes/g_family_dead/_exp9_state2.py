# -*- coding: utf-8 -*-
# _exp9_state2.py — registry 表走查 + VM 活跃度
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0
def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
L = None
for rva in L_ANCHOR_RVAS:
    cand = q(BASE + rva)
    if 0x100000000 < cand < 0x800000000000:
        gt = q(cand + 0x90)
        if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
            L = cand; break
print(f'BASE={BASE:#x} L={L:#x}')
G = q(L + 0x38)
registry = q(G + 0xb8)
arr = q(registry + 0x20)
print(f'G={G:#x} registry={registry:#x} arr={arr:#x}')
tables = []
for idx in (1, 2):
    t = q(arr + idx * 24)
    ok = 0x100000000 < t < 0x800000000000 and b1(t + 0x10) == 5
    print(f'registry[{idx}] = {t:#x} (tt={b1(t + 0x10) if ok else b1(t + 0x10)})')
    if ok: tables.append((f'registry[{idx}]', t))
tables.append(('l_gt', q(L + 0x90)))

def walk(tbl, name):
    node = q(tbl, 0x28)
    res = []
    for i in range(1 << 19):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != name: continue
        if b1(nk + 8) != 6: continue
        v = q(nk, 0)
        res.append((v, q(v, 0x30)))
    return res

for nm in (b'CastSpellByID', b'GetGameTime', b'strfind', b'FlashTapDriverDB'):
    for tname, tbl in tables:
        got = walk(tbl, nm)
        if got:
            s = ', '.join(f'clo={v:#x} cf_rva={c - BASE:#x}' for v, c in got)
            print(f'{nm.decode()} @ {tname} ×{len(got)}: {s}')

# VM 活跃度：3 秒采样 top/ci 变化
snap = []
for _ in range(6):
    snap.append((q(L + 0x28), q(L + 0x40), q(L + 0x30)))
    time.sleep(0.5)
changed = len(set(snap))
print(f'VM 活跃度采样(3s): {changed}/6 变化  last(top,ci,base)={snap[-1][0]:#x},{snap[-1][1]:#x},{snap[-1][2]:#x}')
