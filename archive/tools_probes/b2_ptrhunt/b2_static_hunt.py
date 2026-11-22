# -*- coding: utf-8 -*-
# B2 static step 1: parse Wow.exe PE, dump section map, search .rdata for Usage anchors.
import struct, sys, json

PATH = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(PATH, 'rb').read()

pe_off = struct.unpack_from('<I', data, 0x3C)[0]
assert data[pe_off:pe_off+4] == b'PE\0\0'
num_sec = struct.unpack_from('<H', data, pe_off+6)[0]
opt_size = struct.unpack_from('<H', data, pe_off+20)[0]
opt = pe_off + 24
image_base = struct.unpack_from('<Q', data, opt+24)[0]
sec_off = opt + opt_size

sections = []
for i in range(num_sec):
    off = sec_off + i*40
    name = data[off:off+8].rstrip(b'\0').decode('ascii', 'replace')
    vsize, vaddr, rawsize, rawoff = struct.unpack_from('<IIII', data, off+8)
    sections.append(dict(name=name, vaddr=vaddr, vsize=vsize, rawoff=rawoff, rawsize=rawsize))

print('image_base = 0x%x' % image_base)
for s in sections:
    print('%-8s vaddr=0x%08x vsize=0x%08x raw=0x%08x/0x%08x' % (s['name'], s['vaddr'], s['vsize'], s['rawoff'], s['rawsize']))

def rva2off(rva):
    for s in sections:
        if s['vaddr'] <= rva < s['vaddr'] + s['vsize']:
            return s['rawoff'] + (rva - s['vaddr'])
    return None

needles = [
    b'Usage: CastSpellByID',
    b'CastSpellByID(spellID',
    b'spellID[, target]',
    b'Usage: UnitHealth',
    b'attempt to compare',
    b'Usage: CastSpellByName',
    b'Usage: RunScript',
]
# search whole file but tag by section
for nd in needles:
    hits = []
    start = 0
    while True:
        i = data.find(nd, start)
        if i < 0: break
        # which section?
        secname = '?'
        rva = None
        for s in sections:
            if s['rawoff'] <= i < s['rawoff'] + s['rawsize']:
                secname = s['name']
                rva = s['vaddr'] + (i - s['rawoff'])
                break
        hits.append((i, secname, rva))
        start = i + 1
        if len(hits) > 40: break
    print('%-28s %d hits' % (nd, len(hits)))
    for h in hits[:12]:
        print('    off=0x%x sec=%s rva=%s' % (h[0], h[1], ('0x%x' % h[2]) if h[2] is not None else '?'))

json.dump(dict(image_base=image_base, sections=sections), open(r'D:\tdsh\wow\tools\pe_map.json', 'w'))
print('pe_map.json saved')
