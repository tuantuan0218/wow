# -*- coding: utf-8 -*-
# B2 live round 7: scan LIVE .text (decrypted pages after user loop) for
# lea rip-rel references to the Usage strings.
import ctypes, ctypes.wintypes as wt, struct, re, json, time

PID = 6008
BASE = 0x7ff7c5a80000
TEXT_LO = BASE + 0x1000
TEXT_SIZE = 0x44d52ec
USAGE_ID = BASE + 0x57ce778
USAGE_NAME = BASE + 0x57ce550
WIN_LO, WIN_HI = BASE + 0x57ce000, BASE + 0x57d0000

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

pat = re.compile(rb'[\x48\x4c\x4d]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]')
CHUNK = 4 * 1024 * 1024
hits = []
near = {}
t0 = time.time()
scanned = 0
for off in range(0, TEXT_SIZE, CHUNK):
    va = TEXT_LO + off
    data = rd(va, min(CHUNK, TEXT_SIZE - off))
    if not data:
        continue
    scanned += len(data)
    for m in pat.finditer(data):
        disp = struct.unpack_from('<i', data, m.start() + 3)[0]
        instr = va + m.start()
        tgt = instr + 7 + disp
        if tgt == USAGE_ID or tgt == USAGE_NAME:
            hits.append((instr, tgt))
        elif WIN_LO <= tgt < WIN_HI:
            near.setdefault(tgt, []).append(instr)
print('scanned %.1fMB in %.0fs' % (scanned / 1e6, time.time() - t0))
print('DIRECT usage lea hits: %d' % len(hits))
for instr, tgt in hits:
    print('  lea @rva 0x%08x -> %s' % (instr - BASE, hex(tgt - BASE)))
print('nearby window refs: %d strings' % len(near))
for tgt in sorted(near)[:20]:
    s = rd(tgt, 48).split(b'\0')[0]
    print('  str@rva 0x%x %r <- %d lea (e.g. @rva 0x%x)' % (tgt - BASE, s[:44], len(near[tgt]), near[tgt][0] - BASE))
json.dump({'hits': [{'instr_rva': hex(i - BASE), 'target_rva': hex(t - BASE)} for i, t in hits]},
          open(r'D:\tdsh\wow\tools\b2_lea_live.json', 'w'))
