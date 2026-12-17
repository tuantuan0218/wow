# -*- coding: utf-8 -*-
# Tasks 3(finish)/7/8/10. Read-only: OpenProcess(0x0410)+RPM.
import ctypes, struct, sys, time
from capstone import *
from capstone.x86 import *

k32 = ctypes.WinDLL('kernel32')
RPM = k32.ReadProcessMemory
RPM.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
RPM.restype = ctypes.c_bool
h = k32.OpenProcess(0x0410, False, 15752)
assert h
PID, BASE = 15752, 0x7ff7bff20000

def rd(a, n):
    out = b''
    while n:
        off = a & 0xFFF
        take = min(n, 0x1000 - off)
        b = ctypes.create_string_buffer(take)
        g = ctypes.c_size_t(0)
        if not RPM(h, ctypes.c_void_p(a), b, take, ctypes.byref(g)):
            out += b'\xcc' * take
        else:
            out += b.raw
        a += take; n -= take
    return out

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
md.skipdata = True

JUNK_MN = {'clc', 'iretd', 'int3', 'stc', 'std', 'cld', 'aaa', 'hlt'}
def dis(rva, size, label='', stop_ret=False):
    code = rd(BASE + rva, size)
    print('=== %s  RVA 0x%x  (%d bytes) ===' % (label, rva, size))
    off = 0
    while off < size:
        try:
            ins = next(md.disasm(code[off:], BASE + rva + off))
        except StopIteration:
            print('  +%04x  [JUNK] %02x' % (off, code[off])); off += 1; continue
        junk = ins.mnemonic in JUNK_MN or (ins.mnemonic in ('jae','jge','jns','jl','jle','jg','jp','jnp') and ins.size == 2)
        print('  +%04x  %-24s %s %s' % (off, ins.bytes.hex(), ins.mnemonic, ins.op_str) + ('  [JUNK]' if junk else ''))
        off += ins.size
        if stop_ret and ins.mnemonic == 'ret': break
    print()

OUT = open(r'D:/tdsh/wow/tools/_probe2_out.txt', 'w', encoding='utf-8')
class Tee:
    def write(self, s): sys.__stdout__.write(s); OUT.write(s)
    def flush(self):
        sys.__stdout__.flush(); OUT.flush()
sys.stdout = Tee()

# ---------------- Task 7: token guard 0x42c2630 ----------------
dis(0x42c2630, 0x140, 'Task7 guard 0x42c2630', stop_ret=True)
dis(0x44238b0, 0x100, 'Task7 error branch 0x44238b0', stop_ret=True)
# precallC call sites context
for site in (0x42c3292, 0x42c3572):
    dis(site - 0x30, 0x50, 'Task7 precallC site 0x%x (ctx)' % site)

# ---------------- Task 3 finish: rcx setup before dispatch ----------------
dis(0x2cb7bf0 + 0x180, 0xd0, 'Task3 prologue +0x180..+0x250 (rcx setup)')
dis(0x2cb8099, 0x60, 'Task3 dispatch target 0x2cb8099')
dis(0x2cb811c, 0x80, 'Task3 fail path 0x2cb811c')
print('Task3 raw bytes @0x2cb8175:', rd(BASE + 0x2cb8175, 0x10).hex())
dis(0x2cb8175, 0x10, 'Task3 0x2cb8175')

# ---------------- Task 10: direct-call APIs ----------------
dis(0x1a89c90, 0x100, 'Task10 SitStandOrDescendStart 0x1a89c90')
dis(0x1d75840, 0x100, 'Task10 TargetLastEnemy 0x1d75840')

# ---------------- Task 8: full .text rip-rel scan for 0x62a0be8 ----------------
TARGET = 0x62a0be8
TEXT_VA, TEXT_SZ = 0x1000, 0x44D62EC
t0 = time.time()
code = rd(BASE + TEXT_VA, TEXT_SZ)
print('Task8: .text loaded %d bytes in %.1fs' % (len(code), time.time() - t0))

# enumerate .pdata functions
PD_RVA = 0x87a1000
pd = rd(BASE + PD_RVA, 0x284db4)
funcs = []
for i in range(len(pd) // 12):
    s, e, u = struct.unpack_from('<III', pd, i * 12)
    if s and e > s:
        funcs.append((s, e))
funcs.sort()
print('Task8: %d functions in .pdata' % len(funcs))

def func_of(rva):
    lo, hi = 0, len(funcs) - 1
    while lo <= hi:
        m = (lo + hi) // 2
        s, e = funcs[m]
        if rva < s: hi = m - 1
        elif rva >= e: lo = m + 1
        else: return funcs[m]
    return None

hits = []
# per-function linear sweep with skipdata (junk resyncs per byte)
seen_addr = set()
prev_ins = []  # rolling window of last 6 instructions for trace-back
t0 = time.time()
nf = 0
for (fs, fe) in funcs:
    nf += 1
    if fs < TEXT_VA or fe > TEXT_VA + TEXT_SZ: continue
    fcode = code[fs - TEXT_VA: fe - TEXT_VA]
    off = 0
    prev_ins = []
    while off < len(fcode):
        try:
            ins = next(md.disasm(fcode[off:], BASE + fs + off))
        except StopIteration:
            off += 1; continue
        prev_ins.append(ins)
        if len(prev_ins) > 6: prev_ins.pop(0)
        if ins.id is None or ins.id == 0:  # skipdata pseudo-ins
            off += ins.size; continue
        for op in ins.operands:
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                tgt = ins.address + ins.size + op.mem.disp
                if tgt - BASE == TARGET:
                    acc = getattr(op, 'access', 0)
                    kind = 'RW' if acc == (CS_AC_READ | CS_AC_WRITE) else ('W' if acc & CS_AC_WRITE else 'R')
                    hits.append((ins.address - BASE, ins.mnemonic, ins.op_str, ins.bytes.hex(), kind, list(prev_ins[:-1])))
        off += ins.size
    if nf % 40000 == 0: print('  ...%d funcs, %.0fs' % (nf, time.time() - t0))

print('Task8: scan done %.0fs, %d hits on 0x62a0be8' % (time.time() - t0, len(hits)))
for rva, mn, ops, by, kind, prev in hits:
    print('\n  HIT RVA 0x%x  [%s]  %s %s  bytes=%s' % (rva, kind, mn, ops, by))
    print('    in func 0x%x..0x%x' % func_of(rva) if func_of(rva) else '    func: n/a')
    for p in prev[-5:]:
        print('      up: +%04x  %s %s' % (p.address - BASE - (rva - len(p.bytes)), p.mnemonic, p.op_str))
print('\nDone.')
OUT.close()
