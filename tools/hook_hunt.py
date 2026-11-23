# -*- coding: utf-8 -*-
# hook_hunt.py — 验证 hook 机制存在性：扫 .text 找 luaD_callhook / hookmask 检查
# 思路：
#  1. 全 .text 活体反汇编（断流续扫），找 byte 访问 [reg+0x78..0x81]（hookmask/allowhook/status 候选偏移）
#  2. 找 call [reg+disp] 间接调用（hook(L,&ar) 形态）
#  3. 交叉：同一 256B 窗口内同时有 hookmask 字节测试 + 间接调用的函数 = luaD_callhook 候选
#  4. 顺带读主 VM L 的 0x60..0xa0 区域现场值
# 用法：python hook_hunt.py <pid> [L_hex]
import ctypes, ctypes.wintypes as wt, struct, sys, json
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

# ---------- 1. 读 L 现场：0x60..0xa0 ----------
if L_MAIN:
    print('\n=== L 现场 dump（0x60..0xa0）===')
    d = rd(L_MAIN + 0x60, 0x40)
    for i in range(0, 0x40, 8):
        v = struct.unpack_from('<Q', d, i)[0] if len(d) >= i + 8 else 0
        print(f'  L+{0x60+i:#05x} = {v:#x}')

# ---------- 2. 全 .text 扫描（断流续扫）----------
TEXT_RVA, TEXT_SIZE = 0x1000, 0x44d52ec
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

HOOK_OFFS = set(range(0x78, 0x82))  # 0x78..0x81 覆盖 nCcalls..status 邻域

def disasm_all(data, base):
    """capstone 生成器遇 invalid 指令会静默断流；逐条续扫。"""
    off = 0
    n = len(data)
    while off < n:
        prev = off
        got = False
        for ins in md.disasm(data[off:], base + off):
            got = True
            yield ins
            off = ins.address - base + ins.size
        if off <= prev or not got:
            off = prev + 1

byte_hits = []   # byte [reg+off] 访问, off in HOOK_OFFS
call_ind = []    # call [reg+disp] 间接调用

CHUNK = 8 * 1024 * 1024
for chunk_off in range(0, TEXT_SIZE, CHUNK):
    clen = min(CHUNK, TEXT_SIZE - chunk_off)
    data = rd(BASE + TEXT_RVA + chunk_off, clen)
    if not data:
        print(f'  ...chunk {chunk_off:#x} READ FAIL', file=sys.stderr)
        continue
    consumed = 0
    for ins in disasm_all(data, TEXT_RVA + chunk_off):
        consumed = ins.address + ins.size - (TEXT_RVA + chunk_off)
        m = ins.mnemonic
        op = ins.op_str
        opl = op.lower()
        # byte 访问（movzx/test/cmp/mov reg8）with disp 0x78..0x81
        if m in ('movzx', 'test', 'cmp', 'mov'):
            if '[' in opl and any(f'+{o:#x}]' in opl for o in HOOK_OFFS):
                byte_hits.append((ins.address, f'{m} {op}'))
        if m == 'call':
            if opl.startswith('qword ptr [') and opl.endswith(']'):
                call_ind.append((ins.address, op))
    print(f'  ...chunk {chunk_off:#x} consumed {consumed:#x}/{clen:#x} byte_hits={len(byte_hits)} call_ind={len(call_ind)}', file=sys.stderr)

total_byte = len(byte_hits)
total_call = len(call_ind)
print(f'\n=== byte 访问命中 ({total_byte}) ===')
for a, s in byte_hits[:400]:
    print(f'  {a:#x}: {s}')
if total_byte > 400:
    print(f'  ... 共 {total_byte} 条')

print(f'\n=== call [reg+disp] 间接调用 ({total_call}) ===')
# 只列出 disp<=0x100 的（hook 指针小偏移形态）
small = []
for a, s in call_ind:
    try:
        off = s.rstrip(']').split('+')[-1].strip()
        if int(off, 16) <= 0x100:
            small.append((a, s))
    except (ValueError, IndexError):
        pass
for a, s in small[:200]:
    print(f'  {a:#x}: {s}')

# ---------- 3. 交叉：byte 访问 ±0x100 内有间接调用的 ----------
print('\n=== 交叉命中（hookmask 访问附近有间接调用）===')
call_addrs = sorted(a for a, _ in call_ind)
import bisect
for a, s in byte_hits:
    i = bisect.bisect_left(call_addrs, a)
    for j in (i - 1, i, i + 1):
        if 0 <= j < len(call_addrs) and abs(call_addrs[j] - a) <= 0x100:
            print(f'  byte@{a:#x}: {s}  <== call@{call_addrs[j]:#x}')

json.dump({'byte_hits': byte_hits, 'call_ind': call_ind},
          open('hook_hunt.json', 'w'), indent=1)
print('\n结果已存 hook_hunt.json')
