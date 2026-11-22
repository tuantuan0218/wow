# -*- coding: utf-8 -*-
# B2 static step 3: how are "Usage: ..." strings referenced at all?
import struct, re, json

PATH = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(PATH, 'rb').read()
m = json.load(open(r'D:\tdsh\wow\tools\pe_map.json'))
image_base = m['image_base']
secs = {s['name']: s for s in m['sections']}
rd = secs['.rdata']
blob = data[rd['rawoff']:rd['rawoff'] + rd['rawsize']]

# 1) harvest all "Usage: X(...)" strings in .rdata
usages = {}
for mm in re.finditer(rb'Usage: [A-Za-z0-9_:.]+\(', blob):
    rva = rd['vaddr'] + mm.start()
    usages[rva] = blob[mm.start():mm.start()+80].split(b'\0')[0]
print('usage strings in .rdata: %d' % len(usages))

# 2) full lea rip-rel scan -> target set
t = secs['.text']
raw = data[t['rawoff']:t['rawoff'] + t['rawsize']]
pat = re.compile(rb'[\x48\x4c\x4d]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]')
targets = {}
for mm in pat.finditer(raw):
    off = mm.start()
    disp = struct.unpack_from('<i', raw, off + 3)[0]
    instr_rva = t['vaddr'] + off
    tgt = (image_base + instr_rva + 7 + disp) & 0xFFFFFFFFFFFFFFFF
    trva = tgt - image_base
    if 0 <= trva < 0x0A000000:
        targets.setdefault(trva, []).append(instr_rva)
print('total lea rip-rel targets in image: %d' % len(targets))

# 3) direct hits?
direct = [rva for rva in usages if rva in targets]
print('usage strings with direct lea: %d / %d' % (len(direct), len(usages)))
for rva in direct[:10]:
    print('  0x%x %r <- %d' % (rva, usages[rva][:40], len(targets[rva])))

# 4) 4-byte RVA table refs for a sample (incl CastSpellByID)
sample_rvas = [0x57ce778, 0x57ce550, 0x56c32e0] + sorted(usages)[:20]
for srva in sample_rvas:
    needle32 = struct.pack('<I', srva)
    hits = []
    for sname in ('.rdata', '.data', '.text'):
        s = secs[sname]
        b2 = data[s['rawoff']:s['rawoff'] + s['rawsize']]
        idx = 0
        while True:
            i = b2.find(needle32, idx)
            if i < 0: break
            hits.append((sname, s['vaddr'] + i))
            idx = i + 4
            if len(hits) > 8: break
    tag = (usages.get(srva) or b'')[:30]
    if hits:
        print('rva32 refs 0x%x %r: %s' % (srva, tag, hits[:8]))

# 5) what IS near our target: dump surrounding strings to understand the block
off0 = 0x57ce778 - rd['vaddr']
ctx = blob[off0-0x200:off0+0x200]
strs = re.findall(rb'[ -~]{6,}', ctx)
print('\nstrings around CastSpellByID usage:')
for s in strs: print('  %r' % s[:70])
