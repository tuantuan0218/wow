# -*- coding: utf-8 -*-
# _uc_matrix.py — RunScript 门2 Unicorn 矩阵（六场景）
# dump 来源：tools/_runscript_text.bin（活进程只读 dump，零写入）
import json, struct, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import unicorn
import unicorn.x86_const as xc
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_UNMAPPED, UC_MEM_WRITE
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

VBASE = 0x7ff700000000
DUMP = 'tools/_runscript_text.bin'
FUNC_RVA = 0x12fd970
FUNC_END = 0x12fe05e
JUMP_SITES = [0x12fdbf0, 0x12fdbf9, 0x12fdd07]
DIV_SITES = [0x12fde9a, 0x12fdfce, 0x12fe4b0, 0x12fe57e, 0x12fe900]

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
        self.jumps_taken = {}
        self.mem_writes = []
        self.err = None
        self.r9 = r9
        self.r11 = r11

    def run(self, name, ret_abs, l_val=0x1111000, d_val=0x2222000):
        uc = self.uc
        # 映射 dump（页对齐、按 rva 摆放）
        page = 0x1000
        start = (VBASE + LO) & ~(page - 1)
        end = (VBASE + LO + len(blob) + page - 1) & ~(page - 1)
        uc.mem_map(start, end - start)
        uc.mem_write(VBASE + LO, blob)
        # 净化（按已知指令边界，勿裸字节扫描——0xE8 会被误伤嵌在别的指令里）：
        # 只 nop 这几条已静态确认的『必经外调 call』（初始化/辅助函数，行为不影响门2 判定）：
        for c_rva, c_len in ((0x12fd9c4, 5), (0x12fd9f8, 5), (0x12fda2a, 5),
                             (0x12fdacc, 5), (0x12fdad8, 5)):
            uc.mem_write(VBASE + c_rva, b'\x90' * c_len)
        # 补充 dump（保留备用：0x694800 等若后续需要可启用）
        try:
            with open('tools/_runscript_extra.bin', 'rb') as f:
                json.loads(f.readline())
                for _ in range(5):
                    hdr = f.read(16)
                    if len(hdr) < 16:
                        break
                    rva, size = struct.unpack('<QQ', hdr)
                    va = VBASE + rva
                    span = (va & 0xFFF) + size
                    npages = (span + 0xFFF) // 0x1000
                    base_pg = va & ~0xFFF
                    for i in range(npages):
                        try:
                            uc.mem_map(base_pg + i * 0x1000, 0x1000)
                        except Exception:
                            pass
                    uc.mem_write(va, f.read(size))
        except FileNotFoundError:
            pass
        # 栈 + 堆 code page（复现现场量级）
        STACK = 0x7ff000000000
        HEAP = 0x1bb295e0000
        uc.mem_map(STACK, 0x100000)
        uc.mem_map(HEAP, 0x2000)
        rsp = STACK + 0x80000
        uc.mem_write(rsp, struct.pack('<Q', ret_abs))
        # 模拟真实调用者：在返回地址-5 处放 call 指令（门2a 字节特征扫描 [r8-7..r8-2]）
        if l_val & 0x1:  # 用 l_val 低位做开关：奇数=伪造 caller call 字节
            fake_caller = ret_abs - 5
            pg = fake_caller & ~0xFFF
            try:
                uc.mem_map(pg, 0x1000)
            except Exception:
                pass
            uc.mem_write(fake_caller, b'\xe8\x90\x90\x90\x90')

        for r in ('RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RBP', 'R8', 'R10', 'R12', 'R13', 'R14', 'R15'):
            uc.reg_write(getattr(xc, 'UC_X86_REG_' + r), 0)
        uc.reg_write(xc.UC_X86_REG_RSP, rsp)
        uc.reg_write(xc.UC_X86_REG_RCX, l_val)
        uc.reg_write(xc.UC_X86_REG_RDX, d_val)
        uc.reg_write(xc.UC_X86_REG_R8, ret_abs)
        uc.reg_write(xc.UC_X86_REG_R9, self.r9)
        uc.reg_write(xc.UC_X86_REG_R11, self.r11)
        # .data 槽（真实运行值）：0x540e778=BASE+0x1000、0x540e780=0x435471c
        # 映射所在页再写
        for slot_rva, val in ((0x540e778, VBASE + 0x1000), (0x540e780, 0x435471c)):
            pg = (VBASE + slot_rva) & ~0xFFF
            try:
                uc.mem_map(pg, 0x1000)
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
            if rva in DIV_SITES:
                sim.div_hits.append(rva)

        def hk_write(uc_, access, address, size, value, ud):
            rva = address - VBASE if VBASE <= address < VBASE + 0x9000000 else address
            sim.mem_writes.append((sim.trace[-1] if sim.trace else 0, rva, size, value))
            return True

        def hk_unmapped(uc_, access, address, size, value, ud):
            pg = address & ~0xFFF
            try:
                uc_.mem_map(pg, 0x1000)  # 零页兜底
            except Exception:
                return False
            return True

        uc.hook_add(UC_HOOK_CODE, hk_code)
        uc.hook_add(UC_HOOK_MEM_WRITE, hk_write)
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
            'writes_to_ret': [(hex(i), hex(a), hex(v)) for i, a, s, v in self.mem_writes
                              if VBASE <= a + (LO if a < 0x9000000 else 0) or True][:0],  # 占位
            'n_writes': len(self.mem_writes),
            'writes_detail': [(hex(i - VBASE if VBASE <= i < VBASE + 0x9000000 else i),
                               hex(a - VBASE if VBASE <= a < VBASE + 0x9000000 else a),
                               s, hex(v)) for i, a, s, v in self.mem_writes[:12]],
            'err': self.err,
        }


