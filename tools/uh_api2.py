import ctypes, ctypes.wintypes as wt, struct, subprocess, time
import numpy as np
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)
psapi = ctypes.WinDLL("psapi")
psapi.EnumProcessModulesEx.restype = wt.BOOL
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleFileNameExW.restype = wt.DWORD
psapi.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]
needed = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), 0x03)
cnt = needed.value // ctypes.sizeof(ctypes.c_void_p)
arr = (ctypes.c_void_p * max(cnt, 1))()
psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), 0x03)
nb = ctypes.create_unicode_buffer(512)
BASE = None
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512)
    if nb.value.lower().endswith("wow.exe"):
        BASE = arr[i]
        break
print(f"pid={pid} BASE={BASE:#x}")

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    t0 = time.time()
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    if time.time() - t0 > 2:
        print(f"  slow read {va:#x}: {time.time()-t0:.1f}s")
    return buf.raw[:got.value]

RDSZ = 0x19f8c9e
t0 = time.time()
rdata = rd(BASE + 0x42be000, RDSZ)
print(f"rdata: {len(rdata)//1048576}MB ({time.time()-t0:.1f}s)")
locs = []
i = 0
while True:
    i = rdata.find(b"UnitHealth\x00", i)
    if i < 0:
        break
    locs.append(BASE + 0x42be000 + i)
    i += 1
print(f"bare UnitHealth: {[hex(x) for x in locs]}")

data = rd(BASE + 0x5cb7000, 0x2868621)
print(f"data: {len(data)//1048576}MB")

table_hits = {}
for blob, base_rva, tag in [(rdata, 0x42be000, "rdata"), (data, 0x5cb7000, "data")]:
    for va in locs:
        pat = struct.pack("<Q", va)
        j = 0
        while True:
            j = blob.find(pat, j)
            if j < 0:
                break
            table_hits.setdefault(va, []).append((base_rva + j, tag))
            j += 1
print(f"pointer hits: {[(hex(va), [(hex(r), t) for r, t in lst]) for va, lst in table_hits.items()]}")

# dump table neighborhoods
for va, lst in table_hits.items():
    for slot_rva, tag in lst[:2]:
        blob_base = 0x42be000 if tag == "rdata" else 0x5cb7000
        blob = rdata if tag == "rdata" else data
        off = slot_rva - blob_base
        print(f"\n=== table around {tag} rva {slot_rva:#x} ===")
        for d in range(-4, 10):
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
            print(f"  {d:+d}: {v:#018x}{ann}")
