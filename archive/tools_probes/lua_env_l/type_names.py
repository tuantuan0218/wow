import ctypes, struct
import numpy as np

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
data = rd(BASE + 0x5cb7000, 0x2868621)

# exact string rvas
names = {}
for nm in [b"CGPlayer_C", b"CGUnit_C", b"CGGameObject_C", b"CGActivePlayer_C",
           b"CGContainer_C", b"CGItem_C", b"CGObject_C"]:
    pat = nm + b"\x00"
    i = 0
    while True:
        i = rdata.find(pat, i)
        if i < 0:
            break
        names.setdefault(nm.decode(), []).append(0x42be000 + i)
        i += 1
for k, v in names.items():
    print(f"{k}: {[hex(x) for x in v]}")

# search 8-byte pointers to these strings across rdata+data
searches = {}
for k, vas in names.items():
    for va in vas:
        searches[(k, va)] = struct.pack("<Q", BASE + va)

desc_locs = {}
for blob, base_rva, tag in [(rdata, 0x42be000, "rdata"), (data, 0x5cb7000, "data")]:
    for (k, va), pat in searches.items():
        i = 0
        while True:
            i = blob.find(pat, i)
            if i < 0:
                break
            desc_locs.setdefault((k, va), []).append((base_rva + i, tag))
            i += 1

for (k, va), lst in desc_locs.items():
    print(f"\nptr refs to {k}@{va:#x}: {[(hex(r), t) for r, t in lst]}")
    # dump descriptor neighborhood
    for slot_rva, tag in lst[:2]:
        blob_base = 0x42be000 if tag == "rdata" else 0x5cb7000
        blob = rdata if tag == "rdata" else data
        off = slot_rva - blob_base
        vals = struct.unpack_from("<8Q", blob, max(0, off - 32))
        start = max(0, off - 32)
        print(f"  around {tag} rva {slot_rva:#x}:")
        for j in range(0, len(vals)):
            rva_here = start + j * 8
            mark = " <= name ptr" if rva_here == slot_rva else ""
            print(f"    +{rva_here:#x}: {vals[j]:#018x}{mark}")
