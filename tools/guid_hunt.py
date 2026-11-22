import ctypes, ctypes.wintypes as wt, struct

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

for a in [0x292135b396c, 0x292135b397c, 0x292135b3980]:
    d = rd(a, 4)
    v = struct.unpack("<I", d)[0] if len(d) == 4 else -1
    print(f"{a:#x} = {v}")

hp = 0x292135b396c
d = rd(hp - 0x180, 0x400)
print(f"\nneighborhood dump of {hp:#x} (+0x180 before, +0x280 after):")
if len(d) >= 0x400:
    for j in range(0, 0x400, 8):
        v = struct.unpack_from("<Q", d, j)[0]
        va = hp - 0x180 + j
        tag = ""
        if v != 0 and not (0x1000000 <= v <= 0x7FFFFFFFFFFF) and v < 0x1000000000000:
            tag = "  [non-ptr data]"
        if va == hp:
            tag += "  <<<HP SLOT"
        print(f"{va:#x} ({j-0x180:+#x}): {v:#018x}{tag}")
