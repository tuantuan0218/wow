# -*- coding: utf-8 -*-
# hook_hunt2.py — 字节级预筛版 hook 狩猎
# 1. RPM 读 .text，regex 扫 byte 访问 [reg+disp8] disp8∈{0x78..0x81}（hookmask/allowhook/status 候选）
# 2. 命中点 ±0x60 反汇编上下文
# 3. 与 hook_hunt.json 的 call_ind 交叉
# 用法：python hook_hunt2.py <pid> [L_hex]
import ctypes, ctypes.wintypes as wt, struct, sys, json, re, bisect
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
L_MAIN = int(sys.argv[2], 16) if len(sys.argv) > 2 else None

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
print(f'BASE = {BASE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

def disasm_range(data, base):
    out = []
    off = 0
    n = len(data)
    while off < n:
        prev = off
        got = False
        for ins in md.disasm(data[off:], base + off):
            got = True
            out.append((ins.address, f'{ins.mnemonic} {ins.op_str}'))
            off = ins.address + ins.size - base
        if off <= prev or not got:
            off = prev + 1
    return out

# ---------- 字节级 pattern：byte 访问 [reg+disp8], disp8∈0x78..0x81 ----------
# movzx r32, byte [reg+d8]:   (41)? 0F B6 [40-47] d8
# mov r8, byte [reg+d8]:      (41)? 8A [40-47] d8  / (40|41|44|45) 前缀变体
# test byte [reg+d8], imm8:   (41)? F6 [40-47] d8 imm8
# cmp byte [reg+d8], imm8:    (41)? 80 [78-7F] d8 imm8
PATS = [
    ('movzx', re.compile(rb'(?:\x41)?\x0f\xb6[\x40-\x47][\x78-\x81]')),
    ('mov_r8', re.compile(rb'(?:\x41)?\x8a[\x40-\x47][\x78-\x81]')),
    ('test_b', re.compile(rb'(?:\x41)?\xf6[\x40-\x47][\x78-\x81]')),
    ('cmp_b', re.compile(rb'(?:\x41)?\x80[\x78-\x7f][\x78-\x81]')),
]
D8S = set(range(0x78, 0x82))

TEXT_RVA, TEXT_SIZE = 0x1000, 0x44d52ec
hits = []  # (rva, kind)
CHUNK = 16 * 1024 * 1024
for chunk_off in range(0, TEXT_SIZE, CHUNK):
    clen = min(CHUNK, TEXT_SIZE - chunk_off)
    data = rd(BASE + TEXT_RVA + chunk_off, clen)
    if not data:
        continue
    for kind, pattern in PATS:
        start = 0
        while True:
            mm = pattern.search(data, start)
            if not mm:
                break
            rva = TEXT_RVA + chunk_off + mm.start()
            # disp8 就是命中字节 +1（movzx/mov/test）或 +1（cmp: modrm 后）
            hits.append((rva, kind, mm.group()))
            start = mm.start() + 1
    print(f'  chunk {chunk_off:#x}: hits={len(hits)}', file=sys.stderr)

print(f'\n=== byte 访问 [reg+disp8 0x78..0x81] 命中 {len(hits)} ===')
# 去重相邻（同一指令多前缀重复）
for rva, kind, raw in hits:
    print(f'  {rva:#x} [{kind}] {raw.hex()}')

# ---------- 命中点上下文反汇编 ----------
print('\n=== 上下文（命中点 -0x40 .. +0x60）===')
seen = set()
for rva, kind, raw in hits:
    lo = rva - 0x40
    d = rd(BASE + lo, 0xa0)
    ins_list = disasm_range(d, lo)
    lines = [f'  {a:#x}: {s}' for a, s in ins_list if abs(a - rva) <= 0x60]
    key = tuple(lines)
    if key in seen:
        continue
    seen.add(key)
    print(f'\n--- {rva:#x} [{kind}] ---')
    for a, s in ins_list:
        if abs(a - rva) <= 0x60:
            mark = ' <==' if a <= rva < a + 0 and a == (rva if False else a) and False else ''
            print(f'  {a:#x}: {s}' + (' <== 命中' if a == rva else ''))

# ---------- 与 hook_hunt.json 的 call_ind 交叉 ----------
try:
    call_ind = json.load(open('hook_hunt.json'))['call_ind']
    call_addrs = sorted(a for a, _ in call_ind)
    print('\n=== 交叉：byte 命中 ±0x100 内有 call [reg+disp] ===')
    for rva, kind, raw in hits:
        i = bisect.bisect_left(call_addrs, rva)
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(call_addrs) and abs(call_addrs[j] - rva) <= 0x100:
                print(f'  byte@{rva:#x} [{kind}]  <== call@{call_addrs[j]:#x}')
except FileNotFoundError:
    pass