def main():
    HEAP = 0x1bb295e0000
    results = []
    # S1: 返回地址 = .text 中点合法区（模拟 cave call rel32）
    results.append(Sim().run('S1 ret=.text中点0x300000', VBASE + 0x300000))
    # S2: 堆地址（crash 现场复现：code_page+0x14D）
    results.append(Sim().run('S2 ret=heap+0x14D(现场)', HEAP + 0x14D))
    # S3: 恰好下界
    results.append(Sim().run('S3 ret=.text下界0x1000', VBASE + 0x1000))
    # S4: 恰好上界+1（越界）
    results.append(Sim().run('S4 ret=.text终点0x435571c', VBASE + 0x435571c))
    # S5: R9/R11 清零（验证界是内部装载）
    results.append(Sim(r9=0, r11=0).run('S5 R9R11=0 内部装载检验', HEAP + 0x14D))

    print('\n===== 矩阵结果 =====')
    for r in results:
        print(json.dumps(r, ensure_ascii=False, indent=1))

    # S1 / S2 trace 尾部（最后 25 条）
    for sim, r in zip(_sims, results):
        print(f"\n== {r['name']} trace 尾 25 条 ==")
        for rva in sim.trace[-25:]:
            print(f'  {rva:#x}: {dis_one(rva)}')


_sims = None
if __name__ == '__main__':
    # 重跑一遍保留 sim 对象供 trace 输出
    HEAP = 0x1bb295e0000
    sims = []
    results = []
    for name, ret, kw in [
        ('S1 ret=.text中点0x300000', VBASE + 0x300000, {}),
        ('S2 ret=heap+0x14D(现场)', HEAP + 0x14D, {}),
        ('S3 ret=.text下界0x1000', VBASE + 0x1000, {}),
        ('S4 ret=.text终点0x435571c', VBASE + 0x435571c, {}),
        ('S5 R9R11=0 内部装载检验', HEAP + 0x14D, {'r9': 0, 'r11': 0}),
    ]:
        s = Sim(**kw)
        sims.append(s)
        results.append(s.run(name, ret))
    _sims = sims
    print('\n===== 矩阵结果 =====')
    for r in results:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    for s, r in zip(sims, results):
        print(f"\n== {r['name']} trace 尾 20 条 ==")
        for rva in s.trace[-20:]:
            print(f'  {rva:#x}: {dis_one(rva)}')
