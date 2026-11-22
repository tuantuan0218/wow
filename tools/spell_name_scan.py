# -*- coding: utf-8 -*-
# spell_name_scan.py - 搜 buff/debuff 法术名 TString -> 引用槽 -> aura 条目
import ctypes, ctypes.wintypes as wt, struct, sys, json
import numpy as np

PID = 22312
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
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)

NAMES = ['真言术：韧'.encode('utf-8'), '心灵之火'.encode('utf-8'),
         '神圣之灵'.encode('utf-8'), '暗影形态'.encode('utf-8'),
         '暗言术：痛'.encode('utf-8'), '瘟疫'.encode('utf-8'),
         '吸血鬼的拥抱'.encode('utf-8')]
str_addrs = {}
CH = 16 * 1024 * 1024
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        for nd in NAMES:
            if nd in str_addrs: continue
            j = data.find(nd)
            while j >= 0:
                va = base + off + j
                head = rd(va - 0x20, 0x20)
                if head and head[0x10] == 4:
                    ln = struct.unpack('<Q', head[0x18:0x20])[0]
                    if ln == len(nd):
                        str_addrs[nd] = va
                        break
                j = data.find(nd, j + 1)
        off += n
    if len(str_addrs) == len(NAMES):
        break
for nd, va in str_addrs.items():
    print(f"TString {nd.decode()} data={va:#x} head={va-0x20:#x}")
missing = [nd.decode() for nd in NAMES if nd not in str_addrs]
if missing:
    print("missing:", missing)

# 引用搜索
targets = {va - 0x20: nd for nd, va in str_addrs.items()}
refs = []
for base, size in regions:
    off = 0
    while off < size:
        n = min(CH, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        for tva, nd in targets.items():
            idx = np.nonzero(arr == tva)[0]
            for k in idx:
                refs.append((base + off + int(k) * 8, nd))
        off += n
print(f"--- refs: {len(refs)} ---")
for va, nd in refs[:40]:
    raw = rd(va - 0x40, 0xC0)
    if not raw: continue
    m = len(raw)//4
    u = struct.unpack(f'<{m}I', raw)
    f = struct.unpack(f'<{m}f', raw)
    small = [(hex(va-0x40+i*4), u[i]) for i in range(m) if 100 <= u[i] <= 60000][:6]
    flts = [(hex(va-0x40+i*4), round(f[i],1)) for i in range(m) if 1.0 < abs(f[i]) < 4000][:4]
    print(f"ref@{va:#x} {nd.decode()}: ints={small} floats={flts}")
json.dump([(hex(v), n.decode('utf-8')) for v, n in refs],
          open(r"D:\tdsh\wow\tools\spell_name_refs.json", "w"), ensure_ascii=False, indent=1)
print("saved spell_name_refs.json")
