# -*- coding: utf-8 -*-
# _unicorn_runscript.py — RunScript 门2 Unicorn 离线全分支模拟
# 数据源：活进程只读 dump（PROCESS_VM_READ=0x0410，零写入零注入）→ 落盘 tools/_runscript_text.bin
# 之后模拟只碰 dump 文件，零进程接触。
#
# 五项任务（UNICORN_RUNSCRIPT_FINDINGS.md）：
#   ① 3 个跳源精确触发条件（0x12fdbf0 jb / 0x12fdbf9 jae / 0x12fdd07 je）
#   ② 5 处 div/idiv 可达性（0x12fde9a / 0x12fdfce / 0x12fe4b0 / 0x12fe57e / 0x12fe900）
#   ③ pass 路径 xor rdx,[r8-8] / mov [r8],rdx 多态自校验是否存在、在 pass 路径哪个位置
#   ④ 第二道门：pass 之后还有没有其他防写入校验
#   ⑤ cave trampoline 判定
#
# 用法:
#   python tools/_unicorn_runscript.py dump    # 从活进程 dump RunScript 函数体+周边
#   python tools/_unicorn_runscript.py run     # 纯离线跑矩阵
#   python tools/_unicorn_runscript.py static  # 纯离线静态反汇编
import ctypes, json, struct, sys, re

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
STATE = 'tools/flash_taap_state.json'  # 故意错名检查，下面修正
STATE = 'tools/flash_tap_state.json'
DUMP = 'tools/_runscript_text.bin'
FUNC_RVA = 0x12fd970
FUNC_END = 0x12fe05e          # .pdata 边界（磁盘 .pdata 明文可查）
PAD_LO, PAD_HI = 0x800, 0x800 # dump 前后余量，覆盖 trap 块与跳转目标
VBASE = 0x7ff700000000        # 虚拟基，rva 直接相加
TEXT_LO = 0x1000
TEXT_HI = 0x435571c           # 实测门2 上界（增量39 R11 现场值）
DIV_SITES = [0x12fde9a, 0x12fdfce, 0x12fe4b0, 0x12fe57e, 0x12fe900]
JUMP_SITES = [0x12fdbf0, 0x12fdbf9, 0x12fdd07]


def _k32():
    k = ctypes.WinDLL('kernel32')
    k.OpenProcess.restype = ctypes.c_void_p
    k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    k.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    return k


def cmd_dump():
    st = json.load(open(STATE, encoding='utf-8'))
    pid = st['pid']
    base = st['gadget1'] - 0x431d85d  # 由 gadget1 反推 BASE（增量41 实证法）
    k = _k32()
    h = k.OpenProcess(0x0410, False, pid)  # PROCESS_VM_READ 仅只读
    if not h:
        raise SystemExit(f'OpenProcess 只读失败 pid={pid} err={ctypes.GetLastError()}')
    lo = FUNC_RVA - PAD_LO
    hi = FUNC_END + PAD_HI
    buf = ctypes.create_string_buffer(hi - lo)
    got = ctypes.c_size_t(0)
    ok = k.ReadProcessMemory(h, ctypes.c_void_p(base + lo), buf, hi - lo, ctypes.byref(got))
    if not ok or got.value != hi - lo:
        raise SystemExit(f'ReadProcessMemory 失败 got={got.value:#x}/{hi-lo:#x} err={ctypes.GetLastError()}')
    meta = {
        'pid': pid, 'base': base, 'lo': lo, 'hi': hi,
        'func_rva': FUNC_RVA, 'func_end': FUNC_END,
        'text_hi_observed': TEXT_HI,
        'dumped': __import__('datetime').datetime.now().isoformat(timespec='seconds'),
    }
    with open(DUMP, 'wb') as f:
        f.write(json.dumps(meta).encode('utf-8'))
        f.write(b'\n')
        f.write(buf.raw)
    print(f'[dump] pid={pid} BASE={base:#x} 区间 rva {lo:#x}-{hi:#x} → {DUMP}（只读，零写入）')


class Blob:
    """dump 文件封装：rva → 字节"""
    def __init__(self, path=DUMP):
        with open(path, 'rb') as f:
            meta_line = f.readline()
            self.meta = json.loads(meta_line)
            self.data = f.read()
        self.lo = self.meta['lo']

    def read(self, rva, size):
        off = rva - self.lo
        if off < 0 or off + size > len(self.data):
            raise KeyError(f'rva {rva:#x}+{size:#x} 超出 dump 区间 [{self.lo:#x},{self.lo+len(self.data):#x})')
        return self.data[off:off + size]

    def u64(self, rva):
        return struct.unpack_from('<Q', self.read(rva, 8))[0]


# ─────────────────────────── 静态分析 ───────────────────────────

