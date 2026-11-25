# -*- coding: utf-8 -*-
# _exp9_wait_reload.py — 等 /reload：L 换新 + 确认在 CastSpellByID 在场
import ctypes, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
OLD_L = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0
def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None
def find_L():
    for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
        cand = q(BASE + rva)
        if 0x100000000 < cand < 0x800000000000:
            gt = q(cand + 0x90)
            if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
                return cand
    return None
def cast_count(L):
    gt = q(L + 0x90); node = q(gt, 0x28)
    cnt = 0
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != b'CastSpellByID': continue
        if b1(nk + 8) != 6: continue
        cnt += 1
    return cnt
t0 = time.time()
while time.time() - t0 < 180:
    L = find_L()
    if L and L != OLD_L:
        c = cast_count(L)
        if c > 0:
            print(f'[OK] /reload 完成: 新L={L:#x} CastSpellByID×{c} 用时{time.time()-t0:.0f}s')
            # 列关键闭包
            gt = q(L + 0x90); node = q(gt, 0x28)
            for name in (b'strfind', b'strlen', b'GetGameTime'):
                hits = []
                for i in range(1 << 18):
                    nk = node + i * 48
                    kptr = q(nk, 24)
                    if not (0x100000000 < kptr < 0x800000000000): continue
                    if b1(kptr + 0x10) not in (4, 20): continue
                    if rd(kptr + 0x20, 32).split(b'\x00')[0] != name: continue
                    if b1(nk + 8) != 6: continue
                    v = q(nk, 0)
                    if (v, q(v, 0x30)) not in hits:
                        hits.append((v, q(v, 0x30)))
                print(f'{name.decode()}: ' + ', '.join(f'clo={v:#x} cf_rva={cf-BASE:#x}' for v, cf in hits))
            sys.exit(0)
    time.sleep(4)
print('[!] 180s 内未检测到 L 换新（/reload 未执行或失败）')
