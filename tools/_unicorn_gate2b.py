# -*- coding: utf-8 -*-
# _unicorn_gate2b.py — 终裁实验：活体字节实跑 gate2b，判定任意 .text 返回地址能否通过
# 输入：tools/_runscript_text.bin（函数体）、tools/_table_raw.bin（0x193cb4+1MB 活体字节）、
#       tools/_walk_targets.json（两个可读 walk 目标 4KB）、L 站点 ±16B（脚本内 RO 补读）
# 判定：PASS(到 epilogue 0x12fdf4a..87) / FAIL(div 站点) / 其他
import json, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import unicorn
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn.x86_const import *
import capstone

VBASE = 0x7ff700000000
FUNC_RVA = 0x12fd970
PASS_LO, PASS_HI = 0x12fdf4a, 0x12fdf88
DIVS = {0x12fdfce, 0x12fde9a}
TABLE = 0x193cb4

# ── 载入活体字节 ────────────────────────────────────────────────
def load_bin(path):
    with open(path, 'rb') as f:
        meta = json.loads(f.readline().decode('utf-8'))
        return meta, f.read()

mt, text = load_bin(r'D:\tdsh\wow\tools\_runscript_text.bin')
TLO = mt['lo']
mraw, traw = load_bin(r'D:\tdsh\wow\tools\_table_raw.bin')
wt = json.load(open(r'D:\tdsh\wow\tools\_walk_targets.json', encoding='utf-8'))
BASE = mraw['base']
LOW32 = BASE & 0xFFFFFFFF

# L 站点邻域字节（RO 补读 16B）
import ctypes
st = json.load(open(r'D:\tdsh\wow\tools\flash_tap_state.json', encoding='utf-8'))
pid = st['pid']
k = ctypes.WinDLL('kernel32')
k.OpenProcess.restype = ctypes.c_void_p
k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k.OpenProcess(0x0410, False, pid)
site_bytes = {}
try:
    for s in (0x638781, 0x699af1, 0x69aab1, 0x343cf1):
        buf = ctypes.create_string_buffer(16); got = ctypes.c_size_t(0)
        if k.ReadProcessMemory(h, ctypes.c_void_p(BASE + s - 16), buf, 16, ctypes.byref(got)) and got.value == 16:
            site_bytes[s] = buf.raw
finally:
    ctypes.windll.kernel32.CloseHandle(h)
print(f'[site_bytes] {len(site_bytes)}/4')
for s, b in site_bytes.items():
    print(f'  {s:#x}-16: {b.hex()}')

# ── Unicorn 环境 ───────────────────────────────────────────────
STACK = 0x7ff000000000
HEAPC = 0x1bb295e0000          # crash 现场量级堆页

