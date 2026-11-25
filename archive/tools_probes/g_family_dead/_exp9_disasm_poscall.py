# -*- coding: utf-8 -*-
# _exp9_disasm_poscall.py — luaD_poscall (0x42c2de0) 反汇编，定位崩溃点 +0xDE 读的输入
import ctypes, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 25064
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
ok = psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
err = k32.GetLastError()
print(f'EnumProcessModulesEx ok={ok} need={need.value} err={err}')
if not ok or not mods[0]:
    # 兜底：用 GetModuleHandleEx? 直接扫 PEB 太重——用 EnumProcesses 定位 + CreateToolhelp32Snapshot
    import ctypes.wintypes as wt
    TH32CS_SNAPMODULE = 0x8
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, PID)
    assert snap != -1, 'snapshot fail'
    class ME(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('th32ModuleID', wt.DWORD), ('th32ProcessID', wt.DWORD),
                    ('GlblcntUsage', wt.DWORD), ('ProccntUsage', wt.DWORD), ('modBaseAddr', ctypes.c_void_p),
                    ('modBaseSize', wt.DWORD), ('hModule', ctypes.c_void_p), ('szModule', ctypes.c_char * 256),
                    ('szExePath', ctypes.c_char * 260)]
    me = ME(); me.dwSize = ctypes.sizeof(ME)
    assert k32.Module32FirstW(snap, ctypes.byref(me)), 'Module32First fail'
    BASE = me.modBaseAddr
    print(f'[toolhelp] BASE={BASE:#x} {me.szModule}')
else:
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    BASE = mi.lpBaseOfDll
    print(f'BASE={BASE:#x}')
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
CRASH = 0x42C2EBE
va = BASE + 0x42c2de0
code = rd(va, 0x200)
print(f'===== luaD_poscall @ rva 0x42c2de0 =====')
for ins in md.disasm(code, va):
    extra = ''
    if '[rip' in ins.op_str:
        tgt = ins.address + ins.size + ins.disp
        extra = f'  ; ->rva {tgt-BASE:#x}'
    mark = '  ★★★CRASH' if ins.address - BASE == CRASH else ''
    print(f'{ins.address - BASE:#x}  {ins.mnemonic:8s} {ins.op_str}{extra}{mark}')
    if ins.mnemonic == 'ret':
        break
