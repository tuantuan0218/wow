# -*- coding: utf-8 -*-
# cold_slot_scan.py — .text 全量扫 ff 25 thunk，普查 jmp [rip+disp] 目标槽
# 目的（增量 29 补）：找游戏从不改写的「冷槽」——patch 闭包→冷 gadget→冷槽→T0，
# 消除共享热补丁槽（0x5f7dbc0）的竞态。
#
# 用法：
#   python cold_slot_scan.py <pid> scan      # 全量扫描 + 读槽值 → cold_slots.json
#   python cold_slot_scan.py <pid> watch     # 监控槽值变化（只读，安全），Ctrl-C 退出
#   python cold_slot_scan.py <pid> report    # 汇总 watch 结果，列稳定候选
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, os

PID = int(sys.argv[1])
CMD = sys.argv[2] if len(sys.argv) > 2 else 'scan'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cold_slots.json')

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x043A, False, PID)
assert h, 'OpenProcess fail'

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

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
print(f'BASE={BASE:#x}')

def parse_sections():
    """从内存读 PE 头拿节表（rva, vsize, protect 推断用 raw flag）"""
    hdr = rd(BASE, 0x1000)
    pe = struct.unpack_from('<I', hdr, 0x3C)[0]
    nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
    opt = pe + 24
    sec_off = opt + struct.unpack_from('<H', hdr, pe + 20)[0]
    secs = []
    for i in range(nsec):
        o = sec_off + i * 40
        name = hdr[o:o + 8].rstrip(b'\0').decode(errors='replace')
        vs, va, rs = struct.unpack_from('<III', hdr, o + 8)[0], \
                     struct.unpack_from('<I', hdr, o + 12)[0], \
                     struct.unpack_from('<I', hdr, o + 16)[0]
        chars = struct.unpack_from('<I', hdr, o + 36)[0]
        secs.append({'name': name, 'rva': va, 'vsize': vs, 'rawsize': rs,
                     'exec': bool(chars & 0x20000000), 'write': bool(chars & 0x80000000)})
    return secs

