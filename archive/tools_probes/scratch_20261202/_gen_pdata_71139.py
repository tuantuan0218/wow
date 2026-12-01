# -*- coding: utf-8 -*-
# 从 71139 磁盘 Wow.exe 的 .pdata 重建函数边界表（替代 70959 的 pdata_funcs.json）
import struct, json, sys

EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
OUT = r'D:\tdsh\wow\tools\pdata_funcs.json'

raw = open(EXE, 'rb').read()
e = struct.unpack_from('<I', raw, 0x3C)[0]
nsec = struct.unpack_from('<H', raw, e + 6)[0]
optsz = struct.unpack_from('<H', raw, e + 20)[0]
sec0 = e + 24 + optsz
pdata = None
for i in range(nsec):
    s = sec0 + 40 * i
    name = raw[s:s+8].rstrip(b'\0').decode()
    vsz, va, rsz, ro = struct.unpack_from('<IIII', raw, s + 8)
    if name == '.pdata':
        pdata = (va, ro, rsz)
assert pdata, '.pdata 节没找到'
va, ro, rsz = pdata
print(f'.pdata VA={va:#x} RAW={ro:#x} RSZ={rsz:#x}')

funcs = []
cnt = rsz // 12
for i in range(cnt):
    s0, s1, _uw = struct.unpack_from('<III', raw, ro + i * 12)
    if s0 == 0 and s1 == 0:
        continue
    if not (0x1000 <= s0 < s1 <= 0x889b000):
        continue
    funcs.append((s0, s1, _uw))
# 去重排序
funcs = sorted(set(funcs))
json.dump(funcs, open(OUT, 'w'))
print(f'写入 {len(funcs)} 条函数边界 -> {OUT}')
print('样例:', [hex(f[0]) for f in funcs[:5]])
# strfind 新 rva 校验
for lo, hi, _ in funcs:
    if lo <= 0x42a7d30 < hi:
        print(f'strfind 0x42a7d30 落在 [{lo:#x},{hi:#x}) 长度 {hi-lo:#x} ✓')
        break
else:
    print('⚠ strfind 0x42a7d30 不在任何 pdata 边界内')
