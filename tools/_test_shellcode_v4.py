# -*- coding: utf-8 -*-
# _test_shellcode_v4.py — build_shellcode_v4 提取式单测
# 从 flash_tap.py 提取函数源码（模块顶层有 OpenProcess，不能直接 import），
# 构造伪 code_page 构建 shellcode，用 capstone 逐指令反汇编验证：
#   1. 栈平衡（push×2 + sub 0x28 ⇔ add 0x28 + pop×2，两条出口对称）
#   2. 分支目标（jne/je 都落在 .pass 序列起点）
#   3. imm64（cmd_block 地址）正确嵌入
#   4. 关键偏移（L+0x40 / ci+8 / func+0x18/0x20/0x30/0x38 / closure+0x30）
# 用法：python _test_shellcode_v4.py
import ast, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

SRC = 'flash_tap.py'

def extract_fn(path, name):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    raise SystemExit(f'函数 {name} 未找到')

src = extract_fn(SRC, 'build_shellcode_v4')
CB_OFF = 0x200
code_page = 0x0000021A10000000
ns = {'struct': struct, 'CB_OFF': CB_OFF, 'SENTINEL': b'PbTap5v4'}
exec(src, ns)
sc = ns['build_shellcode_v4'](code_page)
cb = code_page + CB_OFF

md = Cs(CS_ARCH_X86, CS_MODE_64)
insns = list(md.disasm(sc, 0))
print(f'[+] shellcode {len(sc)}B，反汇编 {len(insns)} 条指令：')
for i in insns:
    print(f'  {i.address:04x}  {i.bytes.hex():<24s} {i.mnemonic} {i.op_str}')

errors = []

# 1. 指令级语义校验
def expect(addr, mnem, opstr=''):
    for i in insns:
        if i.address == addr:
            if i.mnemonic != mnem or (opstr and i.op_str != opstr):
                errors.append(f'@{addr:#x}: 应为 {mnem} {opstr}，实际 {i.mnemonic} {i.op_str}')
            return
    errors.append(f'@{addr:#x}: 未找到指令')

by_addr = {i.address: (i.mnemonic, i.op_str) for i in insns}

# 2. imm64（movabs rsi, cb）校验
found_cb = False
for i in insns:
    if i.mnemonic == 'movabs' and i.op_str == f'rsi, {cb:#x}':
        found_cb = True
if not found_cb:
    errors.append(f'movabs rsi, {cb:#x} (imm64) 未找到')

# 3. 分支目标：4×rel32 到 .pass（mov rcx,rbx），2×rel8 到 .nosec（gate 清零/还原路径）
branches = [(i.address, i.mnemonic, i.op_str) for i in insns if i.mnemonic in ('jne', 'je')]
pass_starts = [insns[-6].address]
if len(branches) != 6:
    errors.append(f'分支数 {len(branches)}（应 6：4×rel32 到 .pass + 2×rel8 到 .nosec）')
for addr, mnem, op in branches:
    tgt = int(op, 0)
    if tgt not in pass_starts:
        # .nosec 落点：'mov rcx,[rsi+0x10]'（call 前 target 重载）与 stage=0x21 写入处
        is_nosec = any(
            i.address == tgt and i.op_str in ('rcx, qword ptr [rsi + 0x10]', 'dword ptr [rsi + 0x30], 0x21')
            for i in insns)
        if not is_nosec:
            errors.append(f'@{addr:#x} {mnem} 目标 {tgt:#x} 既非 .pass 也非 .nosec')

# 4. 栈平衡：入口 push rbx, push rsi, sub 0x28；两出口各 add 0x28 + pop rsi + pop rbx
seq = [(i.mnemonic, i.op_str) for i in insns]
assert seq[0] == ('push', 'rbx') and seq[1] == ('push', 'rsi'), '入口 push 序列错'
assert seq[2] == ('sub', 'rsp, 0x28'), '入口 sub rsp 序列错'
# 出口 1（换柱返回）与出口 2（.pass 透传）
tails = []
cur = []
for m, o in seq:
    if m == 'ret':
        tails.append(('ret', list(cur))); cur = []
    elif m == 'jmp' and o == 'rax':
        tails.append(('jmp', list(cur))); cur = []
    else:
        cur.append((m, o))
