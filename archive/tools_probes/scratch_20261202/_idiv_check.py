# -*- coding: utf-8 -*-
# _idiv_check.py — 反汇编 BASE+0x44238b0 起 0x400 字节（递归下降，未覆盖字节标 [JUNK]）：
# 找 idiv/div（div-trap 来源）或 ret 路径，判定守卫失败是必崩还是可能静默返回。只读。
import ctypes, ctypes.wintypes as wt, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CS_GRP_RET, CS_GRP_JUMP, CS_GRP_CALL, CS_GRP_INT, CS_GRP_IRET
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(getattr(__import__('os').environ, 'get', lambda k, d=None: d)('WOW_PID') or 15752)
TARGET_RVA = 0x44238b0
SIZE = 0x400

k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID); assert h, 'OpenProcess fail'
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
buf = ctypes.create_string_buffer(SIZE); got = ctypes.c_size_t(0)
assert k32.ReadProcessMemory(h, ctypes.c_void_p(BASE + TARGET_RVA), buf, SIZE, ctypes.byref(got)) and got.value == SIZE
code = buf.raw
print(f'BASE={BASE:#x}  target={BASE + TARGET_RVA:#x}  size={SIZE:#x}')

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
end = TARGET_RVA + SIZE

# 递归下降
visited = {}   # rva -> insn
stack = [TARGET_RVA]
divs, rets, ints, calls = [], [], [], []
while stack:
    rva = stack.pop()
    while rva < end:
        if rva in visited:
            break
        try:
            insn = next(md.disasm(code[rva - TARGET_RVA:rva - TARGET_RVA + 16], BASE + rva, 1))
        except StopIteration:
            break
        visited[rva] = insn
        if insn.mnemonic in ('div', 'idiv'):
            divs.append(insn)
        if insn.group(CS_GRP_RET):
            rets.append(insn)
        if insn.mnemonic in ('int1', 'int3', 'int') or insn.mnemonic.startswith('ud'):
            ints.append(insn)
        if insn.group(CS_GRP_CALL):
            calls.append(insn)
        if insn.group(CS_GRP_JUMP):
            if insn.mnemonic == 'jmp':
                if insn.operands and insn.operands[0].type == 2:  # imm
                    stack.append(insn.operands[0].imm - BASE)
                break  # 无条件跳转，终止该路径
            # 条件跳：两路都走
            if insn.operands and insn.operands[0].type == 2:
                stack.append(insn.operands[0].imm - BASE)
            rva += insn.size
            continue
        if insn.group(CS_GRP_RET):
            break
        rva += insn.size

# 输出
cur = TARGET_RVA
lines = []
while cur < end:
    if cur in visited:
        insn = visited[cur]
        lines.append(f'{insn.address:#x}  {insn.mnemonic} {insn.op_str}')
        cur += insn.size
    else:
        # 未覆盖字节 → [JUNK] 区段
        j = cur
        while j < end and j not in visited:
            # 找下一个 visited 或对齐猜测
            k = j + 1
            while k < end and k not in visited:
                k += 1
            seg = code[cur - TARGET_RVA:k - TARGET_RVA]
            lines.append(f'{BASE + cur:#x}  [JUNK] {cur - TARGET_RVA:+#x} len={len(seg)}: {seg[:32].hex()}{"..." if len(seg) > 32 else ""}')
            j = k
        cur = j
for l in lines:
    print(l)

print('\n===== 结论 =====')
print(f'覆盖指令 {len(visited)} 条；JUNK 字节段见上 [JUNK] 行')
print(f'div/idiv 指令: {[(hex(i.address), i.mnemonic, i.op_str) for i in divs] or "无"}')
print(f'ret 指令: {[(hex(i.address), i.mnemonic) for i in rets] or "无"}')
print(f'int/ud 指令: {[(hex(i.address), i.mnemonic) for i in ints] or "无"}')
print(f'call 指令: {len(calls)} 条: {[(hex(i.address), i.op_str) for i in calls][:20]}')
if divs and not rets:
    print('[判定] 有 div/idiv 且无 ret 路径 → 守卫失败 = 必崩（div-trap）')
elif divs and rets:
    print('[判定] 有 div/idiv 也有 ret 路径 → div-trap 可能被除零保护/分支绕开，需看除数来源')
elif not divs and not rets:
    print('[判定] 无 div 也无 ret → noreturn（无返回路径，守卫失败大概率落入 trap/hlt/无限循环）')
else:
    print('[判定] 无 div 有 ret → 守卫失败可能静默返回')
