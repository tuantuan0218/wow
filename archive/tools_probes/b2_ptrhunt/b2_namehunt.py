# -*- coding: utf-8 -*-
# B2 live round 6: find interned TString "CastSpellByID" in the live VM heap,
# then find table Nodes pointing at it -> adjacent TValue -> C closure -> func.
# TString layout (observed): +0x00 next, +0x08 tt(u32=4)|hash(u32), +0x10 len(u64), +0x18 data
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
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p and wt.DWORD or ctypes.c_void_p, ctypes.c_size_t]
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
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print('regions:', len(regions), flush=True)

NAME = b'CastSpellByID\0'
CHUNK = 16 * 1024 * 1024
t0 = time.time()
candidates = []
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        i = data.find(NAME)
        while i >= 0:
            addr_hit = base + off + i
            # validate TString header at data-0x18
            if i >= 0x18:
                tt, length = struct.unpack_from('<II', data, i - 0x10)  # tt at -0x10? no: tt/hash qword at -0x10, len at -8
                tt = struct.unpack_from('<I', data, i - 0x10)[0]
                length = struct.unpack_from('<Q', data, i - 0x8)[0]
                if tt == 4 and length == len(NAME) - 1:
                    candidates.append(addr_hit - 0x18)
            i = data.find(NAME, i + 1)
        off += n
print('tstring candidates (%d, %.0fs):' % (len(candidates), time.time() - t0))
for c in candidates:
    print('  obj @%s' % hex(c))

# sweep for pointers to candidates
needles = {struct.pack('<Q', c): c for c in candidates}
hits = []
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        for nd, c in needles.items():
            i = data.find(nd)
            while i >= 0:
                hits.append((base + off + i, c))
                i = data.find(nd, i + 1)
        off += n
print('pointer hits (%d, %.0fs):' % (len(hits), time.time() - t0))
out = []
for a, c in hits:
    ctx = rd(a - 0x30, 0x80)
    words = struct.unpack('<%dQ' % (len(ctx) // 8), ctx) if ctx else []
    tp = [hex(w) for w in words if TEXT_LO <= w <= TEXT_HI]
    out.append({'hit': hex(a), 'obj': hex(c), 'text_ptrs_nearby': tp,
                'ctx': [hex(w) for w in words]})
    print(json.dumps({'hit': hex(a), 'obj': hex(c), 'text_ptrs_nearby': tp}))
json.dump(out, open(r'D:\tdsh\wow\tools\b2_name_hits.json', 'w'), indent=1)
print('saved b2_name_hits.json')
