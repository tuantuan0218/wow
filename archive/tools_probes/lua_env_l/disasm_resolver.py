# -*- coding: utf-8 -*-
# disasm_resolver.py <pid> <base_hex> - 反汇编单位 token 解析器 0x2ca1d70，找对象全局表
import ctypes, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)

def disasm(va, n, label):
    code = rd(va, n * 10)
    print(f"=== {label} {hex(va)} (rva {hex(va-BASE)}) ===")
    cnt = 0
    for ins in md.disasm(code, va):
        s = f"  {ins.address:#x}  {ins.mnemonic} {ins.op_str}"
        # rip-rel 目标换算
        if 'rip +' in ins.op_str or 'rip -' in ins.op_str:
            try:
                disp = int(ins.op_str.split('rip')[1].split(']')[0].replace(' ', ''), 16)
                tgt = ins.address + ins.size + disp
                s += f"   -> {tgt:#x} (rva {hex(tgt-BASE)})"
            except Exception:
                pass
        if ins.mnemonic.startswith('call') or ins.mnemonic.startswith('j'):
            try:
                t = int(ins.op_str, 16)
                s += f"   (rva {hex(t-BASE)})"
            except Exception:
                pass
        print(s)
        cnt += 1
        if cnt >= n or ins.mnemonic == 'ret':
            break

disasm(BASE + 0x42c1d70, 60, "unit_token_resolver_v2")

