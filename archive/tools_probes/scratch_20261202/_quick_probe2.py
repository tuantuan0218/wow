import ctypes
from capstone import *

BASE = 0x7ff7bff20000
PID  = 15752
k32 = ctypes.windll.kernel32

def openproc():
    h = k32.OpenProcess(0x0010, False, PID)
    if not h: raise OSError("OpenProcess failed")
    return h

def readmem(h, addr, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        raise OSError("RPM @%x" % addr)
    return buf.raw[:got.value]

JCC = {0x70,0x71,0x72,0x73,0x74,0x75,0x76,0x77,0x78,0x79,0x7a,0x7b,0x7c,0x7d,0x7e,0x7f,
       0x0f}  # 0f8x/0f9x two-byte jcc

def disasm_rd(data, start_va, md):
    visited=set(); out=[]; work=[0]
    while work:
        off=work.pop()
        while off < len(data) and off not in visited:
            visited.add(off)
            try:
                ins = next(md.disasm(data[off:off+16], start_va+off))
            except StopIteration:
                off += 1; continue
            junk = False
            if ins.mnemonic in ("clc","stc","cmc"):
                nb = data[off+ins.size]
                if nb != 0x0f and (nb & 0xf0) == 0x70:
                    junk = True
            elif ins.mnemonic == "nop" and ins.size > 2:
                junk = True
            out.append((ins.address, ins.size, data[off:off+ins.size].hex(), ins.mnemonic, ins.op_str, junk))
            m = ins.mnemonic
            if m == "ret": break
            if m.startswith("j"):
                try:
                    t = int(ins.op_str,16)-start_va
                    if 0 <= t < len(data): work.append(t)
                except ValueError: pass
                if m == "jmp": break
            if m == "call":
                try:
                    t = int(ins.op_str,16)-start_va
                    if 0 <= t < len(data): work.append(t)
                except ValueError: pass
            off += ins.size
    out.sort(); return out

def show(h, va, n, md):
    print("=== %x (+%x) ===" % (va, va-BASE))
    for a,sz,hx,m,o,j in disasm_rd(readmem(h,va,n), va, md):
        print("%012x  %-24s %-7s %s%s" % (a, hx, m, o, "  [JUNK]" if j else ""))
    print()

def main():
    h = openproc(); md = Cs(CS_ARCH_X86, CS_MODE_64)
    show(h, BASE+0x42c3020, 0x300, md)
    show(h, BASE+0x42c3300, 0x300, md)
    k32.CloseHandle(h)

main()
