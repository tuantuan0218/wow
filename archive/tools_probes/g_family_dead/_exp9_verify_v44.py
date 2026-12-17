# -*- coding: utf-8 -*-
# _exp9_verify_v44.py — v4.4 shellcode 离线验证（capstone 线性扫序列断言版）
import struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

src = open('flash_tap.py', encoding='utf-8').read()
i0 = src.index('def build_shellcode_v4')
i1 = src.index('def build_shellcode_v3')
exec(src[i0:i1], (g := {'struct': struct, 'CB_OFF': 0x400, 'SENTINEL': b'PbTap5v4'}))
sc = g['build_shellcode_v4'](0xAAAABBBBCCCC)
print(f'长度 {len(sc)}B（需 < 0x400）')
fails = []
insns = list(Cs(CS_ARCH_X86, CS_MODE_64).disasm(sc, 0x1000))
by_addr = {ins.address: ins for ins in insns}

def at(addr):
    ins = by_addr.get(addr)
    if ins is None:
        fails.append(f'落点 {addr:#x} 不在反汇编结果中（disasm 提前停止？）')
        return ('?', '?')
    return (ins.mnemonic, ins.op_str)

def find_seq(start, seq):
    """从 start 索引起找指令序列（mnemonic+op_str 精确匹配元组），返回起始 index"""
    n = len(seq)
    for i in range(start, len(insns) - n):
        if all(seq[k][1] is None and insns[i+k].mnemonic == seq[k][0]
               or (insns[i+k].mnemonic, insns[i+k].op_str) == seq[k] for k in range(n)):
            return i
    return -1

# ---- argmode 派发序列 ----
i = find_seq(0, [
    ('mov', 'eax, dword ptr [rsi + 0x40]'),
    ('test', 'eax, eax'),
    ('je', None), ('dec', 'eax'), ('je', None),
    ('lea', 'rcx, [rdx + 0x18]'),
    ('mov', 'qword ptr [rbx + 0x28], rcx'),
    ('jmp', None),
])
if i < 0:
    fails.append('argmode 派发序列未找到（mov eax,[rsi+0x40] → test → je → dec → je → lea → mov → jmp）')
else:
    t_num = int(insns[i+2].op_str, 16)
    t_keep = int(insns[i+4].op_str, 16)
    t_done = int(insns[i+7].op_str, 16)
    # 语义断言
    if at(t_num) != ('mov', 'rcx, qword ptr [rsi + 0x18]'):
        fails.append(f'jz_num 目标 {t_num:#x} 非 number 块首（mov rcx,[rsi+0x18]）: {at(t_num)}')
    if t_keep != t_done:
        fails.append(f'jz_keep 目标 {t_keep:#x} != jmp 目标 {t_done:#x}')
    else:
        # 落点应是 stage=0x20 写入（mode_done）
        if at(t_keep) != ('mov', 'dword ptr [rsi + 0x30], 0x20'):
            fails.append(f'keep 落点 {t_keep:#x} 非 mode_done（stage=0x20）: {at(t_keep)}')
    print(f'argmode 派发 ✓  0→number@{t_num:#x}  1→keep@{t_keep:#x}  2→zero(fallthrough)@{insns[i+5].address:#x}')

# ---- nosec2 落点 ----
i2 = find_seq(0, [
    ('mov', 'rax, qword ptr [rsi + 0x50]'),
    ('test', 'rax, rax'),
    ('je', None),
    ('mov', 'rcx, qword ptr [rsi + 0x58]'),
    ('mov', 'qword ptr [rax], rcx'),
])
if i2 < 0:
    fails.append('sec restore 序列未找到')
else:
    t2 = int(insns[i2+2].op_str, 16)
    if at(t2) != ('mov', 'rax, qword ptr [rbx + 0x40]'):
        fails.append(f'nosec2 目标 {t2:#x} 非 v4.3 还原块首（mov rax,[rbx+0x40]）: {at(t2)}')
    else:
        print(f'nosec2 → {t2:#x}（v4.3 还原块首）✓')

# ---- v4.5：返回前 eax 重载检查 ----
# swap 路径 ret 前必须是 mov eax,[rsi+0x68]（8B 46 68），且其后不得再写 eax
iret = None
for k, ins in enumerate(insns):
    if ins.mnemonic == 'ret':
        iret = k
        break
if iret is None:
    fails.append('未找到 swap 路径 ret')
else:
    # ret 前的指令序列应为 add rsp,0x28 / pop rsi / pop rbx / ret，再往前是 mov eax,[rsi+0x68]
    tail = insns[max(0, iret-3):iret+1]
    ops = [(i.mnemonic, i.op_str) for i in tail]
    if ops != [('add', 'rsp, 0x28'), ('pop', 'rsi'), ('pop', 'rbx'), ('ret', '')] and ops != [('add', 'rsp, 0x28'), ('pop', 'rsi'), ('pop', 'rbx'), ('ret', None)]:
        fails.append(f'swap 路径尾部非预期: {ops}')
    else:
        e = insns[iret-4]
        if (e.mnemonic, e.op_str) != ('mov', 'eax, dword ptr [rsi + 0x68]'):
            fails.append(f'ret 前 4 条非 eax 重载: {e.mnemonic} {e.op_str}')
        else:
            # 重载之后到 ret 之间不得再写 eax
            for i in insns[iret-3:iret]:
                if i.op_str.startswith('eax') and i.mnemonic not in ('pop',):
                    fails.append(f'eax 重载后被覆写: {i.mnemonic} {i.op_str}')
    print('v4.5 eax 重载 ✓' if not fails else '')

# ---- 零修正跳转残留 + 长度 ----
for ins in insns:
    if ins.mnemonic in ('jmp', 'je', 'jne') and ins.op_str == '0x1000':
        fails.append(f'零目标跳转 @ {ins.address:#x}')
if len(sc) >= 0x400:
    fails.append('长度超限')

print('OK ✓ 全部断言通过' if not fails else 'FAIL:\n  ' + '\n  '.join(fails))
sys.exit(0 if not fails else 1)
