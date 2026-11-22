# -*- coding: utf-8 -*-
# probe11 commander: set L, enum globals, call UnitHealth("player") -> HP!
import ctypes, struct, json, time, sys

SHM_SIZE = 0x100000
MAGIC = 0x50524F3B
L = 0x17b6d0be2c8
UNITHEALTH_FN = 0x7ff7c7a27b50      # BASE + 0x1fa7b50
UNITHEALTH_CLOSURE = 0x17b9dd7c748

k32 = ctypes.WinDLL('kernel32')
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
mf = k32.OpenFileMappingW(0xF001F, False, 'Global\\PBProbe11Shm')
if not mf:
    print('[!] shm missing'); sys.exit(1)
shm = k32.MapViewOfFile(mf, 0xF001F, 0, 0, SHM_SIZE)

def peek(fmt, off):
    return struct.unpack_from(fmt, ctypes.string_at(shm + off, struct.calcsize(fmt)))[0]

def poke(data, off):
    ctypes.memmove(shm + off, data, len(data))

def wait_done(timeout=8):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if peek('<I', 0x28) == 2:
            return True
        time.sleep(0.01)
    return False

assert peek('<Q', 0) == MAGIC, hex(peek('<Q', 0))
print('[+] probe11 shm ok hb=%d' % peek('<I', 8))

# cmd6: set L
ctypes.memset(shm + 0x28, 0, 4)
poke(struct.pack('<Q', L), 0x18)
poke(struct.pack('<I', 6), 0x10)
assert wait_done(); print('[+] L set')

# cmd4: enum globals
ctypes.memset(shm + 0x28, 0, 4)
poke(struct.pack('<I', 4), 0x10)
assert wait_done()
used = peek('<Q', 0x58)
text = ctypes.string_at(shm + 0x100, used).decode('utf-8', 'replace')
entries = [e for e in text.split(',') if e]
print('[+] globals enumerated: %d entries' % len(entries))
json.dump(entries, open(r'D:\tdsh\wow\tools\globals_map.json', 'w'))
for e in entries:
    if any(k in e for k in ('UnitHealth', 'CastSpell', 'UnitPower', 'UnitName', 'GetPlayer', 'UnitAffecting')):
        print('   ', e)

# cmd5: call UnitHealth("player")
ctypes.memset(shm + 0x28, 0, 4)
poke(struct.pack('<Q', UNITHEALTH_FN), 0x18)
poke(struct.pack('<Q', UNITHEALTH_CLOSURE), 0x20)
poke(b'player\0', 0x200)
poke(struct.pack('<Q', 1), 0x24)
poke(struct.pack('<I', 5), 0x10)
ok = wait_done()
st = peek('<I', 0x28)
print('[call] status=%d' % st)
if ok:
    rv, rt, rx = peek('<Q', 0x30), peek('<Q', 0x38), peek('<Q', 0x40)
    ret = peek('<i', 0x48)
    curtop = peek('<Q', 0x50)
    print('[call] ret=%d value=0x%016x tt=%d extra=0x%x curtop=%s' % (ret, rv, rt, rx, hex(curtop)))
    f = struct.unpack('<d', struct.pack('<Q', rv))[0]
    print('[call] as double:', f, ' as int:', rv)
