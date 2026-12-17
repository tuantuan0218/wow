# -*- coding: utf-8 -*-
# _verify_v46.py — build_shellcode_v4 v4.6 离线验证（不需游戏进程）
# 1) exec flash_tap.py（宿主=本 python 进程，CMD=nosuch 走 else 打印）
# 2) build_shellcode_v4 构造 → 长度/特征断言 + capstone 全量反汇编
# 3) 校验所有 rel8/rel32 跳转目标都落在合法指令边界上（分支绑定正确性）
import sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = ['flash_tap.py', str(os.getpid()), 'nosuch']
src = open(os.path.join(HERE, 'flash_tap.py'), encoding='utf-8').read()
# 顶层 find_L 读真进程；本 python 进程没有 Lua VM——替假 L（nosuch 命令不触达）
src = src.replace("L = find_L()\nassert L, 'L 未找到（角色可能未进世界）'",
                  "L = 0x1234")
ns = {'__name__': 'flash_tap_verify',
      '__file__': os.path.join(HERE, 'flash_tap.py')}  # flash_tap 顶层用 __file__ 定位脚本目录
exec(compile(src, 'flash_tap.py', 'exec'), ns)

sc = ns['build_shellcode_v4'](0x7ff600000000)
print(f'shellcode 长度: {len(sc)}B（上限 0x400={0x400}）')
assert len(sc) < 0x400, '超限'

# ── 关键指令特征存在性 ──
assert b'\x48\xc7\x42\x20\x44\x00\x00\x00' in sc, 'mode_str tt=0x44（ctb|4）缺失'
assert b'\x48\xc7\x42\x20\x03\x00\x00\x00' in sc, 'mode_num tt=3 缺失'
assert sc.count(b'\x48\x8d\x4a\x30') == 1, 'top=func+0x30（1参）缺失'
assert sc.count(b'\x48\x8d\x4a\x18') == 1, 'top=func+0x18（0参）缺失'

# ── capstone 全量反汇编 + 跳转目标合法性 ──
import capstone
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
ins = list(md.disasm(sc, 0))
starts = {i.address for i in ins}
total_len = sum(i.size for i in ins)
assert total_len == len(sc), f'反汇编不完整: {total_len}/{len(sc)}'
n_rel8_jmp = 0
n_rel8_je = 0
for i in ins:
    if i.mnemonic not in ('je', 'jmp'):
        continue
    if not i.op_str.startswith('0x'):
        continue          # jmp rax 等寄存器目标：跳过
    tgt = int(i.op_str, 16)
    assert tgt in starts, f'跳转目标未落在指令边界: {i.address:#x} → {tgt:#x}'
    if i.mnemonic == 'jmp' and i.size == 2:
        n_rel8_jmp += 1
    if i.mnemonic == 'je' and i.size == 2:
        n_rel8_je += 1
print(f'反汇编 {len(ins)} 条指令，全部跳转目标落在指令边界 ✓')
assert n_rel8_je == 5, f'rel8 je 应 5 条（3 mode + 2 nosec），实得 {n_rel8_je}'
# jmp_done1/jmp_done2 = 2 条 rel8 jmp
assert n_rel8_jmp == 2, f'rel8 jmp 应 2 条（jmp_done1/2），实得 {n_rel8_jmp}'
print('[OK] v4.6 shellcode 离线验证全部通过')
