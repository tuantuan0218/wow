# -*- coding: utf-8 -*-
# globals_walk.py - G -> registry(G+0xb8) -> registry[2] globals -> 找 API 闭包
# 布局（HANDOFF 增量4 实测）：Node = {val TValue(24B) | key TValue(24B)}，val 在前
# TValue: value@0, tt@8(byte)；GCObject: tt@+0x10；TString: len@+0x18, data@+0x20
# 自检：CastSpellByID c.f 应 == BASE+0x2cb7bf0
import ctypes, ctypes.wintypes as wt, struct, json, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 22312
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff7b8780000
G = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x2701ae75460
EXPECT = {"CastSpellByID": BASE + 0x2cb7bf0, "UnitHealth": BASE + 0x1fa7b50,
          "CastSpellByName": BASE + 0x2cb2aa0, "RunScript": BASE + 0x13a74f0}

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

TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000

# registry
reg = q(G, 0xb8)
print(f"G={G:#x} registry={reg:#x} reg_tt={b1(reg+8) if reg else None:#x}")
garr = q(reg, 0x20)
# registry[2] = globals: array index 1 (0-based), TValue 24B stride
glob = q(garr, 24) if garr else 0
gtt = b1(garr + 24 + 8) if garr else None
print(f"globals={glob:#x} tt={gtt:#x}")

def walk_table(tbl, want):
    """返回 {name: (valptr, valtt, cf)}；自动尝试两种 Node 布局"""
    if not tbl or not (0x100000000 < tbl < 0x800000000000):
        return {}
    node = q(tbl, 0x28)
    arr = q(tbl, 0x20)
    out = {}
    samples = []
    if not node:
        return out
    for i in range(1 << 18):
        nk = node + i * 48
        # 布局A: val@+0, key@+24 （HANDOFF 实测）
        kptr = q(nk, 24)
        if not kptr or not (0x100000000 < kptr < 0x800000000000):
            continue
        ktt = b1(kptr + 0x10)
        if ktt not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 48)
        if not nb:
            continue
        nz = nb.split(b'\x00')[0]
        if not nz:
            continue
        vptr = q(nk, 0)
        vtt = b1(nk + 8)
        if len(samples) < 12:
            samples.append((i, nz, vptr, vtt))
        if nz in want and nz not in out:
            cf = q(vptr, 0x30) if vptr and 0x100000000 < vptr < 0x800000000000 else 0
            out[nz] = (vptr, vtt, cf)
    for i, nz, vptr, vtt in samples:
        print(f"   sample[{i}] {nz[:40].decode('utf-8','replace')!r} val={vptr:#x} vtt={vtt:#x}")
    return out

found = walk_table(glob, set(EXPECT) | {b"UnitHealthMax", b"UnitPower", b"UnitName", b"GetTime", b"print"})
print(f"--- found {len(found)} ---")
res = {}
for nz, (vptr, vtt, cf) in sorted(found.items()):
    rva = cf - BASE if cf else 0
    ok = ""
    if nz in EXPECT and cf:
        ok = " MATCH!" if cf == EXPECT[nz] else f" MISMATCH(expect {EXPECT[nz]:#x})"
    intext = TEXT_LO <= cf <= TEXT_HI if cf else False
    print(f"{nz.decode()}: val={vptr:#x} vtt={vtt:#x} cf={cf:#x} rva={rva:#x} in_text={intext}{ok}")
    res[nz.decode()] = {"val": hex(vptr), "vtt": vtt, "cf": hex(cf) if cf else None,
                        "cf_rva": hex(rva) if cf else None}
json.dump(res, open(r"D:\tdsh\wow\tools\api_closures.json", "w"), indent=1)
print("saved api_closures.json")