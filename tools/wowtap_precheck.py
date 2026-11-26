# -*- coding: utf-8 -*-
# wowtap_precheck.py — tap 靶预检（实测白名单为主，静态扫描为辅）
#
# ══ 为什么不能只靠静态扫描（2026-11-25/26 两次实证）══
# 1) GetGameTime（rva 0x1D616C0）crash 在 0x1D61CF9 的 `div rsi`（SECURITY-CODE 340），
#    但从函数头顺序解码整个 1827B 函数体，**真实 div/idiv 指令 0 处**——因为它是混淆
#    函数：控制流从中段跳入，那条 div 不在顺序解码路径上。静态扫描看不见。
# 2) 反过来，字节级盲扫（F6/F7 + modrm.reg∈{6,7}）会把 `cvtdq2pd` 等指令的数据
#    字节误判成 div：GetGameTime 报 6 处"div"，实际只有 1 处真 trap；CastSpellByID
#    报 4 处，实际 0 处。普查 1066 个 C 闭包里 52.6% 被判 NO-GO —— 判据尺寸全错。
#
# ══ 所以判据分三层 ══
#   [1] STATUS 白名单：实测过「换柱直调零崩溃」的 c.f rva —— 唯一可判 OK 的依据
#   [2] 顺序解码真实 div/idiv → 若命中，标 RISK（真实除法，未验证即禁飞）
#   [3] 任意偏移的 div 字节模式 → 标 UNVERIFIED-RISK（可能是混淆 trap，可能是误判）
# 结论只有三种：OK（白名单）/ RISK / UNVERIFIED —— 只有 OK 可直接上产线。
#
# 用法:
#   python wowtap_precheck.py <pid> <name> [name2 ...]
#   python wowtap_precheck.py <pid> --clo <closure_hex>
#   python wowtap_precheck.py --list                      # 看白名单
import ctypes, struct, sys, json, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
PDATA = os.path.join(HERE, 'pdata_funcs.json')
WHITELIST_F = os.path.join(HERE, 'wowtap_whitelist.json')

REX_BYTES = range(0x40, 0x50)

# ══ [1] 实测白名单：只有「换柱直调实跑过、零崩溃」的 c.f rva 才可入册 ══
# 入册纪律：每次入册必须在 evidence 里写清 pid/时间/stage/结果，无凭据不入册。
DEFAULT_WHITELIST = {
    '0x4428200': {
        'name': 'strlen',
        'evidence': '2026-11-25 23:32 pid 25064 stage=0x21 res0=8.0 零崩溃；'
                    '2026-11-25 22:4x pid 25808 stage=0x21 res0=8.0（v4.4 壳，随后 AV = EAX bug，'
                    '非靶问题）；2026-11-26 追加 v4.5 复盘干净',
        'argmode': 'keep',
    },
    '0x6965e0': {
        'name': 'CastSpellByID(包装器)',
        'evidence': '2026-11-25 23:35 call 1006 stage=0x21 errcode=0；23:43 call 14818 同；'
                    '2026-11-26 00:54 call 1006 落地实锤（心火 141s→524s）。v4.5 壳四连零崩溃',
        'argmode': 'number',
    },
    '0x2cb7bf0': {
        'name': 'CastSpellByID(真身)',
        'evidence': '未单独直调过（包装器带 nup=2 走 -10003 读 upvalue）。'
                    '谨慎：标 UNVERIFIED，勿直接产线',
        'argmode': 'number',
        'unverified': True,
    },
}


def load_whitelist():
    wl = dict(DEFAULT_WHITELIST)
    if os.path.exists(WHITELIST_F):
        try:
            wl.update(json.load(open(WHITELIST_F, encoding='utf-8')))
        except Exception:
            pass
    return wl


def load_pdata():
    ranges = [(a, b) for a, b, _ in json.load(open(PDATA)) if a and b and b > a]
    ranges.sort()
    return ranges


def find_func_range(ranges, rva):
    lo, hi = 0, len(ranges) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        s, e = ranges[mid]
        if rva < s:
            hi = mid - 1
        elif rva >= e:
            lo = mid + 1
        else:
            return s, e
    return None


