import ctypes, ctypes.wintypes as wt
from collections import defaultdict
BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 28220)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

stat = defaultdict(lambda: [0, 0, 0])
addr = 0
mbi = MBI()
while addr < 0x7FFFFFEFFFF:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000:
        d = rd(base, 0x1000)
        s = stat[mbi.Protect]
        s[0] += 1
        s[1] += mbi.RegionSize
        if len(d) == 0:
            s[2] += mbi.RegionSize
    addr = base + max(mbi.RegionSize, 0x1000)

names = {0x01: "NOACCESS", 0x02: "READONLY", 0x04: "READWRITE", 0x06: "RWC",
         0x08: "WRITECOPY", 0x10: "GUARD?", 0x20: "EXEC", 0x40: "EXEC_RW",
         0x80: "EXEC_WC", 0x11: "NA+G", 0x12: "RO+G", 0x14: "RW+G"}
for prot, (cnt, total, fail) in sorted(stat.items(), key=lambda x: -x[1][1]):
    nm = names.get(prot, "?")
    print(f"prot={prot:#05x} {nm:10s} count={cnt:5d} total={total//1048576:5d}MB read_fail={fail//1048576:5d}MB")
