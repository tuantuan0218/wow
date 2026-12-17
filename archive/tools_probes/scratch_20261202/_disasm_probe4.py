# -*- coding: utf-8 -*-
# _disasm_probe4.py — 递归下降 + 间接跳转扫描 + 入口前填充特征
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL

print('BASE=0x%x' % BASE)

# ---------- A) 0x6965e0 递归下降 ----------
TVA = BASE + 0x6965e0
LIMIT = TVA + 0x400            # 假定函数最大 1KB
seen = set()
targets = []
instr_map = {}
stack = [TVA]
JUNK_LO, JUNK_HI = TVA + 0x82, TVA + 0xd8
indirect = []

while stack:
    a = stack.pop()
    while LIMIT > a >= TVA and a not in seen:
        d = rd(a, 16)
        if not d: break
        g = next(md.disasm(d, a, 1), None)
        if g is None: break
        seen.add(a); instr_map[a] = g
        m = g.mnemonic
        if m in ('call', 'jmp') and g.operands and g.operands[0].type == capstone.x86.X86_OP_IMM:
            tgt = g.operands[0].imm
            if m == 'jmp':
                if TVA <= tgt < LIMIT:
                    targets.append(tgt); stack.append(tgt)
                break
            if TVA <= tgt < LIMIT:
                targets.append(tgt); stack.append(tgt)
        elif m in ('call', 'jmp') and g.operands and g.operands[0].type != capstone.x86.X86_OP_IMM:
            indirect.append((a - TVA, m, g.op_str))
        elif m.startswith('j'):
            tgt = g.operands[0].imm
            targets.append(tgt)
            if TVA <= tgt < LIMIT:
                stack.append(tgt)
        elif m.startswith('ret') or m in ('int3', 'ud2', 'hlt'):
            break
        a += g.size

print('\n== A) 0x6965e0 递归下降：可达指令 %d 条，分支目标 %d 个 ==' % (len(instr_map), len(targets)))
print('  可达区间 +0x%x .. +0x%x' % (min(instr_map) - TVA, max(instr_map) - TVA))
inJunk = sorted(set(t for t in targets if JUNK_LO <= t < JUNK_HI))
print('  落在 +0x82..+0xd8 可疑区的分支目标: %s' % ([hex(t - TVA) for t in inJunk] or '无'))
print('  间接 call/jmp: %s' % (indirect or '无'))
print('  未覆盖的洞（可达 GAP）:')
covered = sorted(instr_map)
prev = None
for a in covered:
    if prev is not None and a - prev > 0:
        pass
    prev = a
# 打印所有可达指令（按地址）
print('\n  --- 递归下降可达指令（按地址，只列 +0x000..+0x180）---')
for a in sorted(instr_map):
    if a - TVA > 0x180: break
    g = instr_map[a]
    tag = '  <==RET' if g.mnemonic.startswith('ret') else ''
    jn = '  ;-> +0x%x' % (g.operands[0].imm - TVA) if g.mnemonic.startswith('j') and g.operands and g.operands[0].type == capstone.x86.X86_OP_IMM else ''
    print('   +0x%03x  %-22s %s%s%s' % (a - TVA, g.mnemonic, g.op_str, jn, tag))

print('\n== B) 0x6965e0 前 0x400 字节内间接跳转字节模式 ==')
blob = rd(TVA, 0x400)
pats = {b'\xff\xd0': 'call rax', b'\xff\xd1': 'call rcx', b'\xff\xd2': 'call rdx',
        b'\xff\xe0': 'jmp rax', b'\xff\xe1': 'jmp rcx', b'\xff\xe2': 'jmp rdx',
        b'\xff\x25': 'jmp [rip+x]', b'\xff\x15': 'call [rip+x]', b'\xff\x20': 'jmp [rax]',
        b'\xff\x50': 'call [rax+x]', b'\xff\x60': 'jmp [rax+x]', b'\x4c\x8b': 'mov r,r'}
for p, nm in pats.items():
    idxs = [('+0x%x' % (i)) for i in range(len(blob) - 1) if blob[i:i+2] == p]
    if idxs: print('   %-14s %s' % (nm, idxs))

print('\n  --- 从 +0xd8 起线性反汇编 40 条（假定此处为真实码）---')
d = rd(TVA + 0xd8, 0x200)
n = 0
for i in md.disasm(d, TVA + 0xd8):
    print('   +0x%03x  %-22s %s%s' % (i.address - TVA, i.mnemonic, i.op_str,
                                      '  <==RET' if i.mnemonic.startswith('ret') else ''))
    n += 1
    if n >= 40 or i.mnemonic.startswith('ret') or i.mnemonic == 'int3': break

print('\n== C) 全表入口前 8 字节填充特征 ==')
API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
clean = dirty = 0
dirtylist = []
for name, v in API.items():
    va = BASE + int(v, 16)
    pre = rd(va - 8, 8)
    if len(pre) < 8: continue
    if all(b == 0xcc for b in pre) or all(b == 0x90 for b in pre) or pre[-1] in (0xc3, 0xc2) or pre[-2:] == b'\xff\xff':
        clean += 1
        continue
    # 判断是否 cc 结尾对齐
    if pre[-1] == 0xcc or pre[-2:] == b'\xcc\xcc':
        clean += 1
        continue
    dirty += 1
    dirtylist.append((name, int(v, 16), pre.hex()))
print('  入口前是 cc/90 填充或上一个函数尾声: %d' % clean)
print('  入口前是随机/加密填充: %d (%.1f%%)' % (dirty, 100.0 * dirty / len(API)))
print('  随机填充样本（前 20）:')
for n, r, hx in dirtylist[:20]:
    print('    %-42s RVA=0x%-9x pre=%s' % (n, r, hx))
pages = {}
for n, r, hx in dirtylist: pages[r >> 20] = pages.get(r >> 20, 0) + 1
print('  按 1MB 段聚类: %s' % {hex(k): v for k, v in sorted(pages.items(), key=lambda x: -x[1])[:10]})

print('\n== D) 关键被调者 ==')
for rva, nm in [(0x3157af0, 'SitStand 冷路径 call'), (0x2c83150, 'SitStand 主 action'),
                (0x6d0e90, 'CastSpell 首个 call'), (0x6d1b80, 'CastSpell call2'),
                (0x2213dc0, 'TargetLastEnemy call')]:
    va = BASE + rva
    print('\n  --- %s  RVA=0x%x ---' % (nm, rva))
    k = 0
    for i in md.disasm(rd(va, 96), va):
        print('     +0x%03x  %-20s %s' % (i.address - va, i.mnemonic, i.op_str))
        k += 1
        if k >= 22: break
