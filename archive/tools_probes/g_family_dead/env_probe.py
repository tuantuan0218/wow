# -*- coding: utf-8 -*-
# env_probe.py <pid> <base_hex> <env_hex> - 环境表结构验证：dump 样本键名 + 修正 TValue tt 偏移
import ctypes, ctypes.wintypes as wt, struct, sys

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
# 表头
hdr = rd(ENV, 0x40)
print("env header:", " ".join(f"{struct.unpack_from('<Q', hdr, i)[0]:016x}" for i in range(0, 0x40, 8)))

names = []
nonempty = 0
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk)
    if not kptr or not (0x100000000 < kptr < 0x800000000000):
        continue
    ktt = rd(kptr + 0x10, 1)
    if not ktt or ktt[0] not in (4, 20):
        continue
    nb = rd(kptr + 0x20, 40)
    nz = nb.split(b'\x00')[0]
    if not nz: continue
    nonempty += 1
    vptr = q(nk, 24)
    vtt = rd(nk + 24 + 0x10, 1)
    if len(names) < 25 or nz in (b"UnitHealth", b"UnitHealthMax", b"UnitPower", b"CastSpellByID",
                                  b"CastSpellByName", b"RunScript", b"print", b"UnitName", b"GetTime"):
        names.append((i, nz, vptr, vtt.hex() if vtt else None))
print(f"nonempty keyed nodes: {nonempty}")
for i, nz, vptr, vtt in names[:60]:
    extra = ""
    if vptr and vtt and int(vtt, 16) == 6:
        cf = q(vptr, 0x30)
        intext = BASE + 0x1000 <= cf <= BASE + 0x44d7000
        extra = f" cf={cf:#x} rva={cf-BASE:#x} in_text={intext}"
    print(f"  [{i}] {nz.decode('utf-8','replace')!r} val={vptr:#x} vtt={vtt}{extra}")