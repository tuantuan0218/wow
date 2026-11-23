# -*- coding: utf-8 -*-
# find_l.py — 在 .data 扫指向合法 lua_State 的指针（找 g_L 全局）
# 判据：tt=8(LUA_TTHREAD)@+0x10, top@+0x28, base@+0x30, g@+0x38, ci@+0x40 结构合法
# 用法：python find_l.py <pid>
import ctypes, struct, sys, json
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def valid(p):
    return 0x10000 < p < 0x800000000000

# .data 节
hdr = rd(BASE, 0x1000)
pe = struct.unpack_from('<I', hdr, 0x3C)[0]
nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
opt = pe + 24
sec_off = opt + struct.unpack_from('<H', hdr, pe + 20)[0]
data_sec = None
for i in range(nsec):
    o = sec_off + i * 40
    name = hdr[o:o + 8].rstrip(b'\0').decode(errors='replace')
    if name == '.data':
        vs, va = struct.unpack_from('<II', hdr, o + 8)
        data_sec = (va, vs)
print(f'.data rva={data_sec[0]:#x} vsize={data_sec[1]:#x}')

CH = 16 * 1024 * 1024
off = 0
lo, size = data_sec
found = []
while off < size:
    n = min(CH, size - off)
    chunk = rd(BASE + lo + off, n)
    if not chunk:
        off += n; continue
    arr = np.frombuffer(chunk[:len(chunk) // 8 * 8], dtype='<u8')
    # 堆指针形态粗筛：0x1xx_xxxxxxxx（当前堆都在 0x1-0x3 开头）
    mask = (arr >> 40) == (arr >> 40)  # trivial true; 下面直接筛
    cand = np.nonzero((arr > 0x10000000000) & (arr < 0x800000000000))[0]
    for i in cand:
        v = int(arr[i])
        tt = rd(v + 0x10, 1)
        if not tt or tt[0] != 8:
            continue
        top, base = q(v + 0x28), q(v + 0x30)
        g, ci = q(v + 0x38), q(v + 0x40)
        if not (valid(top) and valid(base) and valid(g) and valid(ci)):
            continue
        if not (base <= top and top - base < 0x400000):
            continue
        # ci->func 检查（verify_L 同款）
        func = q(ci + 8)
        if not valid(func):
            continue
        ttv = q(func + 8)
        if (ttv & 0xFF) != 6:
            continue
        rva = lo + off + int(i) * 8
        print(f'[L?] .data+{rva:#x} = {v:#x} top={top:#x} base={base:#x} g={g:#x} ci={ci:#x}')
        found.append({'data_rva': hex(rva), 'L': hex(v), 'top': hex(top), 'base': hex(base),
                      'g': hex(g), 'ci': hex(ci)})
    off += n
print(f'共 {len(found)} 个候选')
json.dump(found, open(r'D:\tdsh\wow\tools\find_l.json', 'w'), indent=1)
