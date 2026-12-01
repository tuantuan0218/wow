# -*- coding: utf-8 -*-
# _disasm_probe.py — 纯只读内存反汇编诊断（无写入/无注入/无 spawn）
# 目标：判断若干 WoW API 实现是否为空壳 stub，并解析 0x6965e0 共享 thunk。
#
# 只使用：OpenProcess(0x0410 QUERY_INFORMATION|VM_READ) / ReadProcessMemory /
#         EnumProcessModulesEx / GetModuleInformation
#
# 用法: I:\Python314\python.exe _disasm_probe.py 28148
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import capstone

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- 只读句柄 ----------------
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
ACCESS = PROCESS_QUERY_INFORMATION | PROCESS_VM_READ   # 0x0410，纯只读

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.CloseHandle.argtypes = [ctypes.c_void_p]

h = k32.OpenProcess(ACCESS, False, PID)
if not h:
    raise SystemExit('OpenProcess(0x0410) 失败 err=%d —— 进程已退出或无权限' % ctypes.get_last_error())


def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p),
                    ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
    if not psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods),
                                      ctypes.byref(need), 3):
        raise SystemExit('EnumProcessModulesEx 失败 err=%d' % ctypes.get_last_error())
    assert mods[0], 'mods[0] 空——进程已死？'
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll, mi.SizeOfImage


BASE, IMGSIZE = module_base()
print('PID=%d  BASE=0x%016x  SizeOfImage=0x%x' % (PID, BASE, IMGSIZE))


def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0


def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None


# ---------------- capstone ----------------
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = False
md.syntax = capstone.CS_OPT_SYNTAX_INTEL

# ---------------- 名字表 ----------------
API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))


def rva_of(name):
    v = API.get(name)
    if v is None:
        return None
    return int(v, 16) if isinstance(v, str) else int(v)


def disasm(va, max_bytes=256, max_insns=None):
    data = rd(va, max_bytes)
    if not data:
        return [], 0
    out = []
    for i in md.disasm(data, va):
        out.append(i)
        if max_insns and len(out) >= max_insns:
            break
    return out, len(data)


def hexs(b):
    return ' '.join('%02x' % x for x in b[:16])


def is_ret(mn):
    return mn.startswith('ret')


def is_term(mn):
    return mn.startswith('ret') or mn.startswith('jmp') or mn in ('ud2', 'int3', 'hlt')


TARGETS = [
    ('SitStandOrDescendStart', '重点'),
    ('CastSpellByID', '重点'),
    ('CastSpell', '重点'),
    ('TargetLastEnemy', '重点'),
    ('SpellStopCasting', ''),
    ('issecurevariable', ''),
    ('forceinsecure', ''),
    ('UnitHealth', '对照组'),
    ('GetTime', '对照组'),
    ('strfind', '对照组'),
]

print('\n' + '=' * 108)
print('步骤 1 — 目标函数反汇编（256 字节，x86-64 Intel）')
print('=' * 108)

SUMMARY = {}

for name, tag in TARGETS:
    rva = rva_of(name)
    print('\n' + '-' * 108)
    if rva is None:
        print('[%s] %s  →  api_full_map.json 中未找到' % (tag or '-', name))
        SUMMARY[name] = ('MISSING', None, [], '')
        continue
    va = BASE + rva
    raw = rd(va, 256)
    insns, got = disasm(va, 256)
    print('[%s] %s' % (tag or '-', name))
    print('  RVA=0x%x  VA=0x%016x  读到 %d 字节  反汇编 %d 条' % (rva, va, got, len(insns)))
    print('  原始字节: %s' % hexs(raw))

    if not insns:
        print('  <无法反汇编>')
        SUMMARY[name] = ('UNREADABLE', rva, [], '')
        continue

    # 位置信息：每条指令在函数内的偏移
    pos = []
    for i in insns:
        pos.append((i.address - va, i.mnemonic, i.op_str, i.size))

    # (b) 前 40 条
    print('  --- 前 %d 条指令 ---' % min(40, len(pos)))
    for off, mn, ops, sz in pos[:40]:
        mark = '   <== RET' if is_ret(mn) else ''
        print('   +0x%03x  %-22s %s%s' % (off, mn, ops, mark))

    # (c) ret 位置统计
    rets = [(off, mn, ops) for off, mn, ops, sz in pos if is_ret(mn)]
    print('  --- ret 统计（256 字节线性区间内）---')
    if rets:
        for off, mn, ops in rets:
            print('   ret @ +0x%02x  (%s %s)' % (off, mn, ops))
    else:
        print('   （256 字节内未出现 ret —— 可能是长函数或被截断）')

    # 判定
    first = pos[0]
    verdict = []
    early_ret = [r for r in rets if r[0] <= 20]
    if early_ret:
        # 排除"第一个 jmp thunk"单独归类
        verdict.append('疑似 STUB（+0x%x 处极早 ret）' % early_ret[0][0])
    # 常量返回
    if len(rets) == 1 and rets[0][0] <= 20:
        body = pos[:1]
        pre = [p for p in pos if p[0] < rets[0][0]]
        mns = [p[1] for p in pre]
        if any(m in ('mov', 'xor', 'or') for m in mns) and len(pre) <= 4:
            verdict.append('常量返回（唯一 ret 前仅 %d 条指令: %s）'
                           % (len(pre), '; '.join('%s %s' % (p[1], p[2]) for p in pre)))
    if not rets and pos[0][1] == 'jmp':
        verdict.append('纯 jmp thunk → %s' % pos[0][2])
    if not verdict:
        verdict.append('非 stub（函数体正常展开）')
    # 附加：首条是否 jmp 出去
    note = ''
    if pos[0][1] in ('jmp',):
        note = '首条即 jmp %s' % pos[0][2]

    print('  --- 判定 ---')
    print('   判定: %s' % ' / '.join(verdict))
    if note:
        print('   附加: %s' % note)
    SUMMARY[name] = (' / '.join(verdict), rva, pos, '; '.join('%s %s' % (m, o) for _, m, o, _ in pos[:6]))

