# -*- coding: utf-8 -*-
# B2 live round 4: maybe runtime uses a HEAP COPY of the usage strings.
# 1) find all live copies of the CastSpellByID usage string (image + heap)
# 2) sweep RAM for 8-byte pointers to ANY copy -> registration entry
# 3) dump entries w/ nearby .text pointers
import ctypes, ctypes.wintypes as wt, struct, json, time

PID = 6008
BASE = 0x7ff7c5a80000
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000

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

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08, 0x20, 0x40):
        regions.append((base, mbi.RegionSize, mbi.Type))
    addr = base + max(mbi.RegionSize, 0x1000)

NEEDLE = b'Usage: CastSpellByID(spellID'
CHUNK = 16 * 1024 * 1024
copies = []
t0 = time.time()
for base, size, typ in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        i = data.find(NEEDLE)
        while i >= 0:
            copies.append((base + off + i, typ))
            i = data.find(NEEDLE, i + 1)
        off += n
print('string copies (%d, %.0fs):' % (len(copies), time.time() - t0))
for a, t in copies:
    print('  %s type=0x%x %s' % (hex(a), t, '(image)' if BASE <= a < BASE + 0x9000000 else '(heap/other)'))

# pointer sweep for each copy
needles = {struct.pack('<Q', a): a for a, t in copies}
hits = []
t0 = time.time()
for base, size, typ in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        for nd, tgt in needles.items():
            i = data.find(nd)
            while i >= 0:
                hits.append((base + off + i, tgt))
                i = data.find(nd, i + 1)
        off += n
print('pointer hits (%d, %.0fs):' % (len(hits), time.time() - t0))
result = []
for a, tgt in hits:
    ctx = rd(a - 0x40, 0xC0)
    entry = {'addr': hex(a), 'points_to': hex(tgt)}
    if len(ctx) == 0xC0:
        words = struct.unpack('<24Q', ctx)
        entry['nearby_text_ptrs'] = [hex(w) for w in words if TEXT_LO <= w <= TEXT_HI]
    result.append(entry)
    print(json.dumps(entry))
json.dump(result, open(r'D:\tdsh\wow\tools\b2_strptr_hits.json', 'w'), indent=1)
print('saved b2_strptr_hits.json')
