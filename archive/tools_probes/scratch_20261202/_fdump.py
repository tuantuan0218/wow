# -*- coding: utf-8 -*-
# _fdump.py — 第一发决定性探针：按 lsizenode 精确统计全部可达 globals 表的槽与键，
#             并全堆 ASCII 扫关键名（PBRBuild / PBRNextSpellID / FlashTapDriverDB）。
#
# 为什么（2026-11-26 03:5x）：
#   pbread 旧 walk 盲扫 1<<18 槽，越过 node 数组读堆噪声 → 判据被污染。
#   实测 l_gt lsizenode=2^16、registry[2]=2^0（dummynode@.text）。收口后才知道
#   「插件 globals 到底在不在」。同时用全堆 ASCII 扫交叉验证（比表走查更硬：
#   PBRotate.lua:1568 载入即无条件写 _G.PBRBuild="v11-gcd"）。
import sys, os, struct, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import pbread

PID = int(sys.argv[1])
gr = pbread.GlobalReader(PID, verbose=False)
print(f'BASE={gr.BASE:#x} L={gr.L:#x}')

# ── 1) 精确表统计 ────────────────────────────────────────────
tables = list(gr.tables())
# 追加：CastSpellByID 闭包的 env、xpcall 闭包的 env（若不同）
seen = {t for _n, t in tables}
for nm in ('CastSpellByID', 'xpcall', 'strfind'):
    tt, clo = gr.read(nm)
    if tt == 6:
        env = gr.q(clo, 0x20)
        if 0x100000000 < env < 0x800000000000 and env not in seen \
                and gr.b1(env, 0x10) == 5:
            seen.add(env)
            tables.append((f'env({nm})', env))

allnames = {}
print('\n=== 表清单（按 lsizenode 收口）===')
for tname, tbl in tables:
    ls = gr.b1(tbl, 0x13)
    slots = gr.node_size(tbl)
    node = gr.q(tbl, 0x28)
    print(f'  {tname:18s} tbl={tbl:#x} lsizenode={ls} slots={slots} node={node:#x}')
    if not slots or not (0x100000000 < node < 0x800000000000):
        print('    （dummynode/无效，跳过）')
        continue
    nkeys = 0
    for i in range(slots):
        nk = node + i * 48
        kptr = gr.q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if gr.b1(kptr + 0x10) not in (4, 20):
            continue
        ln = gr.q(kptr, 0x18)
        if not (0 < ln < 512):
            continue
        nb = gr.rd(kptr + 0x20, ln)
        if not nb:
            continue
        try:
            nm = nb.decode('utf-8')
        except Exception:
            nm = nb.decode('latin-1')
        allnames.setdefault(nm, []).append((tname, i))
        nkeys += 1
    print(f'    → {nkeys} 个字符串键')

print(f'\n=== 唯一键名合计 {len(allnames)} ===')
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_fdump_names.txt')
with open(out, 'w', encoding='utf-8') as f:
    for nm in sorted(allnames):
        f.write(f'{nm}\t{len(allnames[nm])}\t{allnames[nm][0][0]}\n')
print(f'已写 {out}')

for probe in ('PBRBuild', 'PBRLoadAt', 'PBRNextSpellID', 'FlashTapDriverDB',
              'PBRInitCount', 'PBRPainBeat', 'DoTimerForeverDB', 'pcall',
              'RunScript', 'LoadAddOn', 'C_AddOns', 'UnitAffectingCombat',
              'PixelBridgeDB', 'CastSpellByID', 'strfind', 'xpcall'):
    hit = allnames.get(probe)
    print(f'  {"FOUND" if hit else "MISS "} {probe:22s}'
          + (f'  ×{len(hit)} (first {hit[0][0]})' if hit else ''))
