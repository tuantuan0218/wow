# -*- coding: utf-8 -*-
# validator_recon.py - wait for game load, then:
# 1) disasm the c.f validator at rva 0x440460 (ERROR #134 site)
# 2) enumerate RWX/RX private regions (JIT heap candidates) and their protects
import ctypes, ctypes.wintypes as wt, struct, json, time, subprocess, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

def find_game():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True).stdout
    if not out.strip():
        return None
    procs = json.loads(out)
    if isinstance(procs, dict):
        procs = [procs]
    procs = [p for p in procs if p['WorkingSet64'] > 2_500_000_000]
    return max(procs, key=lambda x: x['WorkingSet64'])['Id'] if procs else None

print('[*] waiting for loaded game (WS>2.5GB)...', flush=True)
pid = None
while not pid:
    pid = find_game()
    time.sleep(5)
h = k32.OpenProcess(0x0410, False, pid)
hmod = wt.HMODULE(); need = wt.DWORD(0)
psapi.EnumProcessModules(ctypes.c_void_p(h), ctypes.byref(hmod), ctypes.sizeof(hmod), ctypes.byref(need))
BASE = hmod.value
print('[+] pid=%d base=%s' % (pid, hex(BASE)), flush=True)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)
print('--- validator @rva 0x440460 ---')
code = rd(BASE + 0x440460, 0x180)
for ins in md.disasm(code, BASE + 0x440460):
    print('0x%08x: %-10s %s' % (ins.address - BASE, ins.mnemonic, ins.op_str))
    if ins.address > BASE + 0x440560:
        break

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
print('--- RX/RWX private regions (JIT candidates) ---')
addr = 0
mbi = MBI()
jit = []
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xFF) in (0x40, 0x20):
        if mbi.RegionSize >= 0x10000:
            jit.append((base, mbi.RegionSize, mbi.Protect))
            print('  base=%s size=0x%x protect=0x%x' % (hex(base), mbi.RegionSize, mbi.Protect))
    addr = base + max(mbi.RegionSize, 0x1000)
json.dump({'pid': pid, 'base': hex(BASE), 'jit': [(hex(b), hex(s), p) for b, s, p in jit]},
          open(r'D:\tdsh\wow\tools\jit_regions.json', 'w'))
print('[+] saved jit_regions.json')
