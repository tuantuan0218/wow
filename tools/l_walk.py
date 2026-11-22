# -*- coding: utf-8 -*-
# walk L: registry -> globals table -> find CastSpellByID -> value -> c.f
import ctypes, ctypes.wintypes as wt, struct, json

PID = 6008
BASE = 0x7ff7c5a80000
L = 0x17b6d0be2c8
G = 0x17b6d0be3b0
EXPECT_FN = BASE + 0x2cb7bf0

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else None

print('--- registry TValue @G+0xb8 ---')
reg = q(G, 0xb8)
tt = rd(G + 0xb8 + 8, 4)
print('registry value=%s tt=%s' % (hex(reg), tt.hex() if tt else None))

print('--- Table header dump @registry ---')
hdr = rd(reg, 0x40)
for i in range(0, 0x40, 8):
    v = struct.unpack_from('<Q', hdr, i)[0]
    print('  +0x%02x: 0x%016x' % (i, v))

print('--- registry Table raw bytes 0x10-0x20 ---')
print(rd(reg + 0x10, 0x10).hex())

# guess: array@0x20, node@0x28 (with +0x10 shift). TValue stride = 24
arr = q(reg, 0x20)
node = q(reg, 0x28)
print('array=%s node=%s' % (hex(arr) if arr else None, hex(node) if node else None))

# globals at registry index 2 (LUA_RIDX_GLOBALS) -> array[1], TValue stride 24
if arr:
    slot = arr + 0x18
    glob = q(slot)
    gtt = rd(slot + 8, 1)
    print('globals table value=%s tt=%s' % (hex(glob), gtt.hex()))
    gnode = q(glob, 0x28)
    garr = q(glob, 0x20)
    print('globals header 0x10-0x20:', rd(glob + 0x10, 0x10).hex())
    print('globals: array=%s node=%s' % (hex(garr), hex(gnode)))
    # brute node walk: try stride 48 (Node{key 24, val 24}); scan up to 1<<14 nodes
    found = []
    for stride, voff in ((48, 24), (40, 16), (32, 16)):
        for i in range(1 << 14):
            nk = gnode + i * stride
            kval = q(nk)
            if not kval or not (0x100000000 < kval < 0x800000000000):
                continue
            ktt = rd(kval + 0x10, 1)
            if not ktt or ktt[0] != 4:
                continue
            for doff in (0x18, 0x20, 0x28, 0x30):
                name = rd(kval + doff, 16)
                if name.startswith(b'CastSpellByID\0'):
                    vptr = q(nk + voff)
                    vtt = rd(nk + voff + 8, 1)
                    print('FOUND stride=%d doff=0x%x node#%d key=%s val=%s vtt=%s expect=%s MATCH=%s' %
                          (stride, doff, i, hex(kval), hex(vptr), vtt.hex(),
                           hex(EXPECT_FN), vptr == EXPECT_FN))
                    found.append((nk, vptr))
    if found:
        nk, vptr = found[0]
        if 0x100000000 < vptr < 0x800000000000:
            cl = rd(vptr, 0x80)
            print('closure dump:', cl.hex())
            for off in range(0, 0x80, 8):
                w = struct.unpack_from('<Q', cl, off)[0]
                if w == EXPECT_FN:
                    print('*** c.f at closure+0x%x == CastSpellByID_C' % off)
