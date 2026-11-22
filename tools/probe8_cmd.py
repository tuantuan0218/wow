# -*- coding: utf-8 -*-
# probe8 commander: trigger capture, harvest .text return addresses from stacks.
import ctypes, struct, json, time, sys, collections

BASE = 0x7ff7c5a80000
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000
SHM_SIZE = 0x100000
STACK_MAX = 0x8000
REC_SIZE = 0x20 + STACK_MAX

k32 = ctypes.WinDLL('kernel32')
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]

mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe8Shm')
if not mf:
    print('[!] shm not found'); sys.exit(1)
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM_SIZE)
if not shm:
    print('[!] map failed'); sys.exit(1)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

magic = peek('<Q', 0)
hb = peek('<I', 8)
print('[+] shm magic=0x%x hb=%d' % (magic, hb))
assert magic == 0x50524F38

nround = int(sys.argv[1]) if len(sys.argv) > 1 else 6
interval = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
all_hits = collections.Counter()
rounds = []
for r in range(nround):
    ctypes.memset(shm + 0x28, 0, 4)
    # write cmd=2
    ctypes.memmove(shm + 0x10, struct.pack('<I', 2), 4)
    t0 = time.time()
    while time.time() - t0 < 5:
        st = peek('<I', 0x28)
        if st == 2:
            break
        time.sleep(0.01)
    nrec = peek('<I', 0x30)
    print('[round %d] status=%d nrec=%d' % (r, peek('<I', 0x28), nrec))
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
        for w in textptrs:
            all_hits[w] += 1
        recs.append({'tid': tid, 'rip': hex(rip), 'rsp': hex(rsp),
                     'n_textptr': len(textptrs),
                     'text_ptrs': [hex(w) for w in textptrs]})
        print('  tid=%d rip=%s rsp=%s textptrs=%d' % (tid, hex(rip), hex(rsp), len(textptrs)))
    rounds.append(recs)
    time.sleep(interval)

json.dump({'base': hex(BASE), 'rounds': rounds,
           'top': [(hex(a), c) for a, c in all_hits.most_common(200)]},
          open(r'D:\tdsh\wow\tools\probe8_stacks.json', 'w'), indent=1)
print('[+] saved probe8_stacks.json')
print('[top return addresses]')
for a, c in all_hits.most_common(25):
    print('  %s x%d  (rva 0x%x)' % (hex(a), c, a - BASE))
