import ctypes, ctypes.wintypes as wt, struct, sys, json
from capstone import *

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

md = Cs(CS_ARCH_X86, CS_MODE_64)

CONFIRMED = {
    "index2adr": 0x40a6b10,
    "lua_tolstring": 0x40a9a40,
    "lua_settop": 0x40a9748,
    "lua_pushcclosure": 0x40a69d0,
    "lua_callk": 0x40a6d90,
    "f_call": 0x40a6ac0,
    "luaD_call": 0x40aa2b0,
    "luaF_newCclosure": 0x40abe40,
}

sigs = {}
for name, rva in CONFIRMED.items():
    code = rd(BASE + rva, 48)
    # build masked signature: mask rip-relative disp32 bytes (4 bytes after modrm in lea/mov rip forms)
    masked = bytearray(code)
    masks = []
    for ins in md.disasm(code[:32], BASE + rva):
        if "rip +" in ins.op_str or "rip -" in ins.op_str:
            # find disp byte offsets within instruction: rip-rel forms end with 4-byte disp (no imm)
            # for 48 8D /05 disp32 (7 bytes): disp at [3:7]; for other lengths locate last 4 bytes if no imm
            start = ins.address - (BASE + rva)
            if ins.size >= 7 and ins.mnemonic in ("lea", "mov"):
                d = start + ins.size - 4
                masks.append((d, d + 4))
    for a, b in masks:
        for i in range(a, min(b, 48)):
            masked[i] = 0
    sigs[name] = {"rva": rva, "masked_hex": masked[:32].hex(), "raw_hex": code[:32].hex()}
    print(f"{name:20s} rva {rva:#x} masked={masked[:32].hex()}")

# merge into lapi_map.json metadata
try:
    existing = json.load(open(r"D:\tdsh\wow\tools\lapi_map.json"))
except Exception:
    existing = []
json.dump({"signatures": sigs, "lapi_report": existing}, open(r"D:\tdsh\wow\tools\lapi_map.json", "w"), indent=1)
print("saved signatures to lapi_map.json")

# ===== MAIN TASK A: find main lua_State via self-reference pairs =====
# private RW memory walk
MEM_PRIVATE = 0x20000
MEM_COMMIT = 0x1000
READABLE = {0x04, 0x06, 0x40}  # READWRITE, EXECUTE_READ? use 0x04,0x40

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

regions = []
addr = 0
mbi = MBI()
while addr < 0x7FFFFFEFFFF:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == MEM_COMMIT and mbi.Type == MEM_PRIVATE and mbi.Protect in (0x04, 0x40):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
total = sum(s for _, s in regions)
print(f"\nprivate RW regions: {len(regions)}, total {total//1048576}MB")

# scan for top/base adjacency: X+0x28=top, X+0x30=base (U64[k], U64[k+1])
# top >= base, diff < 0x10000, both plausible heap ptrs; ci=X+0x40 also heap ptr
import numpy as np
hits = []
for base, size in regions:
    if size > 0x8000000:
        size = 0x8000000  # cap per-region read
    data = rd(base, size)
    if len(data) < 0x50:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    n = len(u)
    # top at slot k, base at k+1 -> X = base_addr + k*8 - 0x28 (needs 8-align: X%8==0)
    for k in range(5, n - 5):
        top = int(u[k]); bs = int(u[k + 1])
        if not (0x1000000 < bs <= top < bs + 0x10000):
            continue
        if top > 0x7FFFFFFFFFFF or bs < 0x1000000:
            continue
        X = base + k * 8 - 0x28
        ci = int(u[k + 3])  # X+0x40
        if not (0x1000000 < ci < 0x7FFFFFFFFFFF):
            continue
        G = int(u[k + 2])  # X+0x38
        if not (0x1000000 < G < 0x7FFFFFFFFFFF):
            continue
        hits.append((X, top, bs, G, ci))
print(f"top/base adjacency candidates: {len(hits)}")

# verify: G region contains X within first 0x400 bytes; G readable
verified = []
for X, top, bs, G, ci in hits[:200]:
    gd = rd(G, 0x400)
    if not gd:
        continue
    if X.to_bytes(8, "little") in gd:
        verified.append((X, top, bs, G, ci))
        print(f"\n*** lua_State candidate: X={X:#x}")
        print(f"    top={top:#x} base={bs:#x} (used {top-bs:#x}) l_G={G:#x} ci={ci:#x}")
        st = rd(X, 0x100)
        print(f"    prologue: {st[:48].hex()}")
print(f"\nverified self-referencing lua_State: {len(verified)}")

# ===== MAIN TASK B: loadbuffer chain via "syntax error" anchor =====
RDVA = BASE + 0x42be000
rdata = rd(RDVA, 0x19f8c9e)
anchors = {}
for pat, lbl in [(b"syntax error", "luaY_parser"), (b"=(load)", "lua_load_str"),
                 (b"chunk has too many syntax levels", "luaY_parser2"),
                 (b"[string \"", "lauxlib_where")]:
    i = 0
    while True:
        i = rdata.find(pat, i)
        if i < 0:
            break
        anchors.setdefault(lbl, []).append(RDVA + i)
        i += 1
for k, v in anchors.items():
    print(f"\nanchor {k}: {[hex(x) for x in v]}")

# rip-rel scan of .text for these anchors
TV = BASE + 0x1000
text = rd(TV, 0x42bcf0c)
u32 = np.frombuffer(text[:len(text) - (len(text) % 4)], dtype=np.uint32)
n4 = len(u32)
jj = np.arange(n4, dtype=np.uint64)
flat = [x for v in anchors.values() for x in v]
tset = set(flat)
res = {}
for sv in sorted(tset):
    for tail in range(0, 3):
        C = sv - TV - 4 - tail
        need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
        for k in np.nonzero(u32 == need)[0][:6]:
            off = int(k) * 4
            b3 = text[off - 3:off]
            if len(b3) == 3 and b3[0] in (0x48, 0x4C) and b3[1] in (0x8B, 0x8D) and (b3[2] & 0xC7) == 0x05:
                lbl = next(k2 for k2, vv in anchors.items() if sv in vv)
                res.setdefault(lbl, []).append(0x1000 + off)
for lbl, lst in res.items():
    print(f"code refs to {lbl}: {['rva ' + hex(x) for x in lst[:10]]}")
