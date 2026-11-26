# -*- coding: utf-8 -*-
# _gate2b_live.py — 只读取证 gate2b 运行期白名单表（零写入，同 pbread/aura_reader 纪律）
import ctypes, json, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

STATE = r'D:\tdsh\wow\tools\flash_tap_state.json'
OUT = r'D:\tdsh\wow\tools\_gate2b_live.json'
TABLE = 0x193cb4
TABLE_SPAN = 0x100000          # 1MB：覆盖 low32(VA)>>14 全桶域假设
FUNC_RVA = 0x12fd970

st = json.load(open(STATE, encoding='utf-8'))
pid = st['pid']
base = st['gadget1'] - 0x431d85d
low32 = base & 0xFFFFFFFF
b0 = (low32) >> 14
print(f'pid={pid} base={base:#x} low32={low32:#x} 桶基 b0={b0:#x}')

k = ctypes.WinDLL('kernel32')
k.OpenProcess.restype = ctypes.c_void_p
k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k.OpenProcess(0x0410, False, pid)   # PROCESS_VM_READ | QUERY_INFORMATION，只读
if not h:
    raise SystemExit(f'OpenProcess 只读失败 err={ctypes.GetLastError()}')

def rpm(rva, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    ok = k.ReadProcessMemory(h, ctypes.c_void_p(base + rva), buf, n, ctypes.byref(got))
    if not ok or got.value != n:
        raise RuntimeError(f'RPM rva {rva:#x} got={got.value:#x}/{n:#x} err={ctypes.GetLastError()}')
    return buf.raw

try:
    tbl = rpm(TABLE, TABLE_SPAN)
    # 扫 [b0-0x40, b0+0x1200] 的桶
    lo_b, hi_b = max(0, b0 - 0x40), b0 + 0x1200
    entries = {}
    for i in range(lo_b, min(hi_b, TABLE_SPAN // 4)):
        v = struct.unpack_from('<I', tbl, i * 4)[0]
        if v:
            entries[i] = v
    print(f'非零桶：{len(entries)}（桶域 [{lo_b:#x},{hi_b:#x})）')
    sample = list(entries.items())[:8]
    print('样例：' + ', '.join(f'{b:#x}->{v:#x}' for b, v in sample))

    # 子数组：VA = table_base + entry（字节偏移）；读 4KB 逐 dword 至 0
    items_by_bucket = {}
    e8_ok = e8_bad = 0
    item_records = []
    for b, v in entries.items():
        sa_rva = TABLE + v
        try:
            sa = rpm(sa_rva, 4096)
        except RuntimeError as e:
            items_by_bucket[b] = {'entry': v, 'error': str(e)}
            continue
        items = []
        for j in range(1024):
            it = struct.unpack_from('<I', sa, j * 4)[0]
            if it == 0:
                break
            items.append(it)
        items_by_bucket[b] = {'entry': v, 'sa_rva': sa_rva, 'items': items}
        for it in items:
            # item 可能是 rva 形态或 low32-VA 形态，两种都试
            for cand in (it, it - low32 if it >= low32 else None):
                if cand is None or not (0x1000 <= cand < 0x435571c):
                    continue
                try:
                    pre = rpm(cand - 8, 8)
                except RuntimeError:
                    continue
                is_e8 = pre[5] == 0xE8
                rel_ok = False
                if is_e8:
                    rel = struct.unpack('<i', pre[1:5] if False else pre[5-4+4-4:0] or b'')[0] if False else None
                    rel = struct.unpack('<i', pre[5:9] if len(pre) >= 9 else pre[1:5])[0]
                # 简化：读 [cand-5, cand) 5B
                try:
                    b5 = rpm(cand - 5, 5)
                except RuntimeError:
                    continue
                if b5[0] == 0xE8:
                    rel = struct.unpack('<i', b5[1:5])[0]
                    tgt = cand + rel
                    if tgt == FUNC_RVA:
                        e8_ok += 1
                        item_records.append({'item': it, 'as_rva': cand, 'e8_to_runscript': True})
                    else:
                        e8_bad += 1
                        item_records.append({'item': it, 'as_rva': cand, 'e8_to': f'{tgt:#x}'})
                else:
                    e8_bad += 1
                    item_records.append({'item': it, 'as_rva': cand, 'e8': False})
                break
    n_items = sum(len(v.get('items', [])) for v in items_by_bucket.values())
    print(f'items 总数={n_items}；[item-5]==E8 且 rel32→RunScript：{e8_ok}；不符：{e8_bad}')
    print('item 样例（前 10）：')
    for r in item_records[:10]:
        print(f'  {r}')
finally:
    ctypes.windll.kernel32.CloseHandle(h)

json.dump({'pid': pid, 'base': base, 'low32': low32, 'table_rva': TABLE,
           'buckets_nonzero': {f'{b:#x}': v for b, v in entries.items()},
           'items_by_bucket': {f'{b:#x}': v for b, v in items_by_bucket.items()},
           'item_records': item_records[:2000]},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print(f'[ok] {OUT}')