if CMD == 'scan':
    secs = parse_sections()
    for s in secs:
        print(f"  {s['name']:8} rva={s['rva']:#x} vsize={s['vsize']:#x} "
              f"{'X' if s['exec'] else ' '}{'.W' if s['write'] else '  '}")
    text = next(s for s in secs if s['name'] == '.text')
    writable = [(s['name'], s['rva'], s['vsize']) for s in secs if s['write']]
    lo, hi = text['rva'], text['rva'] + text['vsize']
    print(f'[+] .text 扫描 rva {lo:#x}..{hi:#x}（{((hi-lo)/1e6):.1f}MB）')

    import numpy as np
    CH = 8 * 1024 * 1024
    thunks = []          # (gadget_rva, slot_rva)
    data = bytearray()
    # 逐块扫 ff 25 disp32；块间重叠 5 字节防跨界漏检
    off = 0
    buf = b''
    base_rva = lo
    while off < hi - lo:
        n = min(CH + 8, hi - lo - off)
        chunk = rd(BASE + lo + off, n)
        if not chunk:
            off += n; continue
        # 保留上块尾部 5B 拼接
        blob = buf[-5:] + chunk if buf else chunk
        start_rva = lo + off - (5 if buf else 0)
        arr = np.frombuffer(blob[:len(blob) // 1], dtype=np.uint8)
        # 找 ff 25
        m = np.nonzero((arr[:-5] == 0xFF) & (arr[1:-4] == 0x25))[0]
        for i in m:
            if i + 6 > len(blob): continue
            disp = struct.unpack_from('<i', blob, i + 2)[0]
            g_rva = start_rva + int(i)
            s_rva = g_rva + 6 + disp
            thunks.append((g_rva, s_rva))
        off += CH
    print(f'[+] ff 25 thunk 总数 = {len(thunks)}')

    # 按目标槽分组；只留槽落在映像内的
    seen = {}
    for g, s in thunks:
        if s >= 0 and s < BASE and s != 0:  # rva 有效性粗判（s_rva 本来就是 rva）
            pass
        seen.setdefault(s, []).append(g)
    inimg = {s: g for s, g in seen.items() if 0 < s < hi or True}
    # 槽分类：落在哪个节
    def sec_of(rva):
        for s in secs:
            if s['rva'] <= rva < s['rva'] + s['vsize']:
                return s['name']
        return None
    slots = {}
    for s_rva, gs in seen.items():
        nm = sec_of(s_rva)
        if nm is None: continue
        slots[s_rva] = {'sec': nm, 'gadgets': [hex(g) for g in sorted(gs)], 'gcount': len(gs)}
    bysec = {}
    for s_rva, info in slots.items():
        bysec.setdefault(info['sec'], []).append(s_rva)
    print('[+] 目标槽按节分布:', {k: len(v) for k, v in bysec.items()})
    # 读槽现值（只留可写节的——.text 槽需要改保护，优先避开；.rdata 只读同理）
    cand = {}
    for s_rva, info in sorted(slots.items()):
        val = rd(BASE + s_rva, 8)
        v = struct.unpack('<Q', val)[0] if len(val) == 8 else 0
        info['value'] = v
        if info['sec'] in ('.data', '.idata', '.tls'):
            cand[hex(s_rva)] = info
    print(f'[+] 可写节槽候选 = {len(cand)}')
    json.dump({'pid': PID, 'base': BASE, 'secs': secs, 'slots': cand,
               'all_slot_secs': {hex(k): v for k, v in slots.items()}},
              open(OUT, 'w'), indent=1)
    print(f'[OK] → {OUT}')
    # 快速画像：值形态
    in_img = sum(1 for v in cand.values() if BASE <= v['value'] < BASE + hi)
    zero = sum(1 for v in cand.values() if v['value'] == 0)
    print(f'    值∈映像 {in_img} | 0 {zero} | 其他 {len(cand)-in_img-zero}')
    # 少用户槽优先（gcount 小的冷）
    few = [s for s, v in cand.items() if v['gcount'] <= 2]
    print(f'    gcount≤2 的槽 = {len(few)}，样例:', few[:10])

elif CMD == 'watch':
    d = json.load(open(OUT))
    slots = {int(k, 16): v for k, v in d['slots'].items()}
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 600.0
    print(f'[+] 监控 {len(slots)} 个槽（只读），每 1s 采样，限时 {limit:.0f}s', flush=True)
    snap0 = {}
    for s in slots:
        v = rd(BASE + s, 8)
        snap0[s] = struct.unpack('<Q', v)[0] if len(v) == 8 else 0
    changes = {}
    t0 = time.time()
    while time.time() - t0 < limit:
        time.sleep(1)
        for s in slots:
            v = rd(BASE + s, 8)
            val = struct.unpack('<Q', v)[0] if len(v) == 8 else 0
            if val != snap0[s]:
                changes.setdefault(hex(s), []).append(
                    [round(time.time() - t0, 1), hex(snap0[s]), hex(val)])
                snap0[s] = val
        el = time.time() - t0
        if int(el) % 60 == 0:
            print(f'  [{el:.0f}s] 已观测变化槽 = {len(changes)}', flush=True)
            json.dump({'pid': PID, 'base': BASE, 'watch_seconds': round(el, 1),
                       'changes': changes}, open(OUT + '.watch.tmp', 'w'), indent=1)
    d['watch_seconds'] = round(time.time() - t0, 1)
    d['changes'] = changes
    json.dump(d, open(OUT, 'w'), indent=1)
    stable = [hex(s) for s in slots if hex(s) not in changes]
    print(f'[OK] 观测 {d["watch_seconds"]}s | 稳定槽 = {len(stable)}/{len(slots)}')
    cold = [s for s in stable if slots[int(s, 16)]['gcount'] <= 2]
    print(f'    其中 gcount≤2 = {len(cold)}，样例:', cold[:10])

elif CMD == 'report':
    d = json.load(open(OUT))
    slots = {int(k, 16): v for k, v in d['slots'].items()}
    chg = set(d.get('changes', {}).keys())
    stable = {s: v for s, v in slots.items() if hex(s) not in chg}
    print(f'观测 {d.get("watch_seconds")}s | 稳定槽 = {len(stable)}/{len(slots)}')
    # 冷槽画像：值∈映像、gcount 小、槽值像函数指针
    rows = []
    for s, v in stable.items():
        if BASE <= v['value'] < BASE + 0x5600000:
            rows.append((v['gcount'], s, v['value'] - BASE, v['sec']))
    rows.sort()
    print('稳定槽（值∈映像，按 gcount 升序，前 30）:')
    for g, s, drva, sec in rows[:30]:
        print(f'  slot {s} gcount={g} val_rva={drva:#x} sec={sec}')

elif CMD == 'check':
    # 对候选冷 gadget 做堆闭包普查：扫全堆找 qword == BASE+gadget_rva 的地址。
    # 判据：第三方游戏闭包若原生 c.f == gadget，挂槽后它们经 T0 被路由到我们的
    # orig_vm（错误函数）→ 崩。必须为 0（或仅我们已知的挂载闭包）。
    import numpy as np
    d = json.load(open(OUT))
    cands = d.get('candidates') or []
    if not cands:
        print('先跑 report 并写入 candidates 字段'); sys.exit(1)
    class MBI(ctypes.Structure):
        _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                    ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                    ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    regions = []; addr = 0; mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        b = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            regions.append((b, mbi.RegionSize))
        addr = b + max(mbi.RegionSize, 0x1000)
    CH = 16 * 1024 * 1024
    targets = {int(c['gadget'], 16): c for c in cands}
    hits = {g: [] for g in targets}
    for rb, rs in regions:
        off = 0
        while off < rs:
            n = min(CH, rs - off)
            data = rd(rb + off, n)
            if not data:
                off += n; continue
            arr = np.frombuffer(data[:(len(data) // 8) * 8], dtype='<u8')
            for g in targets:
                for i in np.nonzero(arr == g)[0]:
                    hits[g].append(rb + off + int(i) * 8)
            off += n
    for g, c in targets.items():
        hs = hits[g]
        print(f"gadget {c['gadget']} (slot {c['slot']}) 堆引用 = {len(hs)}"
              + (f" 样例 {[hex(x) for x in hs[:4]]}" if hs else ' ← 干净'))
    json.dump({hex(g): [hex(x) for x in hs] for g, hs in hits.items()},
              open(OUT + '.check.json', 'w'), indent=1)
