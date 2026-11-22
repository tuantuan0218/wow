import ctypes, ctypes.wintypes as wt, struct, sys
import numpy as np

PID = int(sys.argv[1])
BASE = 0x7ff778000000

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value] if ok else b""

RDVA = BASE + 0x42be000
RDSZ = 0x19f8c9e
rdata = rd(RDVA, RDSZ)
TV = BASE + 0x1000
TSZ = 0x42bcf0c
text = rd(TV, TSZ)

# anchor strings of interest with labels
labels = {}
for pat, lbl in [(b"PANIC: unprotected", "lua_panic"), (b"\x00Lua 5.1\x00", "lua_ver"),
                 (b"FrameXML", "framexml"), (b"FORBIDDEN", "forbidden"),
                 (b"=[string", "loadfmt"), (b"attempt to index", "err_index"),
                 (b"attempt to call", "err_call"), (b"attempt to perform", "err_arith"),
                 (b"attempt to compare", "err_cmp"), (b"attempt to concatenate", "err_cat"),
                 (b"stack overflow", "stkovf"), (b"__GCTAGC", None), (b"not enough memory", "oom")]:
    i = 0
    while True:
        i = rdata.find(pat, i)
        if i < 0:
            break
        labels[RDVA + i] = lbl or pat.decode()[:20]
        i += 1
print(f"anchors: {len(labels)}")

# exhaustive riprel scan (from previous script logic)
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
raw_hits = []
for sv in sorted(labels):
    for tail in range(0, 5):
        C = sv - TV - 4 - tail
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        for k in np.nonzero(u32 == need)[0]:
            raw_hits.append((int(k) * 4, sv, tail))
print(f"raw candidate sites: {len(raw_hits)}")

# validate: instruction head must be at disp-3: 48/4C 8B/8D modrm&0xC7==05  (lea/mov r64,[rip+d])
# or mov r32,[rip+d]: 8B/89 with modrm 05 (no REX)
valid = []
for off, sv, tail in raw_hits:
    if off < 3:
        continue
    b0, b1, b2 = text[off-3], text[off-2], text[off-1]
    ok = False
    if b0 in (0x48, 0x4C, 0x49, 0x4D) and b1 in (0x8B, 0x8D, 0x89, 0x8A, 0x88, 0x39, 0x3B) and (b2 & 0xC7) == 0x05:
        ok = True
    if (b1 in (0x8B, 0x8D, 0x89)) and (b2 & 0xC7) == 0x05 and b0 not in (0x48, 0x4C, 0x49, 0x4D, 0x66, 0xF2, 0xF3, 0xF0):
        ok = ok or (b0 == 0x8B or b0 == 0x8D or b0 == 0x89)  # 2-byte form 8B 05
    if (b1 in (0x8B, 0x8D, 0x89)) and (b2 & 0xC7) == 0x05 and b0 in (0x8B, 0x8D, 0x89):
        ok = True
    if ok:
        valid.append((off, sv, tail))
print(f"validated instruction refs: {len(valid)}")

from collections import defaultdict
by_lbl = defaultdict(list)
for off, sv, tail in valid:
    by_lbl[labels[sv]].append((off, sv))
for lbl, lst in sorted(by_lbl.items()):
    print(f"\n[{lbl}] refs: {len(lst)}")
    seen_funcs = set()
    for off, sv in sorted(lst)[:14]:
        print(f"  code rva {0x1000+off:#x} -> {sv:#x}")
