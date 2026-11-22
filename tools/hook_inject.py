import ctypes, ctypes.wintypes as wt, os, time, sys

GAME_PID = 29112
GAME_TID = 6860
GAME_HWND = 38211492
DLL = r"D:\tdsh\wow\tools\lua_probe.dll"

user32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
k32.LoadLibraryW.restype = ctypes.c_void_p
k32.LoadLibraryW.argtypes = [wt.LPCWSTR]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

hmod = k32.LoadLibraryW(DLL)
print(f"LoadLibraryW: {hmod:#x}")
if not hmod:
    sys.exit(1)

proc = k32.GetProcAddress(ctypes.c_void_p(hmod), b"hookproc")
print(f"GetProcAddress(hookproc): {proc:#x} (dll offset {proc - hmod:#x})")
if not proc:
    sys.exit(1)

hook = user32.SetWindowsHookExW(3, ctypes.c_void_p(proc), ctypes.c_void_p(hmod), GAME_TID)
err = ctypes.get_last_error()
print(f"SetWindowsHookExW: {hook:#x} err={err}")
if not hook:
    sys.exit(1)

for i in range(40):
    user32.PostThreadMessageW(GAME_TID, 0x0000, 0, 0)  # WM_NULL to thread
    user32.PostMessageW(GAME_HWND, 0x0000, 0, 0)
    time.sleep(0.25)
    if os.path.getsize(r"D:\tdsh\wow\tools\inject_ok.txt") > len("inject event pid=8420 tid=11952\n") + 4:
        print(f"new inject event after {(i+1)*0.25:.2f}s")
        break

time.sleep(3)
for fn in ("inject_ok.txt", "channel_ok.txt", "lua_hello.txt", "lua_probe_done.txt"):
    p = rf"D:\tdsh\wow\tools\{fn}"
    if os.path.exists(p):
        print(f"[OK] {fn}:\n  " + open(p, encoding="utf-8", errors="replace").read().strip().replace("\n", "\n  "))
    else:
        print(f"[missing] {fn}")

time.sleep(2)
user32.UnhookWindowsHookEx(hook)
print("unhooked")
