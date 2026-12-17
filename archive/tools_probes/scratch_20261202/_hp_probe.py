# -*- coding: utf-8 -*-
# _hp_probe.py - 玩家血量（UNIT_FIELD_HEALTH）差分扫描探针 —— 死亡门禁前置考古
# 用法（需用户在线配合）：
#   python _hp_probe.py regions          # 冒烟：开句柄+走区域（零副作用）
#   python _hp_probe.py snap <当前血量>   # 全堆扫记录候选地址（tools/_hp_cands.json）
#   python _hp_probe.py filter <新血量>   # 用户掉血/受治疗后重扫，收敛候选
#   python _hp_probe.py watch [秒=60]     # 收敛后持续读数 + 打印相邻 ±4 dword（POWER1=法力在旁）
# 判据：UnitFields 是 u32 数组，HEALTH=OBJECT_END+0x12（.tmp_v3_cm_uf.h:99），
#       描述符基址 + (6+0x12)*4 = +0x72。71139 铁律：只借布局，地址动态锚定。
import ctypes, ctypes.wintypes as wt, struct, sys, json, os, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CANDS = os.path.join(HERE, '_hp_cands.json')

def find_wow_pid():
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k = ctypes.WinDLL('kernel32')
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k.CloseHandle(snap); return pe.th32ProcessID
        ok = k.Process32Next(snap, ctypes.byref(pe))
    k.CloseHandle(snap); return 0

PID = find_wow_pid()
assert PID, 'Wow.exe 不在跑'
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess 失败'
psapi = ctypes.WinDLL('psapi')

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f'pid={PID} BASE={BASE:#x}（动态锚定，不写死）')

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def regions_all():
    rs = []; addr = 0; mbi = MBI()
    while addr < 0x7FFFFFEFFFF:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            rs.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return rs

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b''
    return buf.raw[:got.value]

def scan_value(val):
    """全堆扫 u32 == val 的地址（只扫可读提交区，4 对齐）"""
    hits = []
    for base, size in regions_all():
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = (len(data) // 4) * 4
            arr = np.frombuffer(data[:cnt], dtype='<u4')
            for i in np.nonzero(arr == val)[0]:
                hits.append(base + off + int(i) * 4)
            if len(hits) > 200000:
                print('候选超 20 万，截断（换个更独特的值）'); return hits
            off += n
    return hits

def read_ctx(va):
    """读地址处 ±4 dword（法力 POWER1=HEALTH+1）"""
    d = rd(va - 16, 36)
    if len(d) < 36: return None
    vals = struct.unpack('<9I', d)
    return vals   # [i-4..i+4]，中心=HEALTH

cmd = sys.argv[1] if len(sys.argv) > 1 else 'regions'
if cmd == 'regions':
    rs = regions_all()
    print(f'regions: {len(rs)}, {sum(s for _, s in rs)/2**20:.0f} MB —— 句柄/走区域 OK')
elif cmd == 'snap':
    val = int(sys.argv[2])
    t0 = time.time()
    hits = scan_value(val)
    print(f'扫描 {time.time()-t0:.0f}s，值 {val} 命中 {len(hits)} 处')
    json.dump(hits, open(CANDS, 'w'))
    print(f'候选已存 {CANDS}（{len(hits)} 个）——现在去游戏里让血量变化（受击/治疗/吃食物），再跑 filter')
elif cmd == 'filter':
    val = int(sys.argv[2])
    cands = json.load(open(CANDS))
    still = []
    for va in cands:
        d = rd(va, 4)
        if len(d) == 4 and struct.unpack('<I', d)[0] == val:
            still.append(va)
    print(f'{len(cands)} → {len(still)}')
    json.dump(still, open(CANDS, 'w'))
    if len(still) <= 4:
        for va in still:
            ctx = read_ctx(va)
            print(f'  @{va:#x} ctx(dword-4..+4)={ctx}')
            hp_off = 0x72   # 描述符内偏移（若 va-0x72 处像对象描述符起点，则坐实）
        print('候选收敛——下一步：watch 模式挂机验证，再倒推描述符基址（va-0x72）')
elif cmd == 'watch':
    secs = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    cands = json.load(open(CANDS))
    t0 = time.time()
    while time.time() - t0 < secs:
        row = []
        for va in cands:
            d = rd(va, 4)
            row.append(struct.unpack('<I', d)[0] if len(d) == 4 else -1)
        print(time.strftime('%H:%M:%S'), row, flush=True)
        time.sleep(1)
else:
    print(__doc__)