class Run:
    def __init__(self):
        self.uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64)
        uc = self.uc
        def map_at(rva, data):
            pg = 0x1000
            va = VBASE + rva
            s = va & ~(pg-1); e = (va + len(data) + pg-1) & ~(pg-1)
            try:
                uc.mem_map(s, e - s)
            except unicorn.unicorn_py3.unicorn.UcError:
                pass                    # 已映射（walk 目标落在表区内）→ 只写内容
            uc.mem_write(va, data)
        map_at(TLO, text)                                   # 函数体
        map_at(TABLE, traw)                                 # 表区 1MB
        for k_, hexs in wt.items():                         # walk 目标
            map_at(int(k_, 16), bytes.fromhex(hexs))
        uc.mem_map(STACK, 0x40000)
        uc.mem_map(HEAPC, 0x2000)
        self.trace, self.div_hits, self.done = [], [], None
        uc.hook_add(UC_HOOK_CODE, self._hk)
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, self._hk_um)

    def _hk_um(self, uc_, access, address, size, value, ud):
        pg = address & ~0xFFF
        try:
            uc_.mem_map(pg, 0x1000)
        except Exception:
            pass
        return True

    def _hk(self, uc_, address, size, ud):
        rva = address - VBASE
        self.trace.append(rva)
        if rva in DIVS:
            self.div_hits.append(rva)
        if PASS_LO <= rva < PASS_HI:
            self.done = 'PASS'
            uc_.emu_stop()
        if len(self.trace) > 20000:
            self.done = 'trace-limit'
            uc_.emu_stop()

    def go(self, ret_rva, entry=0x12fdd66, site_hex=None, call_at=None, post_jmp_heap=False):
        uc = self.uc
        rsp = STACK + 0x30000
        rbp = STACK + 0x28000
        ret_abs = VBASE + ret_rva
        # 确保 ret 周边页已映射（L 站点邻域在函数体/表区之外）
        pg = 0x1000
        for p in range((ret_abs - pg) & ~(pg-1), ret_abs + pg, pg):
            try:
                uc.mem_map(p, pg)
            except Exception:
                pass
        # 补丁形态：默认 ret-5 放 E8→RunScript（cave 形态）；L 站点用真实字节；
        # production 布局：call_at 处 E8→RunScript（ret=call_at+5），ret 处 E9→堆页续行
        if call_at is not None:
            rel = FUNC_RVA - call_at
            uc.mem_write(VBASE + call_at, b'\xe8' + struct.pack('<i', rel))
            if post_jmp_heap:
                # FF 25 <disp32>：rip 相对跳 .data 槽（slot2），槽内 = 堆页续行地址
                slot_rva = 0x84a9ef8
                slot_va = VBASE + slot_rva
                sp = slot_va & ~(pg-1)
                try:
                    uc.mem_map(sp, pg)
                except Exception:
                    pass
                uc.mem_write(slot_va, struct.pack('<Q', HEAPC + 0x100))
                disp = slot_va - (ret_abs + 6)
                uc.mem_write(ret_abs, b'\xff\x25' + struct.pack('<i', disp))
        elif site_hex:
            uc.mem_write(VBASE + ret_rva - 16, site_hex)
        else:
            rel = (FUNC_RVA - ret_rva) & 0xFFFFFFFF
            uc.mem_write(VBASE + ret_rva - 5, b'\xe8' + struct.pack('<i', FUNC_RVA - ret_rva))
        for r in (UC_X86_REG_RAX, UC_X86_REG_RBX, UC_X86_REG_RCX, UC_X86_REG_RDX,
                  UC_X86_REG_RSI, UC_X86_REG_RDI, UC_X86_REG_RBP, UC_X86_REG_R8,
                  UC_X86_REG_R9, UC_X86_REG_R10, UC_X86_REG_R11, UC_X86_REG_R12,
                  UC_X86_REG_R13, UC_X86_REG_R14, UC_X86_REG_R15):
            uc.reg_write(r, 0)
        uc.reg_write(UC_X86_REG_RSP, rsp)
        uc.reg_write(UC_X86_REG_RBP, rbp)
        uc.reg_write(UC_X86_REG_R8, ret_abs)
        self.trace, self.div_hits, self.done = [], [], None
        err = None
        try:
            uc.emu_start(VBASE + entry, VBASE + 0x12ff000, timeout=10_000_000, count=100000)
        except Exception as e:
            err = repr(e)
        rip = uc.reg_read(UC_X86_REG_RIP)
        verdict = self.done or ('DIV@%#x' % self.div_hits[0] if self.div_hits else f'stop@{rip-VBASE:#x}')
        return verdict, len(self.trace), err

print('\n===== gate2b 终裁矩阵 =====')
r = Run()
cases = [
    ('L1 ret=0x638781(真实邻域字节)', 0x638781, site_bytes.get(0x638781)),
    ('L2 ret=0x699af1(真实邻域字节)', 0x699af1, site_bytes.get(0x699af1)),
    ('L3 ret=0x69aab1(真实邻域字节)', 0x69aab1, site_bytes.get(0x69aab1)),
    ('L4 ret=0x343cf1(真实邻域字节)', 0x343cf1, site_bytes.get(0x343cf1)),
    ('C1 ret=0x300000(伪造E8→RunScript)', 0x300000, None),
    ('C2 ret=0x123456(伪造E8→RunScript)', 0x123456, None),
    ('C3 ret=0x69eaa1(伪造E8→RunScript,紧邻L2)', 0x69eaa1, None),
]
results = {}
for name, ret, shex in cases:
    # 每例重建（内存写残留隔离）
    r = Run()
    v, n, err = r.go(ret, site_hex=shex)
    results[name] = {'verdict': v, 'steps': n, 'err': err}
    print(f'{name}: {v}  steps={n} err={err}')

# 产线 11 字节补丁形态：call@P → ret=P+5 → E9 回堆页
prod = [
    ('P1 产线形态 ret=0x699af1(call@0x699aec+E9回堆)', 0x699af1, 0x699aec, True),
    ('P2 产线形态 ret=0x699af1(仅call,ret处真实nop)', 0x699af1, 0x699aec, False),
    ('N1 产线形态@坏地址 ret=0x300000(call@0x2ffffb)', 0x300000, 0x2ffffb, True),
]
for name, ret, call_at, pj in prod:
    r = Run()
    v, n, err = r.go(ret, call_at=call_at, post_jmp_heap=pj)
    results[name] = {'verdict': v, 'steps': n, 'err': err}
    print(f'{name}: {v}  steps={n} err={err}')

json.dump(results, open(r'D:\tdsh\wow\tools\_gate2b_verdict.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('[ok] tools/_gate2b_verdict.json')
