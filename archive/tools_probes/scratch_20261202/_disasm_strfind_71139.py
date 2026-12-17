import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
import ctypes, ctypes.wintypes as wt

PID = 22496
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)
class MI(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32), ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p*2048)(); need = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

funcs = json.load(open(r'D:\tdsh\wow\tools\pdata_funcs.json'))
md = Cs(CS_ARCH_X86, CS_MODE_64)
rva = 0x42a7d30
code = rd(BASE + rva, 0x40)
print(f'--- strfind@0x42a7d30 活体反汇编（closure c.f 指向这里）---')
for ins in md.disasm(code, rva):
    print(f'{ins.address:#x}: {ins.mnemonic} {ins.op_str}')
    if ins.mnemonic in ('jmp', 'ret'):
        break
