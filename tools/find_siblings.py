# -*- coding: utf-8 -*-
# sibling hunt: scan RAM for qword == G (our VM's global_State); every hit at
# [P+0x38] makes P a candidate lua_State of the SAME VM. Verify layout & check
# each candidate's globals for 'print'/'RunMacro' (they share G -> same globals).
# ALSO: if found states differ only by coroutine, main state = the one whose
# ci-chain func differs; we mostly care to CONFIRM single-VM theory.
import ctypes, ctypes.wintypes as wt, struct, json, time

PID = 32828
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
G = int(lc['G'], 16)
L0 = int(lc['L'], 16)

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

needle = struct.pack('<Q', G)
hits = []
CHUNK = 16 * 1024 * 1024
t0 = time.time()
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        i = data.find(needle)
        while i >= 0:
            hits.append(base + off + i)
            i = data.find(needle, i + 8)
        off += n
print('G refs: %d (%.0fs)' % (len(hits), time.time() - t0), flush=True)

ok_ptr = lambda v: 0x100000000 < v < 0x800000000000
states = []
for a in hits:
    P = a - 0x38
    if P <= 0: continue
    Lb = rd(P, 0xe0)
    if len(Lb) < 0xe0: continue
    top, base_, g, ci = struct.unpack_from('<QQQQ', Lb, 0x28)
    if g != G: continue
    if not (ok_ptr(top) and ok_ptr(base_) and ok_ptr(ci)): continue
    if not (base_ <= top and top - base_ < 0x200000): continue
    states.append(P)
print('sibling states:', [hex(s) for s in states], ' known L0=%s' % hex(L0))
