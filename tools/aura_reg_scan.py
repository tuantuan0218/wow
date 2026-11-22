# -*- coding: utf-8 -*-
# aura_reg_scan.py - 搜 .rdata 注册字符串 -> 数据段指针引用 -> luaL_Reg 数组 -> 全套 aura API 活体地址
import ctypes, ctypes.wintypes as wt, struct, sys, json
import numpy as np

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16)
TEXT_LO, TEXT_HI = BASE + 0x1000, BASE + 0x44d7000
NEEDLES = [b"GetAuraDataByIndex\x00", b"ForUnitAuras\x00", b"C_UnitAuras\x00",
           b"GetAuraDataBySlot\x00", b"GetUnitAura\x00"]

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
print(f"regions: {len(regions)}")

CHUNK = 16 * 1024 * 1024
# 1) 找字符串活体地址
str_addr = {}
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        for nd in NEEDLES:
            if nd in str_addr: continue
            j = data.find(nd)
            while j >= 0:
                str_addr[nd] = base + off + j
                break
            # find first only
        off += n
    if len(str_addr) == len(NEEDLES):
        break
for nd, va in str_addr.items():
    print(f"str {nd[:-1].decode()!r} @ {hex(va)}")

# 2) 找指向字符串的 qword（TString 对象头 = 数据-0x20；也搜数据地址本身）
targets = {}
for nd, va in str_addr.items():
    targets[va] = nd          # C 数组直接引用数据（luaL_Reg）
    targets[va - 0x20] = nd   # Lua 表 key 引用 TString 对象头
reg_slots = []
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(base + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        for sva, nd in targets.items():
            idx = np.nonzero(arr == sva)[0]
            for k in idx:
                va = base + off + int(k) * 8
                # 若是 TString 头引用：可能是 Lua 表 node 的 key 槽（val 在 key-24，val TValue 24B 前）
                fn = struct.unpack('<Q', data[int(k)*8+8:int(k)*8+16])[0] if int(k)*8+16 <= len(data) else 0
                reg_slots.append((va, nd, fn))
        off += n
print(f"--- reg slots: {len(reg_slots)} ---")
for va, nd, fn in reg_slots[:40]:
    intext = TEXT_LO <= fn <= TEXT_HI
    print(f"  slot@{hex(va)} for {nd[:-1].decode()!r} fn={hex(fn) if fn else 0} rva={hex(fn-BASE) if intext else '-'} in_text={intext}")
json.dump([(hex(va), nd.decode(), hex(fn) if fn else None) for va, nd, fn in reg_slots],
          open(r"D:\tdsh\wow\tools\aura_reg_slots.json", "w"), indent=1)
print("saved aura_reg_slots.json")
