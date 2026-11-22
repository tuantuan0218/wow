# -*- coding: utf-8 -*-
# probe10 commander: full-thread capture, harvest .text return addresses.
import ctypes, struct, json, time, sys, collections

BASE = 0x7ff7c5a80000
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000
SHM_SIZE = 0x800000
STACK_MAX = 0x3000
REC_SIZE = 0x20 + STACK_MAX
MAGIC = 0x50524F3A

k32 = ctypes.WinDLL('kernel32')
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]

mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe10Shm')
if not mf:
    print('[!] shm not found'); sys.exit(1)
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM_SIZE)
if not shm:
    print('[!] map failed'); sys.exit(1)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

assert peek('<Q', 0) == MAGIC, hex(peek('<Q', 0))
print('[+] shm ok hb=%d' % peek('<I', 8))

nround = int(sys.argv[1]) if len(sys.argv) > 1 else 5
interval = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
all_hits = collections.Counter()
tid_hits = collections.Counter()
rounds = []
for r in range(nround):
    ctypes.memset(shm + 0x28, 0, 4)
    ctypes.memmove(shm + 0x10, struct.pack('<I', 2), 4)
    t0 = time.time()
    while time.time() - t0 < 8:
        if peek('<I', 0x28) == 2:
            break
        time.sleep(0.01)
    nrec = peek('<I', 0x30)
    print('[round %d] nrec=%d' % (r, nrec), flush=True)
    recs = []
    for i in range(nrec):
        off = 0x100 + i * REC_SIZE
        tid = peek('<I', off)
        rip = peek('<Q', off + 8)
        rsp = peek('<Q', off + 0x10)
        slen = peek('<Q', off + 0x18)
        stack = ctypes.string_at(shm + off + 0x20, slen)
        words = struct.unpack('<%dQ' % (len(stack) // 8), stack)
        textptrs = [w for w in words if TEXT_LO <= w <= TEXT_HI]
        if textptrs:
            for w in textptrs:
                all_hits[w] += 1
            tid_hits[tid] += 1
            recs.append({'tid': tid, 'rip': hex(rip), 'rsp': hex(rsp),
                         'text_ptrs': [hex(w) for w in textptrs]})
    print('  threads with .text on stack: %d' % len(recs))
    for rc in recs[:6]:
        print('  tid=%d rip=%s ntext=%d' % (rc['tid'], rc['rip'], len(rc['text_ptrs'])))
    rounds.append(recs)
    # save raw records for this round
    raw = {'base': hex(BASE), 'records': []}
    for i in range(nrec):
        off = 0x100 + i * REC_SIZE
        raw['records'].append({
            'tid': peek('<I', off), 'rip': hex(peek('<Q', off + 8)),
            'rsp': hex(peek('<Q', off + 0x10)),
            'stack': ctypes.string_at(shm + off + 0x20, peek('<Q', off + 0x18)).hex()})
    json.dump(raw, open(r'D:\tdsh\wow\tools\probe10_raw_round%d.json' % r, 'w'))
    time.sleep(interval)

json.dump({'base': hex(BASE), 'rounds': rounds,
           'top': [(hex(a), c) for a, c in all_hits.most_common(300)],
           'tids': dict(tid_hits)},
          open(r'D:\tdsh\wow\tools\probe10_stacks.json', 'w'), indent=1)
print('[+] saved probe10_stacks.json')
print('[top return addresses (rva)]')
for a, c in all_hits.most_common(30):
    print('  rva 0x%08x x%d' % (a - BASE, c))
