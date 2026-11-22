# -*- coding: utf-8 -*-
# B2 live round 5: found live TString "Usage: CastSpellByID(spellID[, target])"
# object @0x17c1a0a9198 (data@+0x18). Sweep RAM for pointers to the object
# (string table bucket / TValue / doc table). Also dump neighborhood strings.
import ctypes, ctypes.wintypes as wt, struct, json, time

PID = 6008
OBJ = 0x17c1a0a9198
BASE = 0x7ff7c5a80000

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# neighborhood: dump printable strings in 0x17c1a0a9000..0x17c1a0ab000
blk = rd(0x17c1a0a9000, 0x2000)
import re
print('--- neighborhood strings ---')
for m in re.finditer(rb'[ -~]{10,}', blk):
    print('  0x%x: %r' % (0x17c1a0a9000 + m.start(), m.group(0)[:60]))

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08, 0x20, 0x40):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

needles = {struct.pack('<Q', OBJ): 'obj'}
# also try data pointer (raw char*) and header variants
needles[struct.pack('<Q', OBJ + 0x18)] = 'data'
hits = []
t0 = time.time()
CHUNK = 16 * 1024 * 1024
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        for nd, tag in needles.items():
            i = data.find(nd)
            while i >= 0:
                hits.append((base + off + i, tag))
                i = data.find(nd, i + 1)
        off += n
print('--- pointer hits (%d, %.0fs) ---' % (len(hits), time.time() - t0))
out = []
for a, tag in hits:
    ctx = rd(a - 0x80, 0x180)
    words = struct.unpack('<%dQ' % (len(ctx) // 8), ctx) if ctx else []
    entry = {'addr': hex(a), 'tag': tag,
             'nearby_ptrs': [hex(w) for w in words if 0x10000 < w < 0x800000000000]}
    out.append(entry)
    print(json.dumps(entry))
json.dump(out, open(r'D:\tdsh\wow\tools\b2_objref_hits.json', 'w'), indent=1)
print('saved b2_objref_hits.json')
