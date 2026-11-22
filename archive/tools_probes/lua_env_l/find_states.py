# -*- coding: utf-8 -*-
# find ALL lua_States in RAM (structure-verified), group by G, test globals for 'print'
import ctypes, ctypes.wintypes as wt, struct, json, time, collections
import numpy as np

PID = 32828
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
BASE = int(lc['base'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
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

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print('regions:', len(regions), flush=True)

PTR_LO, PTR_HI = 0x100000000, 0x800000000000
CHUNK = 16 * 1024 * 1024
cands = []
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        if len(arr) < 20:
            off += n; continue
        limit = len(arr) - 8
        top = arr[5:]; base_ = arr[6:]; g = arr[7:]; ci = arr[8:]
        m = (base_[:limit] > PTR_LO) & (base_[:limit] < PTR_HI) \
            & (top[:limit] >= base_[:limit]) & (top[:limit] - base_[:limit] < 0x200000) \
            & (g[:limit] > PTR_LO) & (g[:limit] < PTR_HI) \
            & (ci[:limit] > PTR_LO) & (ci[:limit] < PTR_HI)
        for k in np.nonzero(m)[0][:6000]:
            cands.append(base + off + int(k) * 8)
        off += n
print('prefilter: %d (%.0fs)' % (len(cands), time.time() - t0), flush=True)

# verify with BYTE tt check and G consistency
states = {}
for P in cands:
    Lb = rd(P, 0xe0)
    if len(Lb) < 0xe0: continue
    top, base_, g, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
    if not (base_ <= top and top - base_ < 0x200000): continue
    cib = rd(ci, 0x10)
    if len(cib) < 0x10: continue
    func = struct.unpack_from('<Q', cib, 8)[0]
    if not (base_ - 0x3000 <= func <= top + 0x3000): continue
    fb = rd(func, 0x10)
    if len(fb) < 0x10: continue
    if fb[8] != 6: continue
    # G sanity: registry at G+0xb8 -> tt byte == 5
    reg_tt = rd(q(g + 0xb8) + 0x10, 1) if q(g + 0xb8) else None
    if not reg_tt or reg_tt[0] != 5: continue
    states[P] = {'L': P, 'G': g, 'top': top, 'base': base_}
print('verified states:', len(states), flush=True)

byG = collections.defaultdict(list)
for s in states.values():
    byG[s['G']].append(s['L'])
for g, ls in byG.items():
    print('G=%s  states=%d  e.g. %s' % (hex(g), len(ls), [hex(x) for x in ls[:3]]))

def globals_node(G):
    reg = q(G + 0xb8)
    arr = q(reg + 0x20)
    glob = q(arr + 0x18)
    return q(glob + 0x28)

def has_name(node, name_b, cap=1 << 17):
    for i in range(cap):
        kval = q(node + i * 48 + 24)
        if not kval or not (0x100000000 < kval < 0x800000000000): continue
        tt = rd(kval + 0x10, 1)
        if not tt or tt[0] != 4: continue
        lnb = rd(kval + 0x18, 8)
        if len(lnb) < 8: continue
        ln = struct.unpack('<Q', lnb)[0]
        if ln != len(name_b): continue
        s = rd(kval + 0x20, ln + 1)
        if s[:ln] == name_b:
            return True
    return False

result = []
for g, ls in byG.items():
    node = globals_node(g)
    if not node: continue
    hp = has_name(node, b'print')
    hu = has_name(node, b'UnitHealth')
    hr = has_name(node, b'RunScript')
    hm = has_name(node, b'RunMacro')
    print('G=%s print=%s UnitHealth=%s RunScript=%s RunMacro=%s' % (hex(g), hp, hu, hr, hm), flush=True)
    result.append({'G': hex(g), 'Ls': [hex(x) for x in ls], 'print': hp, 'UnitHealth': hu,
                   'RunScript': hr, 'RunMacro': hm})
json.dump(result, open(r'D:\tdsh\wow\tools\all_states.json', 'w'), indent=1)
print('saved all_states.json')
