# -*- coding: utf-8 -*-
# _chunks_decode.py — 解码 extra.bin 五个分块，验证是否 gate2b 子数组（dword items）
import json, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

meta, data = None, None
with open(r'D:\tdsh\wow\tools\_runscript_extra.bin', 'rb') as f:
    meta = json.loads(f.readline().decode('utf-8'))
    data = f.read()

wl = json.load(open(r'D:\tdsh\wow\tools\trap_branch_map.json', encoding='utf-8'))
whitelist = {int(x, 16) for x in wl.get('runscript_caller_whitelist_rvas', [])}

chunks = meta['chunks']          # {rva_str: size}，按插入序拼接
off = 0
for rva_s, size in chunks.items():
    rva = int(rva_s, 16)
    body = data[off:off+size]
    off += size
    print(f'\n== chunk {rva:#x} ({size}B, {size//4} dwords) 桶 {rva>>14:#x} ==')
    items, seen_zero = [], False
    for i in range(size // 4):
        v = struct.unpack_from('<I', body, i*4)[0]
        if v == 0:
            seen_zero = True
            break
        items.append(v)
    print(f'  终止于 0：{seen_zero}；items 数={len(items)}')
    print('  前 16：' + ', '.join(f'{x:#x}' for x in items[:16]))
    in_wl = [x for x in items if x in whitelist]
    in_bucket = [x for x in items if (x >> 14) == (rva >> 14)]
    print(f'  与 JSON 白名单交集={len(in_wl)}/{len(items)}；同桶(x>>14=={rva>>14:#x})={len(in_bucket)}/{len(items)}')
    print(f'  区间 [{min(items):#x},{max(items):#x}]' if items else '  空')
