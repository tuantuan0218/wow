# -*- coding: utf-8 -*-
# B2 static step 2: find xrefs to Usage: CastSpellByID string (rva 0x57ce778)
# 1) rip-relative lea in .text  2) absolute pointer in .rdata/.data
import struct, re, json

PATH = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(PATH, 'rb').read()
m = json.load(open(r'D:\tdsh\wow\tools\pe_map.json'))
image_base = m['image_base']
secs = {s['name']: s for s in m['sections']}

TARGET_RVA = 0x57ce778
target_va = image_base + TARGET_RVA

def rva_of_off(off):
    for s in m['sections']:
        if s['rawoff'] <= off < s['rawoff'] + s['rawsize']:
            return s['vaddr'] + (off - s['rawoff'])
    return None

# --- 1) rip-rel lea scan in .text ---
t = secs['.text']
raw = data[t['rawoff']:t['rawoff'] + t['rawsize']]
pat = re.compile(rb'[\x48\x4c\x4d]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]')
hits = []
for mm in pat.finditer(raw):
    off = mm.start()
    disp = struct.unpack_from('<i', raw, off + 3)[0]
    instr_rva = t['vaddr'] + off
    end_va = image_base + instr_rva + 7
    tgt = (end_va + disp) & 0xFFFFFFFFFFFFFFFF
    if tgt == target_va:
        reg = (mm.group(0)[2] >> 3) & 7
        if mm.group(0)[0] == 0x4D: reg += 8
        hits.append((instr_rva, reg))
print('lea xrefs to Usage:CastSpellByID @rva 0x%x: %d' % (TARGET_RVA, len(hits)))
for rva, reg in hits:
    print('  .text rva=0x%x  lea r%d, [rip+disp]' % (rva, reg))

# also nearby string refs (whole Usage block may be referenced by a table): scan for any xref into 0x57ce750..0x57ce7a0
near = {}
for mm in pat.finditer(raw):
    off = mm.start()
    disp = struct.unpack_from('<i', raw, off + 3)[0]
    instr_rva = t['vaddr'] + off
    end_va = image_base + instr_rva + 7
    tgt = (end_va + disp) & 0xFFFFFFFFFFFFFFFF
    trva = tgt - image_base
    if 0x57ce000 <= trva <= 0x57cf000:
        near.setdefault(trva, []).append(instr_rva)
print('\nnearby .rdata 0x57ce000-0x57cf000 string refs:')
for trva in sorted(near):
    # peek string
    soff = secs['.rdata']['rawoff'] + (trva - secs['.rdata']['vaddr'])
    s = data[soff:soff+64].split(b'\0')[0]
    print('  str@rva 0x%x %-40r <- %d lea' % (trva, s[:40], len(near[trva])))

# --- 2) absolute pointer in .rdata/.data ---
needle = struct.pack('<Q', target_va)
for sname in ('.rdata', '.data'):
    s = secs[sname]
    blob = data[s['rawoff']:s['rawoff'] + s['rawsize']]
    idx = 0; cnt = []
    while True:
        i = blob.find(needle, idx)
        if i < 0: break
        cnt.append(s['vaddr'] + i)
        idx = i + 1
        if len(cnt) > 20: break
    print('abs ptr in %s: %d' % (sname, len(cnt)), ['0x%x' % c for c in cnt[:10]])
