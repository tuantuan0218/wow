# -*- coding: utf-8 -*-
# env_dump_all.py - 全量 dump API 环境表所有条目（key -> tt, val_ptr），找 C_UnitAuras 等子表
import ctypes, struct, json, sys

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

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

node = q(ENV, 0x28)
entries = []
for i in range(1 << 19):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not kptr or not (0x100000000 < kptr < 0x800000000000):
        continue
    ktt = b1(kptr + 0x10)
    if ktt not in (4, 20):
        continue
    nz = rd(kptr + 0x20, 64).split(b'\x00')[0]
    if not nz:
        continue
    vptr = q(nk, 0)
    vtt = b1(nk + 8)
    entries.append((nz.decode('utf-8', 'replace'), vtt, vptr))

print(f"total entries: {len(entries)}")
# 找 aura 相关的子表（tt=5）和函数（tt=6）
hits = [(n, t, v) for n, t, v in entries
        if any(s in n.lower() for s in ('aura', 'buff', 'debuff', 'shapeshift'))]
for n, t, v in hits:
    print(f"  {n!r} tt={t} val={v:#x}")
json.dump([(n, t, hex(v) if v else None) for n, t, v in entries],
          open(r"D:\tdsh\wow\tools\env_all_entries.json", "w"), ensure_ascii=False)
print("saved env_all_entries.json")
