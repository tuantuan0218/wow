import ctypes, ctypes.wintypes as wt, time
u32 = ctypes.WinDLL('user32')
hwnd = 0x207da
u32.SetForegroundWindow(hwnd)
time.sleep(0.6)
r = wt.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
x = r.left + 1308
y = r.top + 610
u32.SetCursorPos(x, y)
time.sleep(0.3)
u32.mouse_event(2, 0, 0, 0, None); time.sleep(0.06); u32.mouse_event(4, 0, 0, 0, None)
time.sleep(2.0)
print('clicked 游戏可升级')
