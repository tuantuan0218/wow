import ctypes, ctypes.wintypes as wt, struct, sys
import numpy as np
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

# --- A: lua_load function boundary + disasm ---
PDVA = BASE + 0x8520000
pd = rd(PDVA, 0x284e80)
target_rva = 0x40b7ad8
for off in range(0, len(pd) - 11, 12):
    beg, end, unw = struct.unpack_from("<III", pd, off)
    if beg <= target_rva < end:
        print(f"lua_load-candidate func: rva {beg:#x}..{end:#x} (size {end-beg:#x})")
        code = rd(BASE + beg, end - beg)
        n = 0
        for ins in md.disasm(code, BASE + beg):
            note = ""
            if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
                note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
            if "rip +" in ins.op_str and ins.mnemonic == "lea":
                try:
                    d = int(ins.op_str.split("[rip + ")[1].rstrip("]"), 16)
                    note += f"  [rip]->rva {ins.address + ins.size + d - BASE:#x}"
                except Exception:
                    pass
            print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
            n += 1
            if ins.mnemonic == "ret" and n > 6:
                break
            if n > 55:
                print("  ...trunc")
                break
        FN_BEGIN = beg
        break

# callers of this function (E8 scan)
buf = ctypes.create_string_buffer(0x42bcf0c)
got = ctypes.c_size_t(0)
k32.ReadProcessMemory(h, ctypes.c_void_p(BASE + 0x1000), buf, 0x42bcf0c, ctypes.byref(got))
text = buf.raw[:got.value]
TV = BASE + 0x1000
u8 = np.frombuffer(text, dtype=np.uint8)
idxs = np.nonzero(u8 == 0xE8)[0]
callers = []
for pos in idxs:
    if pos + 5 > len(text):
        continue
    disp = struct.unpack_from("<i", text, int(pos) + 1)[0]
    if TV + int(pos) + 5 + disp == BASE + FN_BEGIN:
        callers.append(TV + int(pos) - BASE)
print(f"\ncallers of lua_load({FN_BEGIN:#x}): {[hex(c) for c in callers]}")

# --- B: improved lua_State scan (full private RW, tight constraints) ---
MEM_PRIVATE = 0x20000
MEM_COMMIT = 0x1000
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
print(f"\nprivate RW: {len(regions)} regions, {sum(s for _,s in regions)//1048576}MB — scanning...")

cand = []
for base, size in regions:
    if size > 0x20000000:
        size = 0x20000000
    data = rd(base, size)
    if len(data) < 0x100:
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    n = len(u)
    top = u[5:]
    bs = u[6:]
    ok = (bs <= top) & (top - bs < 0x800) & (bs > 0x1000000) & (top < 0x7FFFFFFFFFFF)
    # X = base_addr + k*8 - 0x28; status X+0x7f should be 0 (read later); G = u[k+2]
    G = u[7:]
    gok = (G > 0x1000000) & (G < 0x7FFFFFFFFFFF)
    ks = np.nonzero(ok & gok)[0]
    for k in ks[:40]:
        kk = int(k) + 5
        X = base + kk * 8 - 0x28
        cand.append((X, int(top[k]), int(bs[k]), int(u[kk + 2])))
print(f"tight candidates: {len(cand)}")

verified = []
for X, top, bs, G in cand[:400]:
    gd = rd(G, 0x800)
    if not gd:
        continue
    if X.to_bytes(8, "little") in gd:
        st = rd(X, 0x90)
        if len(st) < 0x90:
            continue
        status = st[0x7F]
        hookmask = st[0x7D]
        allow = st[0x7E]
        if status == 0 and allow in (0, 1):
            verified.append((X, G, top, bs, hookmask, allow))
            print(f"\n*** lua_State: {X:#x} l_G={G:#x} top={top:#x} base={bs:#x} used={top-bs:#x} hookmask={hookmask:#x} allowhook={allow}")
print(f"\nverified: {len(verified)}")
