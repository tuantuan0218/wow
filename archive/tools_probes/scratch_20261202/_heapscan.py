# -*- coding: utf-8 -*-
# _heapscan.py — 决定性探针：全堆 ASCII 扫 Lua 字符串驻留（TString data 区）
#
# 为什么比表走查硬：Lua 字符串字面量一律驻留为 TString（data 就在堆上）。
#   · "PBRBuild"  → PBRotate.lua:1568 载入即无条件写，扫到=本 boot 跑过该文件
#   · "PbTap5v4"  → FlashTapDriver.lua 的 SENT 字面量，扫到=哨兵驱动跑过
#   · "PBRNextSpellID" → 决策源变量名（PBRotate 写它才会驻留）
# 三个都扫不到 = 插件在本 boot 未加载（代码侧无解，必须重启/等 /reload）。
import sys, os, ctypes, ctypes.wintypes as wt
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
PATTERNS = {
    'PBRBuild': b'PBRBuild',
    'PBRNextSpellID': b'PBRNextSpellID',
    'PBRotate': b'PBRotate',
    'PbTap5v4': b'PbTap5v4',
    'FlashTapDriverDB': b'FlashTapDriverDB',
    'PBRDotSecs': b'PBRDotSecs',
}

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                               ctypes.c_size_t]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('PartitionId', wt.WORD),
                ('__pad', wt.WORD),
                ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD),
                ('Protect', wt.DWORD), ('Type', wt.DWORD)]


CHUNK = 1 << 20
MEM_COMMIT, PAGE_GUARD, PAGE_NOACCESS = 0x1000, 0x100, 0x01
MAX_ADDR = 0x7FFFFFFFFFFF
hits = {k: [] for k in PATTERNS}
addr = 0
scanned = 0
regions = 0
while addr < MAX_ADDR:
    mbi = MBI()
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        addr += 0x1000
        continue
    base = mbi.BaseAddress or 0
    size = mbi.RegionSize or 0
    if size == 0:
        addr += 0x1000
        continue
    if (mbi.State == MEM_COMMIT and not (mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS))
            and not (mbi.Type == 0x20000 and size > (1 << 30))):   # 跳过超大 private 保留
        regions += 1
        off = 0
        buf = ctypes.create_string_buffer(CHUNK)
        got = ctypes.c_size_t(0)
        while off < size:
            n = min(CHUNK, size - off)
            if k32.ReadProcessMemory(h, ctypes.c_void_p(base + off), buf, n,
                                     ctypes.byref(got)) and got.value:
                data = buf.raw[:got.value]
                scanned += len(data)
                for k, pat in PATTERNS.items():
                    if len(hits[k]) >= 8:
                        continue
                    i = data.find(pat)
                    while i >= 0 and len(hits[k]) < 8:
                        hits[k].append((base + off + i, data[max(0, i - 12):i + 40]))
                        i = data.find(pat, i + 1)
            off += n
    addr = base + size

print(f'扫描 {scanned / 1048576:.0f} MB / {regions} 区')
for k, v in hits.items():
    print(f'\n{k}: {len(v)} 处')
    for va, ctx in v[:4]:
        s = ctx.decode('latin-1').replace('\x00', '.')
        print(f'  @{va:#x}  …{s}…')