class Proc:
    def __init__(self, pid):
        self.k32 = ctypes.WinDLL('kernel32')
        psapi = ctypes.WinDLL('psapi')
        self.k32.OpenProcess.restype = ctypes.c_void_p
        self.k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                               ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.POINTER(ctypes.c_size_t)]
        self.h = self.k32.OpenProcess(0x1FFFFF, False, pid)
        assert self.h, 'OpenProcess fail'

        class MI(ctypes.Structure):
            _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                        ('EntryPoint', ctypes.c_void_p)]
        mods = (ctypes.c_void_p * 2048)()
        need = ctypes.c_uint32(0)
        psapi.EnumProcessModulesEx(self.h, ctypes.byref(mods), ctypes.sizeof(mods),
                                   ctypes.byref(need), 3)
        assert mods[0], 'EnumProcessModulesEx 空'
        mi = MI()
        psapi.GetModuleInformation(self.h, ctypes.c_void_p(mods[0]), ctypes.byref(mi),
                                   ctypes.sizeof(mi))
        self.BASE = mi.lpBaseOfDll
        self.SizeOfImage = mi.SizeOfImage

    def rd(self, va, size):
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        if self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(va), buf, size,
                                      ctypes.byref(got)):
            return buf.raw[:got.value]
        return b''

    def q(self, va, off=0):
        d = self.rd(va + off, 8)
        return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

    def b1(self, va, off=0):
        d = self.rd(va + off, 1)
        return d[0] if d else None

    def find_L(self):
        # 0x7ff1878 = 1.60.1.71139 实测槽（2026-11-26 find_l2）；后三个 70959 旧锚保留回退
        for rva in (0x7ff1878, 0x65481b0, 0x65481e0, 0x828b6f8):
            cand = self.q(self.BASE + rva)
            if not (0x100000000 < cand < 0x800000000000):
                continue
            gt = self.q(cand + 0x90)
            if 0x100000000 < gt < 0x800000000000 and self.b1(gt + 0x10) == 5:
                return cand
        return None

    def tables(self, L):
        out = [('l_gt', self.q(L + 0x90))]
        G = self.q(L + 0x38)
        registry = self.q(G + 0xb8)
        arr = self.q(registry + 0x20)
        for idx in (1, 2):
            t = self.q(arr + idx * 24)
            if 0x100000000 < t < 0x800000000000 and self.b1(t + 0x10) == 5:
                out.append((f'registry[{idx}]', t))
        return out

    def walk(self, L, names):
        found, seen = {}, set()
        for tname, tbl in self.tables(L):
            node = self.q(tbl, 0x28)
            if not (0x100000000 < node < 0x800000000000):
                continue
            for i in range(1 << 18):
                nk = node + i * 48
                kptr = self.q(nk, 24)
                if not (0x100000000 < kptr < 0x800000000000):
                    continue
                if self.b1(kptr + 0x10) not in (4, 20):
                    continue
                nb = self.rd(kptr + 0x20, 32).split(b'\x00')[0]
                if nb not in names or self.b1(nk + 8) != 6:
                    continue
                v = self.q(nk, 0)
                if v in seen:
                    continue
                seen.add(v)
                found.setdefault(nb, []).append((tname, v, self.q(v, 0x30)))
        return found


def scan_static(proc, cf, ranges, max_bytes=0x8000):
    """两层静态扫描，返回 dict(seq_div=[...], byte_pattern=[...], body=(s,e)|None)

    seq_div      : 从函数头顺序解码得到的真实 div/idiv 指令（可信度最高）
    byte_pattern : 任意偏移的 F6/F7(+REX) 字节模式——含混淆 trap，也含误判
    """
    rva = cf - proc.BASE
    rng = find_func_range(ranges, rva)
    if not rng:
        return {'body': None, 'seq_div': [], 'byte_pattern': []}
    start, end = rng
    code = proc.rd(cf, min(end - rva, max_bytes))

    seq = []
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        for ins in md.disasm(code, rva):
            if ins.mnemonic in ('div', 'idiv'):
                seq.append((ins.mnemonic, ins.address, ins.op_str))
    except ImportError:
        pass

    pat = []
    for i in range(len(code) - 1):
        if code[i] not in (0xF6, 0xF7):
            continue
        reg = (code[i + 1] >> 3) & 7
        if reg not in (6, 7):
            continue
        at = rva + i
        if i > 0 and code[i - 1] in REX_BYTES:
            at -= 1
        pat.append(('div' if reg == 6 else 'idiv', at))
    return {'body': rng, 'size': len(code), 'seq_div': seq, 'byte_pattern': pat}


def judge(proc, ranges, whitelist, closure, cf):
    """返回 (verdict, detail dict)。verdict ∈ OK / RISK / UNVERIFIED"""
    rva = cf - proc.BASE
    detail = {'rva': rva, 'struct_ok': False, 'in_img': False}
    detail['struct_ok'] = (proc.b1(closure + 0x10) == 6 and proc.b1(closure + 0x12) == 1)
    # 映像上界用真实 SizeOfImage（老代码写死 BASE+0x10000000 会放过堆地址）
    img_end = getattr(proc, 'SizeOfImage', 0x10000000)
    detail['in_img'] = proc.BASE < cf < proc.BASE + img_end
    if not detail['struct_ok'] or not detail['in_img']:
        detail['reason'] = '结构/映像校验失败'
        return 'RISK', detail

    scan = scan_static(proc, cf, ranges)
    detail.update(scan)

    key = hex(rva)
    wl = whitelist.get(key)
    if wl and not wl.get('unverified'):
        detail['whitelist'] = wl
        # 白名单命中但仍报静态风险 → 只作提示（白名单来自实测，优先）
        return 'OK', detail
    if wl and wl.get('unverified'):
        detail['whitelist'] = wl
        detail['reason'] = '白名单标 unverified'
        return 'UNVERIFIED', detail
    if scan['body'] is None:
        detail['reason'] = '无 pdata 函数边界'
        return 'RISK', detail
    if scan['seq_div']:
        detail['reason'] = f'顺序解码有真实 div/idiv ×{len(scan["seq_div"])}'
        return 'RISK', detail
    detail['reason'] = '未实测验证（静态无真实 div，但混淆区 trap 不可见）'
    return 'UNVERIFIED', detail