exit_balance = [( 'add', 'rsp, 0x28'), ('pop', 'rsi'), ('pop', 'rbx')]
if len(tails) != 2:
    errors.append(f'出口数 {len(tails)}（应 2）')
else:
    for name, body in tails:
        if body[-3:] != exit_balance:
            errors.append(f'{name} 出口栈不平衡: {body[-3:]}')
    if tails[0][0] != 'ret':
        errors.append('出口 1 应为 ret（换柱返回）')
    if tails[1][0] != 'jmp':
        errors.append('出口 2 应为 jmp rax（.pass 透传）')

# 5. 关键数据流校验（在反汇编文本中匹配）
text = '\n'.join(f'{i.mnemonic} {i.op_str}' for i in insns)
for pat, desc in [
    (f'rax, qword ptr [rbx + 0x40]', 'L->ci = [rbx+0x40]'),
    (f'rdx, qword ptr [rax + 8]', 'ci->func = [ci+8]'),
    ('eax, byte ptr [rdx + 0x20]', '哨兵: arg1.tt 读取'),
    ('eax, 0xf', '哨兵: tt 掩码'),
    ('eax, 4', '哨兵: tt==TString'),
    ('rax, qword ptr [rdx + 0x18]', '哨兵: arg1.value = TString*'),
    ('rcx, 0x3476357061546250', '哨兵: movabs MAGIC（PbTap5v4）'),
    ('qword ptr [rax + 0x20], rcx', '哨兵: TString data 前字节比较'),
    ('qword ptr [rsi]', '计数++（哨兵命中帧）'),
    ('qword ptr [rdx], rcx', 'func.value.gc = target'),
    (f'rcx, qword ptr [rsi + 0x18]', 'arg 位型'),
    (f'qword ptr [rdx + 0x18], rcx', 'arg1.value 写入'),
    (f'qword ptr [rdx + 0x20], 3', 'arg1.tt=number'),
    (f'qword ptr [rdx + 0x30], 0', 'arg2.value=nil'),
    (f'qword ptr [rdx + 0x38], 0', 'arg2.tt=nil'),
    (f'rax, qword ptr [rcx + 0x30]', '目标 c.f = [closure+0x30]'),
    (f'dword ptr [rsi + 0x30], 0x20', 'stage=0x20'),
    (f'dword ptr [rsi + 0x30], 0x21', 'stage=0x21'),
    (f'qword ptr [rsi + 0x20], 1', 'done=1'),
    (f'rax, qword ptr [rsi + 0x48]', 'orig c.f'),
    (f'rax, qword ptr [rbx + 0xe0]', 'sec_ctx = [L+0xE0]'),
    ('qword ptr [rax], 0', 'secure gate 清零'),
    (f'[rax], rcx', 'secure gate 还原'),
    ('call rax', 'call 目标 c.f'),
]:
    if pat not in text:
        errors.append(f'缺少关键指令: {desc} ({pat})')

# 5.1 哨兵先行：movzx(arg1.tt) 必须在清 flag 之前（命令不被非哨兵帧消费）
idx_tt = text.find('eax, byte ptr [rdx + 0x20]')
idx_clr = text.find('byte ptr [rsi + 8], 0')
if not (0 <= idx_tt < idx_clr):
    errors.append('哨兵 tt 校验未在清 flag 之前（顺序错）')

# 6. call rax 前栈对齐：push(8)+push(8)+sub 0x28(40) → entry%16=8-16-8 → 0 ✓
# 静态推导：入口 rsp%16=8，两条 push 后 =8，sub 0x28 后 =0。已由序列保证，无运行时验证需求。

print()
if errors:
    print('[FAIL]')
    for e in errors:
        print('  ' + e)
    sys.exit(1)
print(f'[PASS] shellcode {len(sc)}B 全部校验通过（imm64/分支/栈平衡/数据流）')
