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

md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
JUNK = {(0xF8,0x73),(0x7C,0x7D),(0x78,0x79),(0x70,0x71)}

def skipdis(rva, ln, label):
    print(f"--- {label} rva {rva:#x} (junk-skipping linear) ---")
    data = rd(BASE+rva, ln)
    i = 0
    while i < len(data)-4:
        if (data[i], data[i+1]) in JUNK:
            print(f"  +{i:#06x} [JUNK] {data[i:i+4].hex()}")
            i += 4; continue
        ins = next(md.disasm(data[i:], BASE+rva+i), None)
        if ins is None:
            print(f"  +{i:#06x} [JUNK-BYTE] {data[i:i+1].hex()}")
            i += 1; continue
        print(f"  +{i:#06x} {ins.address:#x}  {ins.mnemonic} {ins.op_str}")
        i += ins.size

skipdis(0x2cb7ec0, 0x180, "fall-through continue path")
skipdis(0x2cb87b9, 0x120, "TASK2 fail A")
skipdis(0x2cb8e3d, 0x120, "TASK2 fail B")
