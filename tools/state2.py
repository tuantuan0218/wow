import ctypes, ctypes.wintypes as wt, struct, subprocess
k32 = ctypes.WinDLL("kernel32")
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
print(f"latest game pid: {pid}")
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
wow_base = None
probes = []
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512)
    nbl = nb.value.lower()
    if nbl.endswith("wow.exe"):
        wow_base = arr[i]
    if "lua_probe" in nbl:
        probes.append((nb.value.split("\\")[-1], arr[i]))
print(f"Wow base: {wow_base:#x}")
print(f"probes: {[(p, hex(b)) for p, b in probes]}")

# if probe7 present, read its shm; else report injection needed
if any("probe7" in p for p, b in probes):
    k32.OpenFileMappingA.restype = ctypes.c_void_p
    k32.OpenFileMappingA.argtypes = [wt.DWORD, wt.BOOL, ctypes.c_char_p]
    k32.MapViewOfFile.restype = ctypes.c_void_p
    k32.MapViewOfFile.argtypes = [ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
    mf = k32.OpenFileMappingA(0x000F001F, False, b"Global\x5cPBProbe6Shm")
    print(f"probe7 shm: {mf if mf is None else hex(mf)}")
    if mf:
        view = k32.MapViewOfFile(mf, 0x000F001F, 0, 0, 0x2000)
        raw = ctypes.string_at(view, 0x2000)
        hb = struct.unpack_from("<I", raw, 8)[0]
        nboot = struct.unpack_from("<Q", raw, 0x940)[0]
        print(f"heartbeat={hb} bootL={nboot}")
        for i in range(min(nboot, 16)):
            L = struct.unpack_from("<Q", raw, 0x840 + i*16)[0]
            G = struct.unpack_from("<Q", raw, 0x840 + i*16 + 8)[0]
            print(f"  L={L:#x} G={G:#x}")
elif any("probe5" in p for p, b in probes):
    print("probe5 present (older, no cmd channel)")
else:
    print("NO PROBE - injection needed")
