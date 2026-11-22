# -*- coding: utf-8 -*-
# enum_windows_pid.py [pid] - 枚举指定进程所有顶层窗口（含不可见），找模态对话框
import ctypes, ctypes.wintypes as wt, subprocess, sys

user32 = ctypes.WinDLL('user32')
pid = int(sys.argv[1]) if len(sys.argv) > 1 else int(subprocess.run(
    ['powershell','-NoProfile','-Command',
     '(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id'],
    capture_output=True, text=True).stdout.strip())

WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
rows = []
def cb(h, lp):
    p = wt.DWORD(0)
    user32.GetWindowThreadProcessId(h, ctypes.byref(p))
    if p.value == pid:
        rc = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(rc))
        ln = user32.GetWindowTextLengthW(h)
        buf = ctypes.create_unicode_buffer(ln+1); user32.GetWindowTextW(h, buf, ln+1)
        cls = ctypes.create_unicode_buffer(64); user32.GetClassNameW(h, cls, 64)
        rows.append((h, user32.IsWindowVisible(h), rc.right-rc.left, rc.bottom-rc.top,
                     cls.value, buf.value))
    return True
user32.EnumWindows(WNDENUMPROC(cb), 0)
print(f"pid={pid} windows={len(rows)}")
for h, vis, w, hh, cls, title in rows:
    print(f"  {h:#x} vis={int(vis)} {w}x{hh} cls={cls!r} title={title!r}")
fg = user32.GetForegroundWindow()
fgpid = wt.DWORD(0)
if fg: user32.GetWindowThreadProcessId(fg, ctypes.byref(fgpid))
print(f"foreground={fg:#x} fgpid={fgpid.value}")