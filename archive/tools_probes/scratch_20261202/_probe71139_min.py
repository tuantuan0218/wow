# -*- coding: utf-8 -*-
# 新 build 71139 最小存活验证：活体 RPM 读老 rva 处，看是合理指令/明文还是失败
import ctypes, ctypes.wintypes as wt, struct, sys

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 21600
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 1024)(); need = ctypes.wintypes.DWORD(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MODULEINFO()
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(MODULEINFO))
BASE = mi.lpBaseOfDll
print(f'BASE = {BASE:#x}  SizeOfImage = {mi.SizeOfImage:#x}')

def rpm(addr, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(addr), buf, n, ctypes.byref(got))
    return ok, buf.raw[:got.value]

# 1) Usage 串（.rdata 磁盘明文，跨 build 若 rva 未变应能读出）
ok, data = rpm(BASE + 0x57ce778, 48)
print(f'[rdata 0x57ce778] ok={ok}  {data[:48]!r}')

# 2) 老 tap 靶 .text rva：strfind 0x4428b10 / RunScript 0x13a74f0 / CastSpellByID 0x2cb7bf0 / 校验器 0x4402f0
for name, rva, old in [
    ('strfind_C    ', 0x4428b10, '入口 48 89 5c 24 / 混淆模式'),
    ('RunScript_C  ', 0x13a74f0, 'prologue 3 call luaL 辅助'),
    ('CastSpellByID', 0x2cb7bf0, '含 lea 引用 Usage 串'),
    ('校验器        ', 0x4402f0, 'mov eax,[rip]; sub rdx,rcx; cmp; jbe'),
]:
    ok, data = rpm(BASE + rva, 32)
    if not ok:
        print(f'[.text {name} {rva:#x}] 读取失败 ok={ok} err={ctypes.GetLastError()}')
    else:
        print(f'[.text {name} {rva:#x}] {data[:32].hex(" ")}')

# 3) 对照：磁盘新 Wow.exe 同 rva 读（加密则说明仍走 libxell 按需解密）
try:
    with open(r'D:\World of Warcraft\_forever_\Wow.exe', 'rb') as f:
        raw = f.read()
    import struct as st
    e_lfanew = st.unpack_from('<I', raw, 0x3C)[0]
    nsec = st.unpack_from('<H', raw, e_lfanew + 6)[0]
    optsz = st.unpack_from('<H', raw, e_lfanew + 20)[0]
    sec0 = e_lfanew + 24 + optsz
    def rva2off(rva):
        for i in range(nsec):
            s = sec0 + 40 * i
            name = raw[s:s+8].rstrip(b'\0')
            vsz, va, rsz, ro = st.unpack_from('<IIII', raw, s + 8)
            if va <= rva < va + max(vsz, rsz):
                return name.decode(), ro + (rva - va)
        return None, None
    for name, rva in [('strfind', 0x4428b10), ('Usage串', 0x57ce778)]:
        sec, off = rva2off(rva)
        if off is not None:
            print(f'[磁盘 {name} {rva:#x} 节={sec}] {raw[off:off+32].hex(" ")}')
except Exception as e:
    print('磁盘对照失败:', e)
