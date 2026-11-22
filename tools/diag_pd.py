import ctypes, ctypes.wintypes as wt, struct, subprocess
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)
psapi = ctypes.WinDLL("psapi")
psapi.EnumProcessModulesEx.restype = wt.BOOL
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleFileNameExW.restype = wt.DWORD
psapi.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]
needed = wt.DWORD(0)
psapi.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), 0x03)
cnt = needed.value // ctypes.sizeof(ctypes.c_void_p)
arr = (ctypes.c_void_p * max(cnt, 1))()
psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), 0x03)
nb = ctypes.create_unicode_buffer(512)
BASE = None
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512)
    if nb.value.lower().endswith("wow.exe"):
        BASE = arr[i]
        break
print(f"pid={pid} BASE={BASE:#x}")
def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]
# .pdata candidates: scan RVA space for RUNTIME_FUNCTION {beg,end,unwind} triplets pointing at code
# .pdata in WoW is at 0x8520000 per old sessions, but this PE may differ. Find it via PE headers:
pe = rd(BASE, 0x400)
e_lfanew = struct.unpack_from("<I", pe, 0x3C)[0]
nt = rd(BASE + e_lfanew, 0x400)
opt_off = e_lfanew + 0x18
magic = struct.unpack_from("<H", nt, opt_off)[0]
print(f"PE magic: {magic:#x}")
# DataDirectory at opt_off + 0x70 (x64)
dd_off = opt_off + 0x70
for idx in range(16):
    rva, size = struct.unpack_from("<II", nt, dd_off + idx * 8)
    if size:
        print(f"  DD[{idx}]: rva {rva:#x} size {size:#x}")