# ---------------- 步骤 2：0x6965e0 包装器 ----------------
print('\n' + '=' * 108)
print('步骤 2 — 共享 thunk 0x6965e0（CastSpellByID/TakeInboxItem/BuyMerchantItem/... 共用）')
print('=' * 108)
TH = 0x6965e0
tva = BASE + TH
raw = rd(tva, 256)
insns, got = disasm(tva, 256, max_insns=60)
print('  RVA=0x%x  VA=0x%016x  读到 %d 字节  反汇编 %d 条' % (TH, tva, got, len(insns)))
print('  原始字节: %s' % ' '.join('%02x' % x for x in raw[:48]))
print('  --- 前 60 条指令 ---')
for i in insns:
    off = i.address - tva
    mark = '   <== RET' if is_ret(i.mnemonic) else ''
    print('   +0x%03x  %-22s %s%s' % (off, i.mnemonic, i.op_str, mark))

# 关键字节分析
print('  --- 关键常量检查 ---')
seq = raw
for pat, desc in [(b'\xed\xd8\xff\xff', '-10003 (0xFFFFD8ED) 32 位立即数'),
                  (b'\xed\xd8\xff\xff\xff\xff\xff\xff', '-10003 64 位立即数'),
                  (b'\x8b\x81', 'mov eax,[rcx+disp32]'),
                  (b'\x48\x8b\x81', 'mov rax,[rcx+disp32]'),
                  (b'\x8b\x49', 'mov ecx,[rcx+disp8]'),
                  (b'\x48\x8b\x49', 'mov rcx,[rcx+disp8]'),
                  (b'\xff\xe0', 'jmp rax'),
                  (b'\xff\xd0', 'call rax'),
                  (b'\xff\x25', 'jmp [rip+disp32]'),
                  (b'\xff\x15', 'call [rip+disp32]')]:
    idx = seq.find(pat)
    print('   %-34s %s' % (desc, 'found @ +0x%x' % idx if idx >= 0 else 'not found'))

# 前 60 条的 call/jmp 目标
print('  --- call/jmp 目标 ---')
for i in insns:
    if i.mnemonic in ('call', 'jmp') or is_ret(i.mnemonic):
        print('   +0x%03x  %-6s %s' % (i.address - tva, i.mnemonic, i.op_str))

# ---------------- 步骤 3：全表 stub 统计 ----------------
print('\n' + '=' * 108)
print('步骤 3 — 全表 stub 统计（每函数读 16 字节）')
print('=' * 108)


def scan_prefix(va):
    """返回 (前16字节内是否有 ret, 反汇编前缀列表, 原始字节)"""
    data = rd(va, 16)
    if not data:
        return None, [], b''
    found = None
    used = 0
    for i in md.disasm(data, va):
        used += i.size
        if is_ret(i.mnemonic):
            found = i.address - va
            break
        if used >= 16:
            break
    return found, data, data


total = 0
stub = []
unread = 0
for name, rv in API.items():
    try:
        rva = int(rv, 16) if isinstance(rv, str) else int(rv)
    except Exception:
        continue
    total += 1
    va = BASE + rva
    r, data, _ = scan_prefix(va)
    if r is None:
        if not data:
            unread += 1
        continue
    stub.append((name, rva, r))

print('  条目总数: %d' % total)
print('  读取失败: %d' % unread)
print('  16 字节内出现 ret (疑似 stub): %d' % len(stub))
print('  比例: %.1f%%' % (100.0 * len(stub) / max(1, total - unread)))

print('\n  --- 全部疑似 stub（按 RVA 排序，前 60）---')
for name, rva, off in sorted(stub, key=lambda x: x[1])[:60]:
    print('   %-42s RVA=0x%-9x ret@+0x%x' % (name, rva, off))

# 按模块地址分区聚类（判断是不是集中在某个区域=数据/新式 stub 区）
print('\n  --- 疑似 stub 的 RVA 分布（按 64KB 页聚类）---')
pages = {}
for name, rva, off in stub:
    pages.setdefault(rva >> 16, []).append(name)
for pg in sorted(pages, key=lambda p: -len(pages[p]))[:12]:
    print('   0x%x0000-0x%xffff: %d 个  e.g. %s'
          % (pg, pg, len(pages[pg]), ', '.join(pages[pg][:6])))

# ---------------- 汇总表 ----------------
print('\n' + '=' * 108)
print('汇总')
print('=' * 108)
for name, tag in TARGETS:
    v, rva, _, head = SUMMARY.get(name, ('?', None, None, ''))
    print('  %-24s %-8s RVA=%-12s %s' % (name, tag, ('0x%x' % rva) if rva else 'MISSING', v))
print('\n  只读完成，未进行任何写入。')
