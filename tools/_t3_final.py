# -*- coding: utf-8 -*-
# _t2_ff15.py — Unicorn 验证：R8=0x699af2（FF15 6B call 形态）+ 界改后 + 真表
import json, struct, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import unicorn
import unicorn.x86_const as xc
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

VBASE = 0x7ff700000000
DUMP = r'D:\tdsh\wow\tools\_runscript_text.bin'
FUNC_RVA = 0x12fd970
FUNC_END = 0x12fe05e

with open(DUMP, 'rb') as f:
    meta = json.loads(f.readline())
    blob = f.read()
LO = meta['lo']

md = Cs(CS_ARCH_X86, CS_MODE_64)


def dis_one(rva):
    off = rva - LO
    ins = next(md.disasm(blob[off:off + 16], rva), None)
    return f'{ins.mnemonic} {ins.op_str}' if ins else '(bad)'


st = json.load(open(r'D:\tdsh\wow\flash_tap_state.json', encoding='utf-8'))
BASE = st['gadget1'] - 0x431d85d

# 真表
import ctypes
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, st['pid'])


def rd_live(rva, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(BASE + rva), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]


region = rd_live(0x193000, 0xB000)

RET = 0x699af1  # FF15 6B call @0x699aeb → R8=0x699af1（绑定实证通过点）

s = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64)
trace, div_hits = [], []


def map_at(rva, data):
    pg = 0x1000
    va = VBASE + rva
    s_pg = va & ~(pg - 1)
    e = (va + len(data) + pg - 1) & ~(pg - 1)
    try:
        s.mem_map(s_pg, e - s_pg)
    except Exception:
        pass
    s.mem_write(va, data)


map_at(LO, blob)
STACK = 0x7ff000000000
s.mem_map(STACK, 0x100000)
rsp = STACK + 0x80000
# caller 形态：FF15 call @RET-6 → R8=RET；[R8-6]=FF 15 → gate2a FF/2 ✓
# RET=0x699af2 是【真实绝对地址】（无 VBASE——低地址伪装页），caller 页直接 map 0x699000
try:
    s.mem_map(0x699000, 0x1000)
except Exception:
    pass
s.mem_write(RET - 6, b'\xff\x15\x0e\x00\x00\x00')  # call [rip+0xE] → 0x699b00 槽
s.mem_write(RET + 7, struct.pack('<Q', BASE + FUNC_RVA))  # 槽=RunScript 绝对地址
s.mem_write(rsp, struct.pack('<Q', RET))
# 界改后
s.mem_write(VBASE + 0x12fd9c4, b'\x90'*5)
s.mem_write(VBASE + 0x12fd9f8, b'\x90'*5)
s.mem_write(VBASE + 0x12fda2a, b'\x90'*5)
s.mem_write(VBASE + 0x12fdacc, b'\x90'*5)
s.mem_write(VBASE + 0x12fdad8, b'\x90'*5)
for slot_rva, val in ((0x540e778, 1), (0x540e780, 0xFFFFFFFF)):
    spg = (VBASE + slot_rva) & ~0xFFF
    try:
        s.mem_map(spg, 0x1000)
    except Exception:
        pass
    s.mem_write(VBASE + slot_rva, struct.pack('<Q', val))

for r in ('RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RBP', 'R8', 'R10', 'R12', 'R13', 'R14', 'R15'):
    s.reg_write(getattr(xc, 'UC_X86_REG_' + r), 0)
s.reg_write(xc.UC_X86_REG_RSP, rsp)
s.reg_write(xc.UC_X86_REG_RCX, 0x1111000)
s.reg_write(xc.UC_X86_REG_R8, RET)  # ★R8 = RET（FF15 形态）
s.reg_write(xc.UC_X86_REG_R9, 1)    # 界改后（从槽装载的值——模拟用寄存器）
s.reg_write(xc.UC_X86_REG_R11, 1 + 0xFFFFFFFF)

done = None
STOP_AT_CONT = False


def hk(uc_, address, size, ud):
    global done
    rva = address - VBASE
    trace.append(rva)
    if rva in (0x12fdfce, 0x12fde9a):
        div_hits.append(rva)
    if 0x12fdf4a <= rva < 0x12fdf88:
        done = 'PASS'
        uc_.emu_stop()
    if len(trace) > 20000:
        done = 'limit'
        uc_.emu_stop()


def hk_um(uc_, access, address, size, value, ud):
    pg = address & ~0xFFF
    try:
        uc_.mem_map(pg, 0x1000)
    except Exception:
        pass
    # 真表灌入
    if (VBASE + 0x193000) <= pg < VBASE + 0x19E000:
        off = pg - (VBASE + 0x193000)
        chunk = region[off:off + 0x1000]
        if chunk:
            uc_.mem_write(pg, chunk)
    return True


s.hook_add(UC_HOOK_CODE, hk)
s.hook_add(UC_HOOK_MEM_UNMAPPED, hk_um)
err = None
try:
    s.emu_start(VBASE + FUNC_RVA, VBASE + 0x12ff000, timeout=10_000_000, count=100000)
except Exception as e:
    err = repr(e)
verdict = done or ('DIV@%#x' % div_hits[0] if div_hits else f'stop@{s.reg_read(xc.UC_X86_REG_RIP) - VBASE:#x}')
print(f'R8=0x{RET:x}（FF15 形态）+ 界改后 + 真表 → {verdict}  steps={len(trace)} err={err}')
fn = [i for i, r in enumerate(trace) if 0x12fd000 <= r < 0x12ff000]
print('函数区 trace 条数:', len(fn), '最后 idx:', fn[-1] if fn else None)
if fn:
    for rva in trace[fn[-1]-10:fn[-1]+15]:
        ins = next(md.disasm(blob[rva-LO:rva-LO+16], rva), None) if 0x12fd170 <= rva < 0x12fe85e else None
        print(f'  {rva:#x}: ' + (f'{ins.mnemonic} {ins.op_str}' if ins else 'OUT'))
for rva in trace[-25:]:
    ins = next(md.disasm(blob[rva-LO:rva-LO+16], rva), None)
    print(f'  {rva:#x}: ' + (f'{ins.mnemonic} {ins.op_str}' if ins else '(bad)'))
print('PASS' if verdict == 'PASS' else 'FAIL')