def cmd_static():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    b = Blob()
    code = b.read(FUNC_RVA, FUNC_END - FUNC_RVA)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    ins_list = list(md.disasm(code, FUNC_RVA))
    print(f'== RunScript {FUNC_RVA:#x}-{FUNC_END:#x} 共 {len(ins_list)} 条 ==\n')
    # 重点行：跳源、div、r8 相关、slot/槽引用
    for i, ins in enumerate(ins_list):
        mark = ''
        if ins.address in JUMP_SITES:
            mark = '  <<<< 跳源'
        elif ins.address in DIV_SITES:
            mark = '  <<<< DIV'
        elif ins.mnemonic in ('cmp', 'test') and 'r8' in ins.op_str:
            mark = '  <<r8比较'
        elif re.search(r'\br8\b', ins.op_str) and ins.mnemonic in ('mov', 'lea', 'xor', 'or', 'and', 'add', 'sub'):
            mark = '  <r8'
        print(f'{ins.address:#x}: {ins.bytes.hex():<22s} {ins.mnemonic:<8s} {ins.op_str}{mark}')


# ─────────────────────────── Unicorn 矩阵 ───────────────────────────

class Sim:
    def __init__(self):
        import unicorn
        import unicorn.x86_const as xc
        self.xc = xc
        self.uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_64)
        self.uc = Uc(UC_ARCH_X86, UC_MODE_64)
        self.blob = Blob()
        self.mapped = set()
        self.trace = []          # (rva, mnemonic, op_str)
        self.jumps = {}          # rva -> taken(bool)
        self.div_hits = []
        self.mem_reads = []      # (ins_rva, addr, size, val)
        self.mem_writes = []     # (ins_rva, addr, size, val)
        self.halted = None

    def map_range(self, rva_lo, rva_hi, zero_fill=True):
        """把 dump 区间映射进 UC；dump 外的地址零填充（堆/栈等由调用者显式映射）"""
        page = 0x1000
        start = (VBASE + rva_lo) & ~(page - 1)
        end = (VBASE + rva_hi + page - 1) & ~(page - 1)
        for pg in range(start, end, page):
            if pg in self.mapped:
                continue
            try:
                self.uc.mem_map(pg, page)
            except Exception:
                continue
            self.mapped.add(pg)
            # 填充 dump 内容
            rva_pg = pg - VBASE
            lo = max(rva_pg, self.blob.lo)
            hi = min(rva_pg + page, self.blob.lo + len(self.blob.data))
            if hi > lo:
                self.uc.mem_write(pg + (lo - rva_pg), self.blob.data[lo - self.blob.lo:hi - self.blob.lo])

    def setup(self, ret_rva_stack, L=0, arg2=0):
        """模拟入口：栈上 [rsp]=返回地址；RCX=L, RDX=arg2, R8=返回地址（增量39 现场：R8 即 call 压栈的返回地址）"""
        xc = self.xc
        STACK = 0x7ff000000000
        CODE_HEAP = 0x1bb295e0000  # 复现 crash 现场的 code_page 量级（页内 +0x14D）
        self.map_range(FUNC_RVA - PAD_LO, FUNC_END + PAD_HI)
        self.uc.mem_map(STACK, 0x100000)
        self.uc.mem_map(CODE_HEAP, 0x2000)
        rsp = STACK + 0x80000
        # 栈上放返回地址（绝对地址形态：VBASE + rva，或堆地址）
        if isinstance(ret_rva_stack, tuple):
            kind, v = ret_rva_stack
            ret_abs = (CODE_HEAP + v) if kind == 'heap' else (VBASE + v)
        else:
            ret_abs = VBASE + ret_rva_stack
        self.uc.mem_write(rsp, struct.pack('<Q', ret_abs))
        for r in ('RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RBP', 'R8', 'R9', 'R10', 'R11',
                  'R12', 'R13', 'R14', 'R15'):
            self.uc.reg_write(getattr(xc, 'UC_X86_REG_' + r), 0)
        self.uc.reg_write(xc.UC_X86_REG_RSP, rsp)
        self.uc.reg_write(xc.UC_X86_REG_RCX, L)
        self.uc.reg_write(xc.UC_X86_REG_RDX, arg2)
        self.uc.reg_write(xc.UC_X86_REG_R8, ret_abs)
        # 增量39 现场参考：R9=.text起点 R11=.text终点（函数内部自己装载还是调用者传入？→ 由 trace 定案）
        self.uc.reg_write(xc.UC_X86_REG_R9, VBASE + TEXT_LO)
        self.uc.reg_write(xc.UC_X86_REG_R11, VBASE + TEXT_HI)

        def hk_code(uc_, address, size, ud):
            rva = address - VBASE
            if len(self.trace) > 300000:
                uc_.emu_stop()
                self.halted = 'trace-limit'
                return
            self.trace.append(rva)
            if rva in JUMP_SITES:
                # taken 判定：下一条执行地址是否等于跳转目标
                self._pending_jump = rva
            if rva in DIV_SITES:
                self.div_hits.append(rva)

        def hk_mem(uc_, access, address, size, value, ud):
            rva = address - VBASE if VBASE <= address < VBASE + 0x9000000 else address
            if access == 16:  # UC_MEM_WRITE
                self.mem_writes.append((self.trace[-1] if self.trace else 0, rva, size, value))
            return True

        def hk_read(uc_, access, address, size, value, ud):
            try:
                val = int.from_bytes(uc_.mem_read(address, size), 'little')
            except Exception:
                val = 0
            rva = address - VBASE if VBASE <= address < VBASE + 0x9000000 else address
            self.mem_reads.append((self.trace[-1] if self.trace else 0, rva, size, val))

        def hk_unmapped(uc_, access, address, size, value, ud):
            # dump 区间外一律零页兜底（读什么都是 0），并记录
            pg = address & ~0xFFF
            try:
                uc_.mem_map(pg, 0x1000)
                self.mapped.add(pg)
                self.zero_pages = getattr(self, 'zero_pages', set()) | {pg}
            except Exception:
                return False
            return True

        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_UNMAPPED
        from unicorn.const import UC_MEM_WRITE
        self.uc.hook_add(UC_HOOK_CODE, hk_code)
        self.uc.hook_add(UC_HOOK_MEM_UNMAPPED, hk_unmapped)
        self.uc.hook_add(UC_HOOK_MEM_WRITE, hk_mem)
        self.uc.hook_add(UC_HOOK_MEM_READ, hk_read)

    def run(self, name, *a, **kw):
        from unicorn.x86_const import UC_X86_REG_RIP
        self.setup(*a, **kw)
        err = None
        try:
            self.uc.emu_start(VBASE + FUNC_RVA, VBASE + FUNC_END + 0x10000,
                              timeout=15_000_000, count=300000)
        except Exception as e:
            err = repr(e)
        rip = self.uc.reg_read(UC_X86_REG_RIP)
        return {
            'name': name,
            'steps': len(self.trace),
            'last_rva': self.trace[-1] if self.trace else None,
            'rip_rva': rip - VBASE if VBASE <= rip < VBASE + 0x9000000 else rip,
            'div_hits': sorted(set(self.div_hits)),
            'err': err,
            'halted': self.halted,
        }


