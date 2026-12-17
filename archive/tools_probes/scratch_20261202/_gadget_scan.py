# -*- coding: utf-8 -*-
# _gadget_scan.py — 在映像 .text 扫 call-reg;ret 跳板 gadget
# 用法: python _gadget_scan.py <pid>
# 输出: flash_tap 可用的「映像内返回地址」调用跳板（绕调用者校验陷阱的候选）
import ctypes, ctypes.wintypes as wt, struct, sys, json, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h, 'OpenProcess fail'

class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
SIZE = mi.SizeOfImage
print(f'BASE={BASE:#x} SizeOfImage={SIZE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

# 只扫 .text：从 pdata_funcs.json 取函数边界范围（含 0x1a8a289 陷阱区/调度器区）
funcs = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pdata_funcs.json')))
lo = min(f[0] for f in funcs)
hi = max(f[1] for f in funcs)
print(f'.text 扫描范围 rva 0x{lo:x}..0x{hi:x}（{((hi-lo)//1024//1024)}MB）')

# gadget 语义：FF D0 = call rax；C3 = ret（返回地址=映像内 gadget+2，ret 后回到 jmp 发起者）
GADGET = b'\xff\xd0\xc3'
CHUNK = 0x100000
hits = []
va = BASE + lo
end = BASE + hi
while va < end and len(hits) < 40:
    n = min(CHUNK + 2, end - va)
    d = rd(va, n)
    if not d:
        va += CHUNK
        continue
    i = 0
    while True:
        i = d.find(GADGET, i)
        if i < 0 or i >= len(d) - 3:
            break
        hits.append(va + i)
        i += 1
    va += CHUNK
print(f'call rax; ret gadget ×{len(hits)}:')
for v in hits[:20]:
    print(f'  {v:#x} (rva {v - BASE:#x})')
json.dump([hex(v) for v in hits], open('gadgets_callrax_ret.json', 'w'), indent=1)
