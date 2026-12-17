import ctypes, ctypes.wintypes as wt, time
u32 = ctypes.WinDLL('user32')
hwnd = 0x207da
u32.SetForegroundWindow(hwnd)
time.sleep(0.6)
r = wt.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
# 左侧 logo 下方区域
u32.SetCursorPos(r.left + 260, r.top + 700)
time.sleep(0.3)
for _ in range(20):
    u32.mouse_event(0x0800, 0, 0, -120, None)
    time.sleep(0.08)
time.sleep(0.5)
# 再试 End 键
u32.SetCursorPos(r.left + 260, r.top + 400)
time.sleep(0.2)
u32.keybd_event(0x23, 0, 0, 0); time.sleep(0.05); u32.keybd_event(0x23, 0, 2, 0)
time.sleep(1.0)
print('done')
