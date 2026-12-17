import ctypes, sys
from ctypes import wintypes as wt

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
PROCESS_READ = 0x0410  # QUERY_INFORMATION | VM_READ
RPM = k32.ReadProcessMemory
RPM.argtypes = [wt.HANDLE, wt.LPCVOID, wt.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
RPM.restype = wt.BOOL
OP = k32.OpenProcess
OP.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
OP.restype = wt.HANDLE

pid = 15752
BASE = 0x7ff7bff20000

h = OP(PROCESS_READ, False, pid)
if not h:
    print('OpenProcess failed', ctypes.get_last_error()); sys.exit(1)

def rd(addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if not RPM(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return None
    return buf.raw[:got.value]

# verify base via PE header: 'MZ' at base, e_lfanew -> PE signature
mz = rd(BASE, 2)
pe = rd(BASE, 0x400)
ok = mz == b'MZ'
if ok:
    e_lfanew = int.from_bytes(pe[0x3c:0x40], 'little')
    sig = rd(BASE + e_lfanew, 4)
    print('MZ@BASE ok, e_lfanew=0x%x, PE sig=%s' % (e_lfanew, sig))
else:
    print('BASE check FAILED, mz=', mz)

# enumerate modules to find actual Wow base
psapi = ctypes.WinDLL('psapi')
hmods = (wt.HMODULE * 1024)()
cb = wt.DWORD()
LIST = psapi.EnumProcessModulesEx
LIST.argtypes = [wt.HANDLE, ctypes.POINTER(wt.HMODULE), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
LIST(h, hmods, ctypes.sizeof(hmods), ctypes.byref(cb), 3)
cnt = cb.value // ctypes.sizeof(wt.HMODULE)
buf = ctypes.create_unicode_buffer(512)
for i in range(cnt):
    psapi.GetModuleFileNameExW(h, hmods[i], buf, 512)
    name = buf.value
    if name.lower().endswith(('wow.exe', 'wow-64.exe', 'wowclassic.exe', 'wow.exe\\')):
        print('MODULE:', name, 'base=0x%x' % (ctypes.cast(hmods[i], ctypes.c_void_p).value or 0))
# fallback: GetModuleInformation for base of index0
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', wt.DWORD), ('EntryPoint', ctypes.c_void_p)]
mi = MI()
psapi.GetModuleInformation(h, hmods[0], ctypes.byref(mi), ctypes.sizeof(mi))
print('Module0 base=0x%x size=0x%x' % (mi.lpBaseOfDll or 0, mi.SizeOfImage))
