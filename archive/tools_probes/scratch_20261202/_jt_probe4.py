import ctypes, struct
from capstone import *
k32 = ctypes.windll.kernel32
OpenProcess = k32.OpenProcess; OpenProcess.restype = ctypes.c_void_p
rpm = k32.ReadProcessMemory
rpm.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
PID=15752; BASE=0x7ff7bff20000
h = OpenProcess(0x0410, False, PID)
def rd(addr,n):
    b=ctypes.create_string_buffer(n); g=ctypes.c_size_t(0)
    if not rpm(h,ctypes.c_void_p(addr),b,n,ctypes.byref(g)): return None
    return b.raw[:g.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)
def dis(rva, ln, label):
    print(f"--- {label} rva {rva:#x} ---")
    for i in md.disasm(rd(BASE+rva, ln), BASE+rva):
        print(f"  +{i.address-BASE-rva:#06x} {i.address:#x}  {i.mnemonic} {i.op_str}")

# precallC region sub-list: table base rva 0x1920f4, val 0x11b44
sub = 0x1920f4 + 0x11b44
d = rd(BASE+sub, 0x200)
vals = struct.unpack("<128I", d)
print(f"sub-list @ rva {sub:#x}:")
for k,v in enumerate(vals[:40]):
    print(f"  [{k}] {v:#x}", "<-- precallC 0x42c3297" if 0x42c3297<=v<0x42c32f7 else ("<-- precallC 0x42c3577" if 0x42c3577<=v<0x42c35d7 else ""))
print("precallC 0x42c3297 in list:", any(0x42c3297<=v<0x42c32f7 for v in vals))
print("precallC 0x42c3577 in list:", any(0x42c3577<=v<0x42c35d7 for v in vals))

dis(0x2cb7ec0, 0x80, "fall-through after list walk (not found)")
dis(0x2cb87b9, 0xA0, "TASK2 fail path A (from 0x2cb84a1 je)")
dis(0x2cb8e3d, 0xA0, "TASK2 fail path B (from 0x2cb8b19 je)")
