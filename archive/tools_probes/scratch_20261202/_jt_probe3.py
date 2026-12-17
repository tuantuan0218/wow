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

TAB = 0x1920f4
N = (0x44d62ec >> 14) + 2
print(f"table rva {TAB:#x}, entries {N} ({N*4:#x} bytes)")
d = rd(BASE+TAB, N*4)
vals = struct.unpack(f"<{N}I", d)
nz = [(i,v) for i,v in enumerate(vals) if v]
print(f"nonzero entries: {len(nz)} / {N}")
for i,v in nz[:60]:
    print(f"  [{i:#06x}] region {i<<14:#x}..{(i+1)<<14:#x}  val={v:#x}")
idx = 0x42c3297 >> 14
print(f"precallC sites 0x42c3297/0x42c3577 -> region idx {idx:#x} ({idx<<14:#x}..{(idx+1)<<14:#x}) table val = {vals[idx]:#x}")

md = Cs(CS_ARCH_X86, CS_MODE_64)
def dis(rva, ln, label):
    print(f"--- {label} rva {rva:#x} ---")
    for i in md.disasm(rd(BASE+rva, ln), BASE+rva):
        print(f"  +{i.address-BASE-rva:#06x} {i.address:#x}  {i.mnemonic} {i.op_str}")

dis(0x2cb7e7e, 0x60, "fall-through (edx==0) after jne")
dis(0x2cb8099, 0x100, "jne target 0x2cb8099 (edx!=0)")
