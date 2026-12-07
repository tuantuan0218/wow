# -*- coding: utf-8 -*-
# relaunch_game.py - dismiss fatal dialogs, launch Wow.exe, auto-dismiss the
# Intel 13/14th gen warning dialog until the game window (big) appears.
import ctypes, ctypes.wintypes as wt, subprocess, time, sys

user32 = ctypes.WinDLL('user32')
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

def enum_windows(pid=None):
    out = []
    def cb(h, lp):
        if pid is not None:
            p = wt.DWORD(0)
            user32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value != pid:
                return True
        if user32.IsWindowVisible(h):
            ln = user32.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(h, buf, ln + 1)
            rc = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(rc))
            out.append((h, buf.value, rc.right - rc.left, rc.bottom - rc.top))
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return out

def click_button(dlg, label):
    found = []
    def cb(h, lp):
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, cls, 64)
        if cls.value == 'Button':
            ln = user32.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(h, buf, ln + 1)
            if buf.value == label:
                found.append(h)
        return True
    user32.EnumChildWindows(dlg, WNDENUMPROC(cb), 0)
    if found:
        user32.SendMessageW(found[0], 0x00F5, 0, 0)
        return True
    return False

# 1) dismiss leftover fatal dialogs
for h, t, w, hh in enum_windows():
    if 'Fatal Error' in t:
        if click_button(h, 'Exit'):
            print('[+] dismissed fatal dialog', h, flush=True)
        time.sleep(1)

# 2) kill leftover Wow processes
subprocess.run(['powershell', '-NoProfile', '-Command',
                "Get-Process Wow -ErrorAction SilentlyContinue | Stop-Process -Force"],
               capture_output=True)
time.sleep(2)

# 4) 反和谐内存补丁环（新增，替代 Config.wtf 死路——国服客户端启动时强设 overrideArchive=1
#    并在 1-2µs 内读走，必须内存盲写；偏移已活体验证）
subprocess.Popen(['powershell', '-NoProfile', '-Command',
    "Start-Process -FilePath 'I:\\Python314\\python.exe' -ArgumentList '-X','utf8','-u','D:\\tdsh\\wow\\tools\\uncensor_watch.py' -WorkingDirectory 'D:\\tdsh\\wow\\tools' -WindowStyle Hidden"])  # ★2026-12-08 不弹终端

# 5) launch
subprocess.Popen(['powershell', '-NoProfile', '-Command',
    "Start-Process -FilePath 'D:\\World of Warcraft\\_forever_\\Wow.exe' -ArgumentList '-launcherlogin','-uid','wowf' -WorkingDirectory 'D:\\World of Warcraft\\_forever_'"])
print('[+] launched', flush=True)

# 4) auto-dismiss Intel dialog until a big game window appears (or 6 min)
t0 = time.time()
pid_seen = None
while time.time() - t0 < 360:
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True).stdout
    import json as _json
    if out.strip():
        procs = _json.loads(out)
        if isinstance(procs, dict):
            procs = [procs]
        for p in procs:
            pid_seen = p['Id']
            if p['WorkingSet64'] > 2_500_000_000:
                print('[+] game loaded pid=%d' % pid_seen, flush=True)
                subprocess.run(['powershell', '-NoProfile', '-Command',
                    f"(Get-Process -Id {pid_seen}).PriorityClass='High'"], capture_output=True)
                print('[+] priority High set', flush=True)
                sys.exit(0)
    # dismiss dialogs of any Wow pid
    if pid_seen:
        for h, t, w, hh in enum_windows(pid_seen):
            if w < 500 and hh < 500:
                if click_button(h, '确定'):
                    print('[+] dismissed Intel dialog', h, flush=True)
    time.sleep(3)
print('[!] timeout waiting for game load', flush=True)
sys.exit(1)
