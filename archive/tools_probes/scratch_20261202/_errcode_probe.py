# -*- coding: utf-8 -*-
# read-only reverse engineering probe. OpenProcess(0x0410)+RPM only.
import ctypes, sys, struct
from capstone import *
from capstone.x86 import *

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
RPM = k32.ReadProcessMemory
RPM.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
RPM.restype = ctypes.c_bool
OP = k32.OpenProcess
OP.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
OP.restype = ctypes.c_void_p

PID = 15752
BASE = 0x7ff7bff20000

h = OP(0x0410, False, PID)
assert h, 'OpenProcess failed %d' % ctypes.get_last_error()

_cache = {}
def rd(addr, n):
    out = b''
    while n > 0:
        a = addr & ~0xFFF
        if a in _cache:
            page = _cache[a]
        else:
            buf = ctypes.create_string_buffer(0x1000)
            got = ctypes.c_size_t(0)
            if not RPM(h, ctypes.c_void_p(a), buf, 0x1000, ctypes.byref(got)):
                page = None
            else:
                page = buf.raw[:got.value]
            _cache[a] = page
        if page is None:
            out += b'\x00' * min(n, 0x1000 - (addr & 0xFFF))
        else:
            take = min(n, 0x1000 - (addr & 0xFFF), len(page) - (addr & 0xFFF))
            out += page[addr & 0xFFF: addr & 0xFFF + take].ljust(min(n, 0x1000 - (addr & 0xFFF)), b'\x00')
        n -= 0x1000 - (addr & 0xFFF)
        addr += 0x1000 - (addr & 0xFFF)
    return out

def rdv(addr, n):
    # simple, page-crossing-safe read
    out = b''
    while n:
        a = addr & ~0xFFF
        buf = ctypes.create_string_buffer(0x1000)
        got = ctypes.c_size_t(0)
        if not RPM(h, ctypes.c_void_p(a), buf, 0x1000, ctypes.byref(got)):
            out += b'\xcc' * min(n, 0x1000 - (addr & 0xFFF))
        else:
            off = addr & 0xFFF
            take = min(n, 0x1000 - off)
            out += buf.raw[off:off+take]
        n -= take; addr += take
    return out

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True

def dis(rva, size, stop_at_ret=False, label=''):
    code = rdv(BASE + rva, size)
    print('=== %s  RVA 0x%x ===' % (label, rva))
    off = 0
    seen = set()
    while off < size:
        chunk = code[off:]
        try:
            ins = next(md.disasm(chunk, BASE + rva + off))
        except StopIteration:
            print('  +%04x  [JUNK] %s' % (off, chunk[:4].hex()))
            off += 1
            continue
        txt = '%s %s' % (ins.mnemonic, ins.op_str)
        junk = ins.mnemonic in ('clc', 'iretd', 'int3') or (
            ins.mnemonic in ('jae','jge','jns','jl','jle','jg') and ins.size == 2)
        print('  +%04x  %-22s %s %s' % (off, ins.bytes.hex(), txt, '  [JUNK]' if junk else ''))
        off += ins.size
        if stop_at_ret and ins.mnemonic == 'ret':
            break
    print()

# ---------- Task 1: 0x42c0630 ----------
dis(0x42c0630, 0x80, stop_at_ret=True, label='Task1 entry 0x42c0630')

# ---------- Task 3: jump table area 0x2cb7bf0+0x24a .. +0x300 ----------
dis(0x2cb7bf0 + 0x24a, 0xb6, label='Task3 prologue table dispatch +0x24a..+0x300')

# read table: rcx likely = BASE+rip-relative. dump 64 dwords at several candidate tables
# first find lea/mov rcx near dispatch: re-disasm with detail
code = rdv(BASE + 0x2cb7e3a, 0x60)
for ins in md.disasm(code, BASE + 0x2cb7e3a):
    if 'rcx' in ins.op_str and ('lea' in ins.mnemonic or 'mov' in ins.mnemonic) and 'rip' in ins.op_str:
        print('RIP-rel rcx src: +%x %s %s' % (ins.address - BASE, ins.mnemonic, ins.op_str))
        for op in ins.operands:
            if op.type == X86_OP_MEM and op.mem.base == X86_REG_RIP:
                tgt = ins.address + ins.size + op.mem.disp
                print('  table VA=0x%x RVA=0x%x' % (tgt, tgt - BASE))
                data = rdv(tgt, 64*4)
                vals = struct.unpack('<64I', data)
                print('  table[0:64] =', ['0x%x' % v for v in vals])

# ---------- Task 4: body verification sites ----------
dis(0x2cb83da, 0x120, label='Task4a 0x2cb83da')
dis(0x2cb8a5a, 0x120, label='Task4b 0x2cb8a5a')

