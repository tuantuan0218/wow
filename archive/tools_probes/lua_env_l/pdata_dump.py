# -*- coding: utf-8 -*-
# parse .pdata (RUNTIME_FUNCTION table) -> sorted list of (begin_rva, end_rva, unwind_rva)
import struct, json

PATH = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(PATH, 'rb').read()
m = json.load(open(r'D:\tdsh\wow\tools\pe_map.json'))
secs = {s['name']: s for s in m['sections']}
pd = secs['.pdata']
blob = data[pd['rawoff']:pd['rawoff'] + pd['rawsize']]
n = len(blob) // 12
funcs = []
for i in range(n):
    b, e, u = struct.unpack_from('<III', blob, i * 12)
    funcs.append((b, e, u))
funcs.sort()
json.dump(funcs, open(r'D:\tdsh\wow\tools\pdata_funcs.json', 'w'))
print('functions:', len(funcs))
print('first:', [hex(x) for x in funcs[0]])
print('last :', [hex(x) for x in funcs[-1]])
