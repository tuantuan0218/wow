# -*- coding: utf-8 -*-
# aura_reg_walk.py - 从 reg_slots 解 node val：tt=5 子表(继续走) / tt=6 闭包(取 c.f)
import ctypes, struct, json, sys

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16)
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

def tstr(ptr):
    if not ptr or not (0x100000000 < ptr < 0x800000000000): return None
    d = rd(ptr + 0x20, 64)
    return d.split(b'\x00')[0].decode('utf-8', 'replace') if d else None

def walk_table(tbl, depth=0, out=None, prefix=""):
    """走 Lua Table（val-first node 布局），收集名字->闭包/子表"""
    if out is None: out = {}
    if depth > 3: return out
    node = q(tbl, 0x28); arr = q(tbl, 0x20)
    if arr:
        for i in range(32):
            vp = arr + i * 24
            tt = b1(vp + 8)
            v = q(vp)
            if tt in (5, 6):
                out[f"{prefix}[{i+1}]"] = (tt, v)
    if not node: return out
    for i in range(1 << 17):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not kptr or not (0x100000000 < kptr < 0x800000000000): continue
        ktt = b1(kptr + 0x10)
        if ktt not in (4, 20): continue
        nm = tstr(kptr)
        if not nm: continue
        vptr = q(nk, 0); vtt = b1(nk + 8)
        out[f"{prefix}{nm}"] = (vtt, vptr)
        if vtt == 5 and depth < 2 and 0x100000000 < vptr < 0x800000000000:
            walk_table(vptr, depth + 1, out, prefix + nm + ".")
    return out

slots = json.load(open(r"D:\tdsh\wow\tools\aura_reg_slots.json"))
seen_tables = set()
results = {}
for va_s, nd, _fn in slots:
    key_va = int(va_s, 16)
    val_va = key_va - 24
    v = q(val_va); tt = b1(val_va + 8)
    name = nd.rstrip('\x00')
    if tt in (5, 6):
        print(f"{name!r}: tt={tt} val={v:#x}")
        if tt == 6:
            cf = q(v, 0x30)
            rva = cf - BASE if TEXT_LO <= cf <= TEXT_HI else None
            print(f"   closure c.f={cf:#x} rva={hex(rva) if rva else '-'}")
            results[name] = {"tt": 6, "closure": hex(v), "cf": hex(cf) if cf else None,
                             "rva": hex(rva) if rva else None}
        elif tt == 5 and v not in seen_tables:
            seen_tables.add(v)
            sub = walk_table(v, 0, {}, name + ".")
            for k, (stt, sv) in sub.items():
                if stt == 6:
                    cf = q(sv, 0x30)
                    rva = cf - BASE if TEXT_LO <= cf <= TEXT_HI else None
                    print(f"   {k}: tt=6 closure={sv:#x} c.f={cf:#x} rva={hex(rva) if rva else '-'}")
                    results[k] = {"tt": 6, "closure": hex(sv), "cf": hex(cf) if cf else None,
                                  "rva": hex(rva) if rva else None}
                elif stt == 5:
                    print(f"   {k}: tt=5 table={sv:#x}")
json.dump(results, open(r"D:\tdsh\wow\tools\aura_api_map.json", "w"), indent=1)
print(f"saved aura_api_map.json ({len(results)} entries)")
