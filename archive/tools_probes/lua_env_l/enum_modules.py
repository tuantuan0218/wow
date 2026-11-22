import ctypes, ctypes.wintypes as wt, sys

psapi = ctypes.WinDLL("psapi")
k32 = ctypes.WinDLL("kernel32")

k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
psapi.EnumProcessModulesEx.restype = wt.BOOL
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleFileNameExW.restype = wt.DWORD
psapi.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]
psapi.GetModuleInformation.restype = wt.BOOL
class LPMI(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wt.DWORD), ("EntryPoint", ctypes.c_void_p)]
psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(LPMI), wt.DWORD]

pid = int(sys.argv[1])
h = k32.OpenProcess(0x0410, False, pid)  # QUERY_INFORMATION | VM_READ
if not h:
    print("open failed", ctypes.get_last_error()); sys.exit(1)
needed = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), 0x03)
cnt = needed.value // ctypes.sizeof(ctypes.c_void_p)
arr = (ctypes.c_void_p * max(cnt, 1))()
psapi.EnumProcessModulesEx(h, arr, needed.value, ctypes.byref(needed), 0x03)
nb = ctypes.create_unicode_buffer(1024)
print(f"modules: {needed.value // ctypes.sizeof(ctypes.c_void_p)}")
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 1024)
    mi = LPMI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(arr[i]), ctypes.byref(mi), ctypes.sizeof(mi))
    print(f"  base={mi.lpBaseOfDll:#x} size={mi.SizeOfImage:#x} {nb.value}")
