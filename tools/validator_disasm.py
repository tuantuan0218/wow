# -*- coding: utf-8 -*-
# validator_disasm.py <pid> — 活体反汇编 c.f 校验器（rva 0x4402f0）
# 目标：确认 fn 边界检查读的是立即数还是内存（size_var），若有内存读，列出地址来源
import ctypes, ctypes.wintypes as wt, struct, sys, json
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 32116
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff6e6000000
VALIDATOR_RVA = 0x4402f0
SPAN = 0x800          # 先线性扫 2KB，遇到 ret/跳转密集再调

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, f'OpenProcess fail pid={PID}'

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

code = rd(BASE + VALIDATOR_RVA, SPAN)
print(f'pid={PID} BASE={BASE:#x} validator@{BASE+VALIDATOR_RVA:#x} read={len(code)} bytes')
md = Cs(CS_ARCH_X86, CS_MODE_64)
lines = []
for ins in md.disasm(code, BASE + VALIDATOR_RVA):
    line = f'0x{ins.address - BASE:08x}: {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}'
    lines.append(line)
    # 标注 rip 相对内存读（潜在 size_var）
    if 'rip +' in ins.op_str or 'rip - ' in ins.op_str:
        try:
            disp_str = ins.op_str.split('rip')[1].split(']')[0].replace(' ', '')
            disp = int(disp_str, 16)
            target = ins.address + ins.size + disp
            lines.append(f'    ^^^ rip-rel target = {target:#x} (rva {target-BASE:#x})')
        except Exception:
            pass
print('\n'.join(lines))
json.dump({'rva_start': VALIDATOR_RVA, 'listing': lines},
          open(r'D:\tdsh\wow\tools\validator_disasm.json', 'w'), indent=1)
print('saved validator_disasm.json')
