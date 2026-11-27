# -*- coding: utf-8 -*-
# _t1_3piece.py — 三件套 Unicorn 验证：R8=0x699af1（低地址伪装）+ 门1 界改后语义 + caller E8 + 真表
import json, struct, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import unicorn
import unicorn.x86_const as xc
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED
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


class Sim:
    def __init__(self, r9=VBASE + 0x1000, r11=VBASE + 0x1000 + 0x435471c):
        self.uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64)
        self.trace = []
        self.div_hits = []
        self.mem_writes = []
        self.err = None
        self.r9 = r9
        self.r11 = r11

    def run(self, name, ret_abs, l_val=0x1111000):
        uc = self.uc
        page = 0x1000
        start = (VBASE + LO) & ~(page - 1)
        end = (VBASE + LO + len(blob) + page - 1) & ~(page - 1)
        uc.mem_map(start, end - start)
        uc.mem_write(VBASE + LO, blob)
        STACK = 0x7ff000000000
        HEAP = 0x1bb295e0000
        uc.mem_map(STACK, 0x100000)
        uc.mem_map(HEAP, 0x2000)
        rsp = STACK + 0x80000
        uc.mem_write(rsp, struct.pack('<Q', ret_abs))
        # 模拟低地址堆页 caller：R8=0x699af1 → caller E8 @0x699aec（低地址页）
        pg = (ret_abs - 5) & ~0xFFF
        try:
            uc.mem_map(pg, 0x1000)
        except Exception:
            pass
        uc.mem_write(ret_abs - 5, b'\xe8' + struct.pack('<i', FUNC_RVA - (ret_abs & 0xFFFFFFFF) + 5 - 5 if False else FUNC_RVA - (ret_abs - 5)))
        for r in ('RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RBP', 'R8', 'R10', 'R12', 'R13', 'R14', 'R15'):
            uc.reg_write(getattr(xc, 'UC_X86_REG_' + r), 0)
        uc.reg_write(xc.UC_X86_REG_RSP, rsp)
        uc.reg_write(xc.UC_X86_REG_RCX, l_val)
        uc.reg_write(xc.UC_X86_REG_R8, ret_abs)
        uc.reg_write(xc.UC_X86_REG_R9, self.r9)
        uc.reg_write(xc.UC_X86_REG_R11, self.r11)
        # .data 槽（改后语义）
        for slot_rva, val in ((0x540e778, 1), (0x540e780, 0xFFFFFFFF)):
            spg = (VBASE + slot_rva) & ~0xFFF
            try:
                uc.mem_map(spg, 0x1000)
            except Exception:
                pass
            uc.mem_write(VBASE + slot_rva, struct.pack('<Q', val))
        sim = self

        def hk_code(uc_, address, size, ud):
            rva = address - VBASE
            if len(sim.trace) > 100000:
                uc_.emu_stop()
                return
            sim.trace.append(rva)
            if rva in (0x12fdfce, 0x12fde9a):
                sim.div_hits.append(rva)

        def hk_unmapped(uc_, access, address, size, value, ud):
            pg2 = address & ~0xFFF
            try:
                uc_.mem_map(pg2, 0x1000)
            except Exception:
                return False
            return True

        uc.hook_add(UC_HOOK_CODE, hk_code)
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, hk_unmapped)
        try:
            uc.emu_start(VBASE + FUNC_RVA, VBASE + FUNC_END + 0x10000, timeout=15_000_000, count=100000)
        except Exception as e:
            self.err = repr(e)
        rip = uc.reg_read(xc.UC_X86_REG_RIP)
        return {
            'name': name,
            'steps': len(self.trace),
            'last_rva': self.trace[-1] if self.trace else None,
            'last_ins': dis_one(self.trace[-1]) if self.trace else None,
            'div_hits': sorted(set(self.div_hits)),
            'err': self.err,
        }


s = Sim(r9=1, r11=0xFFFFFFFFFFFFFFFF)  # 界槽改后：R9=1（下界），R11=R9+0xFFFFFFFF
r = s.run('T1 R8=0x699af1(低地址伪装)+界改后+E8+真表', 0x699af1, l_val=0x1111001)
print(r['name'])
print('  steps', r['steps'], '| last', hex(r['last_rva']), '| div', [hex(x) for x in r['div_hits']], '| err', r['err'])
print('  判定:', 'PASS' if r['err'] is None and not r['div_hits'] else 'FAIL')
