# -*- coding: utf-8 -*-
# env_walk.py <pid> <base_hex> <env_table_hex> - 走 API 环境表找函数闭包 c.f
# 表布局（已验证）：Table array@+0x20 node@+0x28；Node=48B {key TValue@+0, val TValue@+24}
# 字符串 tt=4，字符数据 @key+0x20；CClosure tt=6，c.f @closure+0x30
import ctypes, ctypes.wintypes as wt, struct, json, sys

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16); ENV = int(sys.argv[3], 16)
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

node = q(ENV, 0x28)
arr = q(ENV, 0x20)
print(f"env={ENV:#x} array={arr:#x} node={node:#x}")

TARGETS = {b"UnitHealth": None, b"UnitHealthMax": None, b"UnitPower": None,
           b"CastSpellByID": None, b"CastSpellByName": None, b"RunScript": None,
           b"UnitName": None, b"GetTime": None, b"print": None}
found = {}

MAXN = 1 << 17
for i in range(MAXN):
    nk = node + i * 48
    kptr = q(nk)
    if not kptr or not (0x100000000 < kptr < 0x800000000000):
        continue
    ktt = rd(kptr + 0x10, 1)
    if not ktt or ktt[0] != 4:
        continue
    name = rd(kptr + 0x20, 32)
    if not name:
        continue
    nz = name.split(b'\x00')[0]
    if nz in TARGETS and nz not in found:
        vptr = q(nk, 24); vtt = rd(nk + 24 + 8, 1)
        cf = q(vptr, 0x30) if vptr and vtt and vtt[0] == 6 else 0
        found[nz] = {'node': hex(nk), 'key': hex(kptr), 'val': hex(vptr),
                     'vtt': vtt.hex() if vtt else None, 'cf': hex(cf) if cf else None,
                     'cf_rva': hex(cf - BASE) if cf else None}
        print(f"{nz.decode()}: val={vptr:#x} vtt={vtt.hex() if vtt else None} cf={cf:#x} rva={(cf-BASE):#x}" if cf else
              f"{nz.decode()}: val={vptr:#x} vtt={vtt.hex() if vtt else None} (no c.f)")
    elif nz and nz not in found and len(found) < 0:
        pass
    if len(found) == len([t for t in TARGETS]):
        break
print(f"scanned nodes up to i={i}, found {len(found)}/{len(TARGETS)}")
json.dump({k.decode(): v for k, v in found.items()}, open(r"D:\tdsh\wow\tools\lua_api_map.json", "w"), indent=1)
print("saved lua_api_map.json")