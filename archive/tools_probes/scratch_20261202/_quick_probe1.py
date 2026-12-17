import ctypes, ctypes.wintypes as wt, sys
from capstone import *

BASE = 0x7ff7bff20000
PID  = 15752
k32 = ctypes.windll.kernel32
PROCESS_VM_READ = 0x0010

def openproc():
    h = k32.OpenProcess(PROCESS_VM_READ, False, PID)
    if not h: raise OSError("OpenProcess failed")
    return h

def readmem(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        raise OSError("RPM failed @%x" % addr)
    return buf.raw[:got.value]

JUNK_PAIRS = {(0xf8, 0x73), (0xf8, 0x83),  # clc; jae/jnb
              (0x7c, 0x7d), (0x7c, 0x8d),  # jl; jge
              (0x78, 0x79), (0x78, 0x8d),  # js; jns
              (0x70, 0x71), (0x70, 0x81)}  # jo; jno

def disasm_rd(data, start_va, md):
    """recursive descent over given blob; returns list of (addr, size, bytes, mnemonic, opstr, junkflag)"""
    code = data
    visited = set()
    out = []
    work = [0]
    while work:
        off = work.pop()
        while off < len(code) and off not in visited:
            visited.add(off)
            try:
                ins = next(md.disasm(code[off:off+16], start_va + off))
            except StopIteration:
                off += 1  # dead byte
                continue
            size = ins.size
            junk = False
            b = code[off:off+size]
            if ins.mnemonic in ("clc","stc") and off+2 < len(code):
                nxt = code[off+size]
                if nxt in (0x70,0x71,0x72,0x73,0x78,0x79,0x7c,0x7d) or (0x0f2 < nxt <= 0x8f and False):
                    junk = True
            line = (ins.address, size, b.hex(), ins.mnemonic, ins.op_str, junk)
            out.append(line)
            m = ins.mnemonic
            if m == "ret": break
            if m.startswith("j"):
                try:
                    tgt = int(ins.op_str, 16) - start_va
                    if 0 <= tgt < len(code): work.append(tgt)
                except ValueError: pass
                if m == "jmp": break
            if m == "call":
                try:
                    tgt = int(ins.op_str, 16) - start_va
                    if 0 <= tgt < len(code): work.append(tgt)
                except ValueError: pass
            off += size
    out.sort()
    return out

def print_lines(lines):
    for a, sz, hx, m, o, junk in lines:
        tag = "  [JUNK]" if junk else ""
        print("%012x  %-20s %s %s%s" % (a, hx, m, o, tag))

def main():
    targets = [(BASE+0x42c2630, 0x100), (BASE+0x44238b0, 0x100)]
    h = openproc()
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = False
    for va, n in targets:
        print("=== %x (+%x) ===" % (va, va-BASE))
        data = readmem(h, va, n)
        print_lines(disasm_rd(data, va, md))
        print()
    k32.CloseHandle(h)

if __name__ == "__main__":
    main()
