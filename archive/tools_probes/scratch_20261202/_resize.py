import ctypes, ctypes.wintypes as wt, time
u32 = ctypes.WinDLL('user32')
hwnd = 0x207da
u32.ShowWindow(hwnd, 9)  # SW_RESTORE
time.sleep(0.3)
u32.MoveWindow(hwnd, 100, 60, 1500, 950, True)
time.sleep(1.0)
u32.SetForegroundWindow(hwnd)
time.sleep(0.6)
r = wt.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
print(f'rect=({r.left},{r.top})-({r.right},{r.bottom})')
