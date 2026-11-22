import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
BASE = 0x7ff7c5a80000
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
data = rd(BASE + 0x5cb7000, 0x2868621)

# pick a few distinctive Usage strings, search 8-byte pointers to them
targets = []
for pat in [b"Usage: C_EncodingUtil.EncodeBase64(", b"Usage: C_Garrison.GetFollowers",
            b"Usage: secureexecuterange(table, callback)", b"Usage: CastSpellByID(spellID"]:
    i = rdata.find(pat)
    if i >= 0:
        targets.append((0x42be000 + i, pat.decode()[:40]))
print(f"targets: {[(hex(a), n) for a, n in targets]}")

table_locs = {}
for blob, base_rva, tag in [(rdata, 0x42be000, "rdata"), (data, 0x5cb7000, "data")]:
    for va, nm in targets:
        pat = struct.pack("<Q", BASE + va)
        i = 0
        while True:
            i = blob.find(pat, i)
            if i < 0:
                break
            table_locs.setdefault((va, nm), []).append((base_rva + i, tag))
            i += 1

for (va, nm), lst in table_locs.items():
    print(f"\nptr to {nm} @ {va:#x}: {[(hex(r), t) for r, t in lst]}")
    # dump table neighborhood
    for slot_rva, tag in lst[:1]:
        blob_base = 0x42be000 if tag == "rdata" else 0x5cb7000
        blob = rdata if tag == "rdata" else data
        off = slot_rva - blob_base
        print(f"  table around {tag} rva {slot_rva:#x}:")
        for d in range(-4, 9):
            o = off + d * 8
            if o < 0 or o + 8 > len(blob):
                continue
            v = struct.unpack_from("<Q", blob, o)[0]
            ann = ""
            # try read string at v
            if 0x1000000 < v < 0x7FFFFFFFFFFF:
                s = rd(v, 48)
                if s:
                    z = s.find(b"\x00")
                    if z > 2:
                        txt = s[:z]
                        if all(32 <= c < 127 or c > 127 for c in txt[:20]):
                            ann = f'  "{txt[:40].decode(errors="replace")}"'
            print(f"    {d:+d}: {v:#018x}{ann}")