# ---------- Task 5: gadget scan over .text ----------
# parse PE headers for .text
dos = rdv(BASE, 0x400)
e_lfanew = struct.unpack_from('<I', dos, 0x3c)[0]
pe = rdv(BASE + e_lfanew, 0x400)
nsec = struct.unpack_from('<H', pe, 6)[0]
optsize = struct.unpack_from('<H', pe, 20)[0]
secoff = 24 + optsize
text_va = text_vs = text_rs = text_ro = None
for i in range(nsec):
    s = rdv(BASE + e_lfanew + secoff + i*40, 40)
    name = s[:8].rstrip(b'\x00').decode()
    vs, va, rs, ro = struct.unpack_from('<IIII', s, 8)
    print('SEC %-8s VA=0x%x VS=0x%x RAW=0x%x RO=0x%x' % (name, va, vs, rs, ro))
    if name == '.text':
        text_va, text_vs = va, vs

sc = rdv(BASE + text_va, min(text_vs, 0x44d0000))
pat1 = b'\xe8'
res1 = []
i = 0
sub = bytes.fromhex('4883c420c3')
start = 0
while True:
    j = sc.find(sub, start)
    if j < 0: break
    if j >= 5 and sc[j-5] == 0xE8:
        res1.append(j - 5)
    start = j + 1
print('Task5: exact trampoline (E8 ?? ?? ?? ?? 48 83 C4 20 C3) count =', len(res1))
for r in res1[:20]:
    print('  cand RVA 0x%x  (X=0x%x)' % (r, r+5))

res2 = []
sub2 = bytes.fromhex('4883c428c3')
start = 0
while True:
    j = sc.find(sub2, start)
    if j < 0: break
    if j >= 5 and sc[j-5] == 0xE8:
        res2.append(j - 5)
    start = j + 1
print('Task5: loose variant (E8+48 83 C4 28 C3) count =', len(res2))
for r in res2[:20]:
    print('  cand RVA 0x%x  (X=0x%x)' % (r, r+5))

# ---------- Task 2: scan .text for mov dword [rip+disp], imm where target == 0x62a0be8 ----------
target_rva = 0x62a0be8
writes = []
reads = []
n = len(sc)
i = 0
# C7 05 disp32 imm32  = mov dword [rip+disp], imm32
while True:
    j = sc.find(b'\xc7\x05', i)
    if j < 0: break
    disp, imm = struct.unpack_from('<ii', sc, j+2)
    nxt = j + 10
    if (j + 10) + disp + BASE - BASE == 0:  # placeholder
        pass
    if ((BASE + j + 10 + disp) - BASE) == target_rva:
        writes.append((j, imm))
    i = j + 1
print('Task2: mov dword [rip+disp],imm -> 0x62a0be8 write sites:', len(writes))
for rva, imm in writes:
    print('  WRITE RVA 0x%x  imm=0x%x' % (rva, imm))

# also FF 05 (inc dword [rip+disp]) and FF 0D (dec), 83 05 (add imm8), 89 05 (mov [rip],reg), 8B 05 (mov reg,[rip])
extra = []
for pref, ln, desc in ((b'\xff\x05', 6, 'inc [rip]'), (b'\xff\x0d', 6, 'dec [rip]'),
                       (b'\x83\x05', 7, 'add [rip],imm8'), (b'\x89\x05', 6, 'mov [rip],r'),
                       (b'\x8b\x05', 6, 'mov r,[rip]'), (b'\x44\x89\x05', 7, 'mov [rip],r8'),
                       (b'\x41', 0, 'x')):
    start = 0
    if ln == 0: continue
    while True:
        j = sc.find(pref, start)
        if j < 0: break
        start = j + 1
        if j + ln > n: break
        disp = struct.unpack_from('<i', sc, j + ln - 4)[0]
        if ((j + ln + disp)) == target_rva:
            extra.append((j, desc))
for rva, d in extra:
    print('  OTHER RVA 0x%x  %s' % (rva, d))

# read sites: 8B 05 / 3B 05 / 83 3D / 83 3B etc — do generic: any of common opcode+modrm 05
print('--- read sites (8B/3B/83 3D/39/3B + modrm 05) ---')
for opcodes, ln, desc in (((0x8B,), 2, 'mov r,[rip]'), ((0x3B,), 2, 'cmp r,[rip]'),
                          ((0x83,), 2, 'grp1 [rip],imm8'), ((0x39,), 2, 'cmp [rip],r'),
                          ((0xA1,), 0, 'x')):
    for j in range(n - 8):
        if sc[j] not in opcodes: continue
        if ln == 0: continue
        if sc[j+1] & 0xC7 != 0x05: continue
        disp = struct.unpack_from('<i', sc, j+2)[0]
        if (j + 2 + 4 + disp) == target_rva:
            print('  READ? RVA 0x%x  %s bytes=%s' % (j, desc, sc[j:j+10].hex()))
