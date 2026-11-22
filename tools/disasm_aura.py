# -*- coding: utf-8 -*-
# disasm_aura.py <pid> <base_hex> - 反汇编 GetAuraDataByIndex/BySlot 提取调用链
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
md.detail = False

def disasm(va, n=120, label=""):
    code = rd(va, n * 8)
    print(f"=== {label} {hex(va)} (rva {hex(va-BASE)}) ===")
    cnt = 0
    for ins in md.disasm(code, va):
        line = f"  {ins.address:#x}  {ins.mnemonic} {ins.op_str}"
        # 注释 lea rip-rel 目标
        if 'rip' in ins.op_str and ('lea' in ins.mnemonic or 'mov' in ins.mnemonic):
            try:
                t = int(ins.op_str.split('rip ')[1].split(']')[0].replace('+', ' ').strip() or '0', 16) if False else None
            except Exception:
                t = None
        print(line)
        cnt += 1
        if ins.mnemonic == 'ret' or cnt >= n:
            break

disasm(BASE + 0x2056760, 130, "GetAuraDataByIndex")
disasm(BASE + 0x20585e0, 60, "GetAuraDataBySlot")