def cmd_run():
    sims = []
    # 场景矩阵：R8/栈上返回地址
    # S1 合法 .text 中点（模拟 cave call rel32 返回地址落 .text）
    sims.append(Sim().run('S1_ret=0x300000(合法.text)', (0x300000,), L=0x1111000, arg2=0x2222000))
    # S2 堆地址（复现 crash 现场：code_page+0x14D）
    sims.append(Sim().run('S2_ret=heap+0x14D(现场复现)', ('heap', 0x14D), L=0x1111000, arg2=0x2222000))
    # S3 返回地址 0（极端）
    sims.append(Sim().run('S3_ret=0', ('heap', 0x0), L=0, arg2=0))
    # S4 恰好越界 R8 = TEXT_HI
    sims.append(Sim().run('S4_ret=0x435571c(恰越界)', (TEXT_HI,), L=0x1111000, arg2=0x2222000))
    # S5 .text 下界附近 R8 = TEXT_LO
    sims.append(Sim().run('S5_ret=0x1000(下界)', (TEXT_LO,), L=0x1111000, arg2=0x2222000))
    # S6 不预置 R9/R11 的干净调用（检验 R9/R11 是内部装载还是调用者传入）
    s6 = Sim()
    # setup 后清 R9/R11 再跑：用 monkey —— 简化：直接 setup 后手动改
    s6.setup((0x300000,), L=0x1111000, arg2=0x2222000)
    xc = s6.xc
    s6.uc.reg_write(xc.UC_X86_REG_R9, 0)
    s6.uc.reg_write(xc.UC_X86_REG_R11, 0)
    try:
        s6.uc.emu_start(VBASE + FUNC_RVA, VBASE + FUNC_END + 0x10000, timeout=15_000_000, count=300000)
    except Exception as e:
        s6err = repr(e)
    else:
        s6err = None
    from unicorn.x86_const import UC_X86_REG_RIP
    rip = s6.uc.reg_read(UC_X86_REG_RIP)
    sims.append({'name': 'S6_ret=合法但R9R11=0', 'steps': len(s6.trace),
                 'last_rva': s6.trace[-1] if s6.trace else None,
                 'rip_rva': rip - VBASE if VBASE <= rip < VBASE + 0x9000000 else rip,
                 'div_hits': sorted(set(s6.div_hits)), 'err': s6err, 'halted': s6.halted})

    print('\n===== 矩阵结果 =====')
    for r in sims:
        print(json.dumps(r, ensure_ascii=False))

    # 详细 trace：S1（pass 路径）前 120 条 + S2（trap 路径）前 120 条
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    b = Blob()

    def show(sim, n=120, label=''):
        print(f'\n== trace {label}（前 {n} 条）==')
        for rva in sim.trace[:n]:
            try:
                ins = next(md.disasm(b.read(rva, 16), rva))
                print(f'{rva:#x}: {ins.mnemonic} {ins.op_str}')
            except Exception:
                print(f'{rva:#x}: (dump 外/解码失败)')

    show(sims and None or None) if False else None
    return sims, s6, md, b


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    if cmd == 'dump':
        cmd_dump()
    elif cmd == 'static':
        cmd_static()
    elif cmd == 'run':
        r = cmd_run()
