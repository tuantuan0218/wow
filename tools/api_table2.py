import ctypes, ctypes.wintypes as wt, struct
import numpy as np
BASE = 0x7ff7c5a80000
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, 20812)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
data = rd(BASE + 0x5cb7000, 0x2868621)

# 1. context of the NEW CastSpellByID usage copy at 0x57ce778
off = 0x57ce778 - 0x42be000
ctx = rdata[max(0, off - 0x100):off + 0x180]
pretty = "".join(chr(c) if 32 <= c < 127 else ("|" if c == 0 else ".") for c in ctx)
print(f"=== context @0x57ce778 ===\n{pretty[:400]}\n")

# 2. search 8-byte pointers to both usage copies
targets = [(0x57ce778, "new-copy"), (0x47ce778 + BASE - BASE, "old?")]
# old copy rva: 0x7ff7cb24e778 - 0x7ff7c5a80000 = 0x7CE778? compute: 0x7ff7cb24e778 - 0x7ff7c5a80000 = 0x7CE778
targets = [(0x57ce778, "new"), (0x7ce778, "old-rdata?")]
table_locs = {}
for blob, base_rva, tag in [(rdata, 0x42be000, "rdata"), (data, 0x5cb7000, "data")]:
    for va, nm in targets:
        pat = struct.pack("<Q", BASE + va)
        i = 0
        count = 0
        while True:
            i = blob.find(pat, i)
            if i < 0:
                break
            table_locs.setdefault(nm, []).append((base_rva + i, tag))
            count += 1
            i += 1
print(f"pointer hits: {[(nm, [(hex(r), t) for r, t in lst]) for nm, lst in table_locs.items()]}")
