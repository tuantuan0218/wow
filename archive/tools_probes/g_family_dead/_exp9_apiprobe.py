# -*- coding: utf-8 -*-
# _exp9_apiprobe.py — 查 gt/registry 里候选 API 是否在场（只读，零副作用）
# 用法: python _exp9_apiprobe.py <pid> [name1 name2 ...]
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
NAMES = [n.encode() for n in sys.argv[2:]] or [
    b'UnitAffectingCombat', b'UnitExists', b'UnitIsDead', b'UnitIsDeadOrGhost',
    b'UnitCanAttack', b'UnitIsPlayer', b'UnitName', b'UnitClass',
    b'GetTime', b'GetGameTime', b'GetSpellCooldown', b'GetSpellInfo',
    b'IsCurrentSpell', b'UnitCastingInfo', b'UnitChannelInfo',
    b'UnitPower', b'UnitHealth', b'UnitHealthMax', b'UnitPowerMax',
    b'IsSpellInRange', b'UnitIsUnit', b'UnitGUID', b'InCombatLockdown',
    b'CastSpellByID', b'CastSpellByName', b'TargetUnit', b'SpellStopCasting',
]
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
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
L = None
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    cand = q(BASE + rva)
    if 0x100000000 < cand < 0x800000000000:
        gt = q(cand + 0x90)
        if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
            L = cand; break
assert L, 'L 未找到'
print(f'BASE={BASE:#x}  L={L:#x}')

tables = [('l_gt', q(L + 0x90))]
G = q(L + 0x38)
registry = q(G + 0xb8)
arr = q(registry + 0x20)
for idx in (1, 2):
    t = q(arr + idx * 24)
    if 0x100000000 < t < 0x800000000000 and b1(t + 0x10) == 5:
        tables.append((f'registry[{idx}]', t))

found = {}
for tname, tbl in tables:
    node = q(tbl, 0x28)
    if not (0x100000000 < node < 0x800000000000):
        continue
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32).split(b'\x00')[0]
        if nb not in NAMES or b1(nk + 8) != 6:
            continue
        v = q(nk, 0)
        found.setdefault(nb, set()).add((tname, v, q(v, 0x30), b1(v + 0x13)))
for nm in NAMES:
    lst = sorted(found.get(nm, []))
    if not lst:
        print(f'{nm.decode():22s} ×0')
        continue
    for tname, v, cf, nup in lst:
        print(f'{nm.decode():22s} {tname:12s} clo={v:#x} cf_rva={cf - BASE:#x} nup={nup}')
