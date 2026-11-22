import ctypes, ctypes.wintypes as wt
BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 20812)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

rdata = rd(BASE + 0x42be000, 0x19f8c9e)
print(f"rdata {len(rdata)//1048576}MB")

for nm in [b"RunScript", b"CastSpellByName", b"UnitHealth", b"CastSpellByID"]:
    hits = []
    i = 0
    while True:
        i = rdata.find(nm, i)
        if i < 0:
            break
        hits.append(0x42be000 + i)
        i += 1
    print(f"\n{nm.decode()}: {len(hits)} hits")
    for a in hits[:8]:
        off = a - 0x42be000
        ctx = rdata[max(0, off - 0x50):off + 0x70]
        pretty = "".join(chr(c) if 32 <= c < 127 else ("|" if c == 0 else ".") for c in ctx)
        print(f"  {a:#x}: {pretty[:180]}")
