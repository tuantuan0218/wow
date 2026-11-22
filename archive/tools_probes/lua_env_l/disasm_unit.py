# -*- coding: utf-8 -*-
# disasm_unit.py - 反汇编 UnitHealth_C 与 UnitHealthMax_C，提取字段访问链
import ctypes, ctypes.wintypes as wt, struct, sys, re
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16)
FNS = {"UnitHealth": 0x1fa7b50, "UnitHealthMax": 0x1fa5690}

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True

def analyze(name, rva):
    start = BASE + rva
    code = rd(start, 0x600)
    print(f"\n{'='*80}\n{name} @ rva {rva:#x} ({start:#x}) {len(code)} bytes")
    if not code:
        print("(unreadable)"); return
    insns = list(md.disasm(code, start))
    # 收集特征
    riprels, offsets, calls = [], [], []
    for ins in insns:
        op = ins.op_str
        m = re.search(r'\[rip \+ (0x[0-9a-f]+)\]', op)
        if m:
            tgt = ins.address + ins.size + int(m.group(1), 16)
            riprels.append((ins.address - BASE, m.group(1), hex(tgt)))
        m2 = re.findall(r'\[ *[a-z0-9]+ +[+-] +0x([0-9a-f]+)\]', op)
        if m2:
            for o in m2:
                offsets.append((ins.address - BASE, int(o, 16), op))
        if ins.mnemonic.startswith('call'):
            calls.append((ins.address - BASE, op))
    # 常量小偏移（可能是字段）：8-0x1000
    field_reads = [(a, o) for a, o, op in offsets if 0x8 <= o <= 0x3000]
    print(f"rip-rel refs: {[(hex(a), t, tp) for a, t, tp in riprels]}")
    print(f"calls: {[(hex(a), c) for a, c in calls[:24]]}")
    print(f"field offsets (8..0x3000): {[(hex(a), hex(o)) for a, o in field_reads[:40]]}")
    for a, r, op in insns:
        if a - BASE <= rva + 0x40:
            pass
    # 打印前面 0x140 字节逐条
    print("--- first 0x140 bytes ---")
    for ins in insns:
        if ins.address - start > 0x140:
            break
        print(f"  {ins.address-BASE:#06x}: {ins.mnemonic} {ins.op_str}")

for n, r in FNS.items():
    try:
        analyze(n, r)
    except Exception as e:
        print(n, "ERR", e)