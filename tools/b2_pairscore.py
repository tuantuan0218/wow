# -*- coding: utf-8 -*-
# B2 live round 3: score offset-pair candidates by validating that
# base + u32 entries land on "Usage: " strings in the image .rdata.
import ctypes, ctypes.wintypes as wt, struct, json, re, sys

PID = 6008
BASE = 0x7ff7c5a80000
RVA_NAME, RVA_ID = 0x57ce550, 0x57ce778
DELTA = RVA_ID - RVA_NAME

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# 1) harvest usage rvas from DISK .rdata (plaintext)
data = open(r'D:\World of Warcraft\_forever_\Wow.exe', 'rb').read()
m = json.load(open(r'D:\tdsh\wow\tools\pe_map.json'))
secs = {s['name']: s for s in m['sections']}
rdsec = secs['.rdata']
blob = data[rdsec['rawoff']:rdsec['rawoff'] + rdsec['rawsize']]
usage_rvas = sorted(rdsec['vaddr'] + mm.start() for mm in re.finditer(rb'Usage: [A-Za-z0-9_:.]+\(', blob))
usage_set = set(usage_rvas)
pairs_delta = [r for r in usage_rvas if r + DELTA in usage_set]
print('usage rvas:', len(usage_rvas), ' delta-pairs:', len(pairs_delta))

cands = json.load(open(r'D:\tdsh\wow\tools\b2_pair_hits.json'))['pairs']
print('candidates:', len(cands))

best = []
for c in cands:
    addr = int(c['addr'], 16); stride = c['stride']; off = int(c['off32'], 16)
    # implied base candidates: r1 is the usage rva of the FIRST u32
    for r1 in pairs_delta:
        B = r1 - off
        if B < -0x6000000 or B > 0x6000000: continue
        # validate window: read 64 entries at stride
        win = rd(addr, 64 * stride)
        if len(win) < 64 * stride: continue
        good = 0; total = 0
        for k in range(64):
            v = struct.unpack_from('<I', win, k * stride)[0]
            if not (0x10000 < v < 0x6000000): continue
            total += 1
            rva = B + v
            if rva in usage_set: good += 1
        if good >= 3:
            best.append((good, total, addr, stride, B))
            print('score %2d/%2d @%s stride=%d base=0x%x' % (good, total, hex(addr), stride, B))

best.sort(reverse=True)
json.dump([{'addr': hex(a), 'stride': s, 'base': hex(b), 'good': g, 'total': t} for g, t, a, s, b in best],
          open(r'D:\tdsh\wow\tools\b2_scored.json', 'w'), indent=1)
print('scored candidates:', len(best), '-> b2_scored.json')
