# -*- coding: utf-8 -*-
# _gate2b_raw.py — RO 取证②：原始表区 1MB + 白名单站点 E8 验证 + walk 目标区采样（零写入）
import ctypes, json, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

STATE = r'D:\tdsh\wow\tools\flash_tap_state.json'
WL = json.load(open(r'D:\tdsh\wow\tools\trap_branch_map.json', encoding='utf-8'))
SITES = [int(x, 16) for x in WL.get('runscript_caller_whitelist_rvas', [])]
TABLE = 0x193cb4
SPAN = 0x100000
FUNC_RVA = 0x12fd970

st = json.load(open(STATE, encoding='utf-8'))
pid, base = st['pid'], st['gadget1'] - 0x431d85d
low32 = base & 0xFFFFFFFF
print(f'pid={pid} base={base:#x} 站点数={len(SITES)}')

k = ctypes.WinDLL('kernel32')
k.OpenProcess.restype = ctypes.c_void_p
k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k.OpenProcess(0x0410, False, pid)
if not h:
    raise SystemExit(f'OpenProcess 失败 err={ctypes.GetLastError()}')

def rpm(rva, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if not k.ReadProcessMemory(h, ctypes.c_void_p(base + rva), buf, n, ctypes.byref(got)) or got.value != n:
        raise RuntimeError(f'RPM {rva:#x} err={ctypes.GetLastError()}')
    return buf.raw

try:
    # 1) 原始表区落盘
    raw = rpm(TABLE, SPAN)
    open(r'D:\tdsh\wow\tools\_table_raw.bin', 'wb').write(
        json.dumps({'base': base, 'table_rva': TABLE, 'span': SPAN}).encode() + b'\n' + raw)
    print(f'[bin] _table_raw.bin ({SPAN}B)')

    # 2) 站点 E8 验证
    ok = bad = 0
    details = []
    for s in SITES:
        try:
            b5 = rpm(s - 5, 5)
        except RuntimeError:
            details.append((s, 'unreadable')); bad += 1; continue
        if b5[0] == 0xE8:
            tgt = s + struct.unpack('<i', b5[1:5])[0]
            if tgt == FUNC_RVA: ok += 1
            else: bad += 1; details.append((s, f'E8→{tgt:#x}'))
        else:
            bad += 1; details.append((s, f'byte={b5[0]:#x}'))
    print(f'[sites] E8→RunScript: {ok}/{len(SITES)}；不符 {bad}')
    for d in details[:8]:
        print('   ', hex(d[0]), d[1])

    # 3) walk 目标采样：取 6 个合法站点 + 2 个任意桶
    picks = []
    for s in SITES[:4] + SITES[len(SITES)//2:len(SITES)//2+2]:
        picks.append(('legit', s))
    for rva in (0x300000, 0x123456):
        picks.append(('cave?', rva))
    chunks = {}
    for kind, r in picks:
        bucket = ((low32 + r) >> 14) & 0xFFFFFFFF
        off = bucket * 4
        if off + 4 > SPAN:
            print(f'  {kind} {r:#x}: 桶 {bucket:#x} 超出表区'); continue
        v = struct.unpack_from('<I', raw, off)[0]
        tgt_rva = TABLE + v
        info = f'桶 {bucket:#x} dword={v:#010x} walk目标={tgt_rva:#x}'
        try:
            body = rpm(tgt_rva, 4096)
            chunks[f'{tgt_rva:#x}'] = body.hex()
            nz = sum(1 for j in range(1024) if struct.unpack_from('<I', body, j*4)[0])
            print(f'  {kind} {r:#x}: {info}（读 4KB ok，非零 dword {nz}/1024）')
        except RuntimeError as e:
            print(f'  {kind} {r:#x}: {info}（目标不可读：{e}）')
    if chunks:
        json.dump(chunks, open(r'D:\tdsh\wow\tools\_walk_targets.json', 'w'), indent=0)
        print('[bin] _walk_targets.json')
finally:
    ctypes.windll.kernel32.CloseHandle(h)
print('[done]')