def fmt_detail(d, indent='    '):
    lines = []
    if d.get('body'):
        s, e = d['body']
        lines.append(f'{indent}body=[{s:#x},{e:#x}) 长度 {e - s:#x}')
    if d.get('seq_div'):
        for nm, a, ops in d['seq_div'][:6]:
            lines.append(f'{indent}⚠ 真实 {nm} {ops} @ {a:#x}')
    bp = d.get('byte_pattern') or []
    if bp:
        shown = ', '.join(f'{nm}@{a:#x}' for nm, a in bp[:6])
        more = f' …共 {len(bp)} 处' if len(bp) > 6 else ''
        lines.append(f'{indent}ℹ div 字节模式: {shown}{more}（含混淆 trap，也含误判）')
    if d.get('whitelist'):
        wl = d['whitelist']
        lines.append(f'{indent}✔ 白名单: {wl.get("name", "?")} argmode={wl.get("argmode", "?")}')
        lines.append(f'{indent}  凭据: {wl.get("evidence", "")[:160]}')
    if d.get('reason'):
        lines.append(f'{indent}→ {d["reason"]}')
    return lines


def main():
    if '--list' in sys.argv:
        wl = load_whitelist()
        print(f'白名单 {len(wl)} 项:')
        for rva, info in sorted(wl.items()):
            flag = ' [unverified]' if info.get('unverified') else ''
            print(f'  {rva}  {info.get("name", "?"):28s} argmode={info.get("argmode", "?"):7s}{flag}')
            print(f'           {info.get("evidence", "")[:150]}')
        return
    pid = int(sys.argv[1])
    args = sys.argv[2:]
    proc = Proc(pid)
    ranges = load_pdata()
    wl = load_whitelist()
    print(f'BASE={proc.BASE:#x}  pdata {len(ranges)} 条  白名单 {len(wl)} 项')
    if args and args[0] == '--clo':
        for hx in args[1:]:
            clo = int(hx, 16)
            cf = proc.q(clo + 0x30)
            v, d = judge(proc, ranges, wl, clo, cf)
            print(f'closure={clo:#x} cf_rva={d["rva"]:#x} → {v}')
            for ln in fmt_detail(d):
                print(ln)
        return
    want_json = '--json' in args
    args = [a for a in args if a != '--json']
    names = [n.encode() for n in args]
    assert names, '需要 API 名（或 --list / --clo / --json）'
    L = proc.find_L()
    assert L, 'L 未找到（角色未进世界）'
    print(f'L={L:#x}')
    found = proc.walk(L, names)
    rows, worst, found_any = [], 'OK', False
    rank = {'OK': 0, 'UNVERIFIED': 1, 'RISK': 2, 'NOT-FOUND': 3}
    for nm in names:
        lst = found.get(nm, [])
        if not lst:
            print(f'{nm.decode()}: ×0（表中不存在）')
            rows.append({'name': nm.decode(), 'verdict': 'NOT-FOUND', 'entries': []})
            continue
        found_any = True
        print(f'{nm.decode()}:')
        entries = []
        for table, clo, cf in lst:
            v, d = judge(proc, ranges, wl, clo, cf)
            print(f'  {table:12s} clo={clo:#x} cf_rva={d["rva"]:#x} → {v}')
            for ln in fmt_detail(d):
                print(ln)
            entries.append({'table': table, 'clo': hex(clo), 'cf_rva': hex(d['rva']), 'verdict': v})
            if rank[v] > rank[worst]:
                worst = v
        rows.append({'name': nm.decode(), 'entries': entries})
    if not found_any:
        worst = 'NOT-FOUND'
    print(f'=== 总结: {worst} ===')
    if want_json:
        print('@@JSON@@' + json.dumps(rows, ensure_ascii=False))
    if worst != 'OK':
        print('    （只有 OK 可进产线；RISK/UNVERIFIED 需先用 strlen 式零副作用流程实测）')
    # 退出码语义：0=OK 可进产线；2=判据性失败（RISK/UNVERIFIED）；
    # 3=NOT-FOUND（= 没进世界/表中无此键，非判据失败——verify_chain 等上游勿当致命错）
    sys.exit(0 if worst == 'OK' else (3 if worst == 'NOT-FOUND' else 2))


if __name__ == '__main__':
    main()
