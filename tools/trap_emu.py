# -*- coding: utf-8 -*-
# trap_emu.py — Unicorn 模拟 0x4424130，探测 div-trap 可达性与数据来源
# 用法：python trap_emu.py <pid> <func_rva_hex>
import ctypes, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_MEM_UNMAPPED, UC_HOOK_CODE

PID = int(sys.argv[1])
FUNC = int(sys.argv[2], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
BASE = 0x7ff7bff20000

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

uc = Uc(UC_ARCH_X86, UC_MODE_64)

mapped = set()
def ensure(va, size):
    # 按 4KB 页映射真实内存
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

# 先映函数所在 ±1MB（覆盖状态机跳转范围）
ensure(BASE + FUNC - 0x10000, 0x100000)
# 栈
STACK = 0x7000000
uc.mem_map(STACK, 0x100000)
uc.reg_write(uc.reg_x86.ux.get('rsp') if hasattr(uc, 'reg_x86') else 0x20, STACK + 0x80000)

TRACE = []
trap_hit = False
code_hook = None
def hook_code(uc_, address, size, user_data):
    global trap_hit
    TRACE.append(address)
    if len(TRACE) > 200000:
        uc_.emu_stop()
TRAP_TARGET = BASE + (0x4424649 if FUNC == 0x4424130 else 0x1fa81f9)

def hook_mem(uc_, access, address, size, value, user_data):
    ensure(address, size)
    return True

uc.hook_add(UC_HOOK_MEM_UNMAPPED, hook_mem)
uc.hook_add(UC_HOOK_CODE, hook_code)

# 寄存器全部零（探测 trap 是否内存驱动）
regs = {'rax':0,'rbx':0,'rcx':0,'rdx':0,'rsi':0,'rdi':0,'rbp':0,
        'r8':0,'r9':0,'r10':0,'r11':0,'r12':0,'r13':0,'r14':0,'r15':0}
for r, v in regs.items():
    uc.reg_write(getattr(__import__('unicorn.x86_const', fromlist=['*']), 'UC_X86_REG_' + r.upper()), v)
from unicorn.x86_const import UC_X86_REG_RSP, UC_X86_REG_RIP
uc.reg_write(UC_X86_REG_RSP, STACK + 0x80000)

try:
    uc.emu_start(BASE + FUNC, BASE + FUNC + 0x100000, timeout=10_000_000, count=200000)
except Exception as e:
    print(f'异常终止: {e}')

rip = uc.reg_read(UC_X86_REG_RIP)
print(f'执行 {len(TRACE)} 条指令，停于 {rip - BASE:#x}（BASE+）')
if TRAP_TARGET in TRACE:
    idx = TRACE.index(TRAP_TARGET)
    print(f'*** TRAP 可达！执行序：')
    for a in TRACE[max(0, idx-40):idx+1]:
        print(f'  {a - BASE:#x}')
else:
    print(f'TRAP 不可达（零寄存器入口）')
    # 打印最后 30 条
    for a in TRACE[-30:]:
        print(f'  ... {a - BASE:#x}')
