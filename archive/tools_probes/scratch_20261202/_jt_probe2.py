import ctypes, struct, sys
from capstone import *

k32 = ctypes.windll.kernel32
OpenProcess = k32.OpenProcess
OpenProcess.restype = ctypes.c_void_p
rpm = k32.ReadProcessMemory
rpm.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
PID = 15752; BASE = 0x7ff7bff20000
h = OpenProcess(0x0410, False, PID)
def rd(addr, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if not rpm(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)): return None
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True

# junk pairs: (op1, op2) where op1 sets a flag-clearing state and op2 is complementary cc
JUNK_STARTS = {0xF8, 0x7C, 0x78, 0x70}  # clc, jl, js, jo
def is_junk_pair(b, i):
    # clc(0xF8)+jae(0x73) ; jl(0x7C)+jge(0x7D) ; js(0x78)+jns(0x79) ; jo(0x70)+jno(0x71)
    p = {(0xF8,0x73),(0x7C,0x7D),(0x78,0x79),(0x70,0x71)}
    return (b[i], b[i+1]) in p if i+1 < len(b) else False

def clean_junk(data):
    """mark junk-pair bytes as data (0xCC placeholder won't work for length) -> replace with 0x90 nop of same length"""
    out = bytearray(data)
    i = 0
    while i < len(out)-3:
        if is_junk_pair(out, i):
            for j in range(i, i+4): out[j] = 0x90
            i += 4
        else:
            i += 1
    return bytes(out)

def disasm_filtered(data, va, label=""):
    print(f"--- {label} @ {va:#x} (junk-pair-stripped) ---")
    c = clean_junk(data)
    for i in md.disasm(c, va):
        raw = data[i.address-va:i.address-va+i.size].hex()
        print(f"  +{i.address-va:#06x} {i.address:#x}  {i.bytes.hex():<20} {i.mnemonic} {i.op_str}")

# Task1: window before +0x273 real code; disassemble +0x1e0..+0x290 area
LEAD = BASE + 0x2cb7bf0
for start, ln in [(0x2cb7e00, 0x90), (0x2cb7e60, 0x40)]:
    disasm_filtered(rd(BASE+start, ln), BASE+start, f"rva {start:#x}")
