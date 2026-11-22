# -*- coding: utf-8 -*-
# api_env_walk.py - 用验证过的 val-first Node 布局走 API 环境表找 UnitHealth 闭包
import ctypes, ctypes.wintypes as wt, struct, json, sys

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16); ENV = int(sys.argv[3], 16)
EXPECT = {b"UnitHealth": BASE + 0x1fa7b50, b"CastSpellByID": BASE + 0x2cb7bf0,
          b"UnitHealthMax": None, b"RunScript": BASE + 0x13a74f0,
          b"UnitPower": None, b"UnitName": None, b"GetTime": None, b"print": None,
          b"UnitAura": None, b"UnitBuff": None, b"UnitDebuff": None,
          b"UnitAuraSlots": None, b"UnitExists": None, b"UnitIsDead": None,
          b"GetUnitSpeed": None, b"UnitDetailedThreatSituation": None}
full_map = {}
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

node = q(ENV, 0x28)
arr = q(ENV, 0x20)
print(f"env={ENV:#x} array={arr:#x} node={node:#x}")
found, samples, nfunc = {}, [], 0
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk, 24)          # key @+24
    if not kptr or not (0x100000000 < kptr < 0x800000000000):
        continue
    ktt = b1(kptr + 0x10)
    if ktt not in (4, 20):
        continue
    nb = rd(kptr + 0x20, 32)
    nz = nb.split(b'\x00')[0]
    if not nz:
        continue
    vptr = q(nk, 0)           # val @+0
    vtt = b1(nk + 8)
    if vtt == 6:
        nfunc += 1
        cf2f = q(vptr, 0x30) if vptr and 0x100000000 < vptr < 0x800000000000 else 0
        if cf2f and TEXT_LO <= cf2f <= TEXT_HI:
            full_map[nz.decode('utf-8', 'replace')] = hex(cf2f - BASE)
    if len(samples) < 10:
        cf2 = q(vptr, 0x30) if vptr and vtt == 6 and 0x100000000 < vptr < 0x800000000000 else 0
        samples.append((i, nz, vptr, vtt, cf2))
    if nz in EXPECT and nz not in found:
        cf = q(vptr, 0x30) if vptr and vtt == 6 and 0x100000000 < vptr < 0x800000000000 else 0
        found[nz] = (vptr, vtt, cf)
print(f"扫到 {nfunc} 个函数值 (tt=6)")
for i, nz, vptr, vtt, cf2 in samples:
    intext = TEXT_LO <= cf2 <= TEXT_HI
    rva = cf2 - BASE if cf2 and intext else 0
    print(f"  [{i}] {nz[:36].decode('utf-8','replace')!r} val={vptr:#x} vtt={vtt:#x} cf={cf2:#x} rva={rva:#x} in_text={intext}")
print("--- targets ---")
res = {}
for nz, (vptr, vtt, cf) in found.items():
    rva = cf - BASE if cf else None
    intext = TEXT_LO <= cf <= TEXT_HI if cf else False
    ok = ""
    if EXPECT[nz] and cf:
        ok = " MATCH!" if cf == EXPECT[nz] else f" expect={EXPECT[nz]:#x}"
    print(f"{nz.decode()}: val={vptr:#x} vtt={vtt:#x} cf={cf:#x} rva={rva or 0:#x}{ok}")
    res[nz.decode()] = {"val": hex(vptr), "vtt": vtt, "cf": hex(cf) if cf else None,
                        "cf_rva": hex(rva) if rva else None}
json.dump(res, open(r"D:\tdsh\wow\tools\api_env_closures.json", "w"), indent=1)
json.dump(full_map, open(r"D:\tdsh\wow\tools\api_full_map.json", "w"), indent=0)
print(f"saved api_env_closures.json + api_full_map.json ({len(full_map)} funcs)")