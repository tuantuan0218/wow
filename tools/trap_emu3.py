# -*- coding: utf-8 -*-
# trap_emu3.py — 全指令带寄存器 trace（33 条路径，找比较点）
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_MEM_UNMAPPED, UC_HOOK_CODE
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1])
FUNC = int(sys.argv[2], 16)
BASE = 0x7ff7bff20000

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

uc = Uc(UC_ARCH_X86, UC_MODE_64)
mapped = set()
def ensure(va, size):
    start = va & ~0xFFF
    end = (va + size + 0xFFF) & ~0xFFF
    for page in range(start, end, 0x1000):
        if page not in mapped:
            data = rd(page, 0x1000)
            if data:
                try:
                    uc.mem_map(page, 0x1000)
                    uc.mem_write(page, data)
                except Exception:
                    pass
            mapped.add(page)

REGS = ['RAX','RBX','RCX','RDX','RSI','RDI','RBP','R8','R9','R10','R11','R12','R13','R14','R15','RSP']
STEPS = []
def hook_code(uc_, address, size, user_data):
    regs = {r: uc_.reg_read(globals()['UC_X86_REG_' + r]) for r in REGS}
    STEPS.append((address, regs))
    if len(STEPS) > 500000:
        uc_.emu_stop()

def hook_mem(uc_, access, address, size, value, user_data):
    ensure(address, size)
    return True

uc.hook_add(UC_HOOK_MEM_UNMAPPED, hook_mem)
uc.hook_add(UC_HOOK_CODE, hook_code)
STACK = 0x7000000
uc.mem_map(STACK, 0x100000)
ensure(BASE + FUNC - 0x10000, 0x100000)
for r in REGS:
    uc.reg_write(globals()['UC_X86_REG_' + r], 0)
uc.reg_write(UC_X86_REG_RSP, STACK + 0x80000)
try:
    uc.emu_start(BASE + FUNC, BASE + FUNC + 0x100000, timeout=10_000_000, count=200000)
except Exception:
    pass

md = Cs(CS_ARCH_X86, CS_MODE_64)
print(f'共 {len(STEPS)} 步。全 trace（带寄存器）:')
prev = None
for addr, regs in STEPS:
    # 打指令
    code = rd(addr, 16)
    ins = next(md.disasm(code, addr), None)
    s = f'{ins.mnemonic} {ins.op_str}' if ins else '(decode fail)'
    # 只显示变化的寄存器
    diffs = []
    if prev:
        for r in REGS:
            if regs[r] != prev.get(r, 0):
                diffs.append(f'{r}={regs[r]:#x}')
    else:
        diffs = [f'{r}={regs[r]:#x}' for r in REGS if regs[r]]
    print(f'{addr - BASE:#x}: {s:45s} {" ".join(diffs)}')
    prev = regs
