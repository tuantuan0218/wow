# -*- coding: utf-8 -*-
# trap_emu2.py — Unicorn 模拟 + 内存读取日志（找 trap 判定读的内存地址）
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_MEM_UNMAPPED, UC_HOOK_CODE, UC_HOOK_MEM_READ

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

TRACE = []
READS = []
def hook_code(uc_, address, size, user_data):
    TRACE.append(address)
    if len(TRACE) > 500000:
        uc_.emu_stop()

def hook_mem(uc_, access, address, size, value, user_data):
    ensure(address, size)
    return True

def hook_read(uc_, access, address, size, value, user_data):
    # 读取完成后取值——用 unicorn 读
    try:
        val = int.from_bytes(uc_.mem_read(address, size), 'little')
    except Exception:
        val = 0
    READS.append((TRACE[-1] if TRACE else 0, address, size, val))

uc.hook_add(UC_HOOK_MEM_UNMAPPED, hook_mem)
uc.hook_add(UC_HOOK_CODE, hook_code)

from unicorn.x86_const import *
STACK = 0x7000000
uc.mem_map(STACK, 0x100000)
ensure(BASE + FUNC - 0x10000, 0x100000)

for r in ('RAX','RBX','RCX','RDX','RSI','RDI','RBP','R8','R9','R10','R11','R12','R13','R14','R15'):
    uc.reg_write(globals()['UC_X86_REG_' + r], 0)
uc.reg_write(UC_X86_REG_RSP, STACK + 0x80000)

uc.hook_add(UC_HOOK_MEM_READ, hook_read)
try:
    uc.emu_start(BASE + FUNC, BASE + FUNC + 0x100000, timeout=10_000_000, count=200000)
except Exception as e:
    print(f'异常终止: {e}')

print(f'执行 {len(TRACE)} 条 | 内存读 {len(READS)} 次')
# 打印 trap 前 40 条指令的读操作
TRAP = BASE + 0x4424649
idx = TRACE.index(TRAP) if TRAP in TRACE else len(TRACE)
print('trap 前的内存读（-rva 相对 BASE）：')
trace_set = set(TRACE[:idx])
for ins_addr, addr, size, val in READS:
    if ins_addr in trace_set:
        print(f'  {ins_addr - BASE:#x}: read [{addr - BASE if BASE <= addr < BASE + 0x8b34000 else addr:#x}] size={size} = {val:#x}')
