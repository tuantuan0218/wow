import ctypes, ctypes.wintypes as wt, os, time, sys

GAME_PID = 29112
GAME_TID = 6860
GAME_HWND = 38211492
DLL = r"D:\tdsh\wow\tools\lua_probe.dll"
MARKER_LEN = len("inject event pid=11512 tid=28880\n") + 8  # old content size (python-side events)

user32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
k32.LoadLibraryW.restype = ctypes.c_void_p
k32.LoadLibraryW.argtypes = [wt.LPCWSTR]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]
class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]

def move_mouse():
    inp = INPUT()
    inp.type = 0  # INPUT_MOUSE
    inp.mi.dwFlags = 0x0001  # MOUSEEVENTF_MOVE
    inp.mi.dx = 3
    inp.mi.dy = 2
    r = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    return r

hmod = k32.LoadLibraryW(DLL)
print(f"LoadLibraryW: {hmod:#x}")
proc = k32.GetProcAddress(ctypes.c_void_p(hmod), b"hookproc")
print(f"hookproc: {proc:#x}")

hook = user32.SetWindowsHookExW(3, ctypes.c_void_p(proc), ctypes.c_void_p(hmod), GAME_TID)
print(f"SetWindowsHookExW: {hook:#x} err={ctypes.get_last_error()}")
if not hook:
    sys.exit(1)

# bring game to foreground? user is playing; just spam real input
hit = False
t0 = time.time()
for i in range(240):  # 60s
    move_mouse()
    if i % 4 == 0:
        user32.PostMessageW(GAME_HWND, 0, 0, 0)
    time.sleep(0.25)
    try:
        sz = os.path.getsize(r"D:\tdsh\wow\tools\inject_ok.txt")
    except OSError:
        sz = 0
    if sz > MARKER_LEN:
        print(f"NEW INJECT EVENT after {time.time()-t0:.1f}s (size {sz})")
        hit = True
        break
    if i % 20 == 19:
        print(f"  waiting... {time.time()-t0:.0f}s (size {sz})")

time.sleep(4)
for fn in ("inject_ok.txt", "channel_ok.txt", "lua_hello.txt", "lua_probe_done.txt"):
    p = rf"D:\tdsh\wow\tools\{fn}"
    if os.path.exists(p):
        print(f"[OK] {fn}:\n  " + open(p, encoding="utf-8", errors="replace").read().strip().replace("\n", "\n  "))
    else:
        print(f"[missing] {fn}")

time.sleep(2)
user32.UnhookWindowsHookEx(hook)
print("unhooked")
