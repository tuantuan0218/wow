import ctypes, struct, sys
from capstone import *

k32 = ctypes.windll.kernel32
OpenProcess = k32.OpenProcess
OpenProcess.restype = ctypes.c_void_p
rpm = k32.ReadProcessMemory
rpm.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

PID = 15752
BASE = 0x7ff7bff20000
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400

h = OpenProcess(0x0410, False, PID)
if not h:
    print("OpenProcess failed", ctypes.GetLastError()); sys.exit(1)

def rd(addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if not rpm(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return None
    return buf.raw[:got.value]

def dis(data, va, count=0):
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = False
    out = []
    for i in md.disasm(data, va):
        out.append(f"  {i.address-va:#x}  {i.address:#x}  {i.mnemonic} {i.op_str}")
        if count and len(out) >= count: break
    return "\n".join(out)

def task1():
    print("="*70); print("TASK 1: lead @ RVA 0x2cb7bf0, window +0x200..+0x300")
    data = rd(BASE + 0x2cb7bf0 + 0x200, 0x100)
    print(dis(data, BASE + 0x2cb7bf0 + 0x200))
    # also earlier context +0x1c0..+0x200
    print("--- context +0x1c0..+0x200 ---")
    d2 = rd(BASE + 0x2cb7bf0 + 0x1c0, 0x40)
    print(dis(d2, BASE + 0x2cb7bf0 + 0x1c0))

def task1b(table_va):
    print(f"--- jump table @{table_va:#x} first 64 dwords ---")
    d = rd(table_va, 256)
    for i in range(64):
        v = struct.unpack_from("<I", d, i*4)[0]
        if v: print(f"  [{i:3d}] = {v:#x}")

def task2():
    print("="*70); print("TASK 2: checks at 0x2cb83da and 0x2cb8a5a")
    for rva in (0x2cb83da, 0x2cb8a5a):
        print(f"--- RVA {rva:#x} ---")
        print(dis(rd(BASE + rva, 0x100), BASE + rva))

def task3():
    print("="*70); print("TASK 3: gadget scan")
    lo, hi = 0x1000, 0x44d62ec
    CH = 0x100000
    total = 0
    cands = []
    pats = [b"\x48\x83\xc4\x20\xc3", b"\x48\x83\xc4\x28\xc3"]
    for rva in range(lo, hi, CH):
        n = min(CH + 16, hi - rva)
        d = rd(BASE + rva, n)
        if not d: continue
        for pat in pats:
            p = 0
            while True:
                p = d.find(pat, p)
                if p < 0: break
                X = rva + p + len(pat)  # X = rva of ret end? define X = rva of gadget start
                total += 1
                if len(cands) < 20:
                    cands.append((rva + p, pat[3]))
                p += 1
    print(f"total gadget matches: {total}")
    for i, (rva, sp) in enumerate(cands):
        print(f"  [{i}] rva {rva:#x}  add rsp,{sp:#x}; ret")

task1()
task2()
task3()
