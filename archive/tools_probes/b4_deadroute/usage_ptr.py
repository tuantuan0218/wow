import ctypes, ctypes.wintypes as wt, struct
import numpy as np
BASE = 0x7ff7c5a80000
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, 32828)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
data = rd(BASE + 0x5cb7000, 0x2868621)
targets = [0x571b0f0, 0x571b090, 0x571b171]
table_hits = {}
for blob, base_rva, tag in [(rdata, 0x42be000, "rdata"), (data, 0x5cb7000, "data")]:
    for va in targets:
        pat = struct.pack("<Q", BASE + va)
        j = 0
        while True:
            j = blob.find(pat, j)
            if j < 0:
                break
            table_hits.setdefault(va, []).append((base_rva + j, tag))
            j += 1
for va, lst in table_hits.items():
    print(f"ptrs to usage@{va:#x}: {[(hex(r), t) for r, t in lst]}")
    for slot_rva, tag in lst[:2]:
        blob_base = 0x42be000 if tag == "rdata" else 0x5cb7000
        blob = rdata if tag == "rdata" else data
        off = slot_rva - blob_base
        print(f"  table around {tag} rva {slot_rva:#x}:")
        for d in range(-5, 10):
            o = off + d * 8
            if o < 0 or o + 8 > len(blob):
                continue
            v = struct.unpack_from("<Q", blob, o)[0]
            ann = ""
            if 0x1000000 < v < 0x7FFFFFFFFFFF:
                if BASE + 0x1000 <= v < BASE + 0x42bd000:
                    ann = f"  [.text rva {v - BASE:#x}]"
                else:
                    s = rd(v, 48)
                    if s:
                        z = s.find(b"\x00")
                        if z > 2:
                            txt = s[:z]
                            if all(32 <= c < 127 for c in txt[:16]):
                                ann = f'  "{txt[:36].decode(errors="replace")}"'
            print(f"    {d:+d}: {v:#018x}{ann}")
