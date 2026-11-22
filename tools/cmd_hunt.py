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
    if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x40):
        regions.append((base, min(mbi.RegionSize, 0x4000000)))
    addr = base + max(mbi.RegionSize, 0x1000)

needles = [
    b"for i=1,30000000",
    "for i=1,30000000".encode("utf-16-le"),
    b'print("hi")',
    'print("hi")'.encode("utf-16-le"),
    b'for i=1,30000000 do end',
]
for nd in needles:
    hits = []
    for base, size in regions:
        data = rd(base, size)
        if not data:
            continue
        i = 0
        while True:
            i = data.find(nd, i)
            if i < 0:
                break
            hits.append(base + i)
            i += 1
    print(f"{nd[:32]}: {len(hits)} hits")
    for a in hits[:5]:
        d = rd(a - 0x60, 0x120)
        if d:
            ctx = "".join(chr(c) if 32 <= c < 127 else ("|" if c == 0 else ".") for c in d[:0x120])
            print(f"   {a:#x}: {ctx[:230]}")
