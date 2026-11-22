import ctypes, ctypes.wintypes as wt, struct, sys
import numpy as np

PID = int(sys.argv[1])
BASE = 0x7ff778000000
IMG_STATIC = 0x140000000

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

h = k32.OpenProcess(0x0410, False, PID)

# runtime .rdata: find strings by scanning runtime .rdata directly (rva identical to static)
# static .rdata: va=0x42be000 vsz=0x19f8c9e
RDVA = BASE + 0x42be000
RDSZ = 0x19f8c9e
buf = ctypes.create_string_buffer(RDSZ)
got = ctypes.c_size_t(0)
ok = k32.ReadProcessMemory(h, ctypes.c_void_p(RDVA), buf, RDSZ, ctypes.byref(got))
rdata = buf.raw[:got.value]
print(f"runtime .rdata read: ok={ok} got={got.value//1048576}MB")

# locate target strings in runtime .rdata
NEEDLES = [b"PANIC: unprotected error in call to Lua API", b"\x00Lua 5.1\x00",
           b"FrameXML", b"FORBIDDEN", b"=[string", b"lua_push", b"stack overflow",
           b"attempt to index", b"__call"]
found = {}
for pat in NEEDLES:
    i = 0
    while True:
        i = rdata.find(pat, i)
        if i < 0:
            break
        va = RDVA + i
        found.setdefault(pat, []).append(va)
        i += 1

flat = []
for pat, vas in found.items():
    print(f"{pat[:30]}: {len(vas)} hits")
    flat.extend(vas)
print(f"total anchor VAs: {len(flat)}")

# read runtime .text
TV = BASE + 0x1000
TSZ = 0x42bcf0c
tbuf = ctypes.create_string_buffer(TSZ)
got2 = ctypes.c_size_t(0)
k32.ReadProcessMemory(h, ctypes.c_void_p(TV), tbuf, TSZ, ctypes.byref(got2))
text = tbuf.raw[:got2.value]
print(f"runtime .text: {got2.value//1048576}MB")

# exhaustive riprel scan
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
tset = set(flat)
allhits = []
for sv in sorted(tset):
    for tail in range(0, 5):
        C = sv - TV - 4 - tail
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        eq = (u32 == need)
        for k in np.nonzero(eq)[0]:
            allhits.append((int(k) * 4, sv, tail))
print(f"\nriprel xrefs: {len(allhits)}")
# cluster by code address proximity (same function)
allhits.sort()
for off, sv, tail in allhits:
    print(f"  code {BASE+0x1000+off:#x} (rva {0x1000+off:#x}) -> str {sv:#x} tail={tail}")
