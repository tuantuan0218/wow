import ctypes, ctypes.wintypes as wt, struct, json
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, 6008)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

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
print(f"pid 6008 Wow base: {wow_base:#x}")
print(f"probes: {[(p, hex(b)) for p, b in probes]}")

sigs = json.load(open(r"D:\tdsh\wow\tools\lapi_map.json"))["signatures"]
s = sigs["index2adr"]
if wow_base:
    d = rd(wow_base + 0x40a6b10, 32)
    masked = bytes.fromhex(s["masked_hex"])
    match = all(m == 0 or c == m for m, c in zip(masked, d)) if len(d) == 32 else False
    print(f"index2adr sig match: {match}")
    print(f"  actual: {d.hex() if d else 'READ FAILED'}")
    print(f"  expect: {s['masked_hex']}")
