# -*- coding: utf-8 -*-
# M5-B2 三腿连环验证（带会话态联锁）
# Active: 只跑抓帧 A/B + PBPOS（零焦点）；Disconnected: 全三腿（含 W 注入）
import ctypes, ctypes.wintypes as wt, subprocess, sys, time, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = 32344
WOW_HWND = 94244026

# 0) 会话态联锁
q = subprocess.run(['quser'], capture_output=True).stdout.decode('gbk', errors='replace')
admin_state = 'Unknown'
for ln in q.splitlines():
    if ln.lower().startswith('>administrator') or ' administrator ' in ln.lower():
        parts = ln.split()
        # username sessionname id state...
        admin_state = parts[3] if parts[1].startswith('rdp') or parts[1] == 'console' else parts[2]
        for t in parts:
            if t in ('Active', 'Disc', 'Disconnected'):
                admin_state = t
print("SESSION_STATE:", admin_state)
dual_session = ('wowbot' in q and 'Active' in q)
print('DUAL_SESSION:', dual_session)
inject = admin_state in ('Disc', 'Disconnected') or dual_session
print("INJECT_LEG:", "ON" if inject else "SKIPPED (user present)")

u32 = ctypes.WinDLL('user32')

def printwindow_mean(hwnd):
    r = wt.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        return None
    hdc = u32.GetWindowDC(hwnd)
    mem = g32 = None
    g32 = ctypes.WinDLL('gdi32')
    mem = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, h)
    g32.SelectObject(mem, bmp)
    ok = u32.PrintWindow(hwnd, mem, 2)  # PW_RENDERFULLCONTENT
    class BMIH(ctypes.Structure):
        _fields_ = [('biSize', ctypes.c_uint), ('biWidth', ctypes.c_long), ('biHeight', ctypes.c_long),
                    ('biPlanes', ctypes.c_ushort), ('biBitCount', ctypes.c_ushort), ('biCompression', ctypes.c_uint),
                    ('biSizeImage', ctypes.c_uint), ('biXPelsPerMeter', ctypes.c_long), ('biYPelsPerMeter', ctypes.c_long),
                    ('biClrUsed', ctypes.c_uint), ('biClrImportant', ctypes.c_uint)]
    bmi = BMIH(ctypes.sizeof(BMIH), w, -h, 1, 24, 0, 0, 0, 0, 0, 0)
    row = ((w * 3 + 3) // 4) * 4
    buf = ctypes.create_string_buffer(row * h)
    g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    data = buf.raw
    tot = n = 0
    for y in range(0, h, 16):
        for x in range(0, w, 16):
            o = y * row + x * 3
            tot += (data[o] + data[o+1] + data[o+2]) // 3
            n += 1
    g32.DeleteDC(mem)
    g32.DeleteObject(bmp)
    u32.ReleaseDC(hwnd, hdc)
    return tot / max(n, 1)

def key(vk, up=False):
    u32.keybd_event(vk, 0, 2 if up else 0, None)

def read_pbpos():
    r = subprocess.run([r'I:\Python314\python.exe', r'D:\tdsh\wow\tools\pbread.py', str(PID), 'PBPOS'],
                       capture_output=True)
    out = r.stdout.decode('utf-8', errors='replace')
    for ln in out.splitlines():
        if 'PBPOS' in ln and '=' in ln:
            return ln.split('=')[-1].strip().strip("'")
    return None

if u32.IsIconic(ctypes.c_void_p(WOW_HWND)):
    if inject:
        u32.ShowWindow(ctypes.c_void_p(WOW_HWND), 4)  # SW_SHOWNOACTIVATE: 断连侧还原不抢焦点
        time.sleep(1.0)
        print('RESTORED_MINIMIZED (noactivate)')
    else:
        print('WOW_MINIMIZED: Active态不还原(不扰民), 抓帧可能黑')
# 自愈：PBPOS 不可读（掉登录屏）→ 自动 _drive_login 驱回再读
pos_pre = read_pbpos()
if pos_pre is None:
    print("PBPOS unreadable -> auto _drive_login...")
    subprocess.run([r'I:\Python314\python.exe', r'D:\tdsh\wow\tools\_drive_login.py',
                    str(PID), '180'], capture_output=True)
    pos_pre = read_pbpos()
    print("after heal: pos=%s" % pos_pre)
a_mean = printwindow_mean(WOW_HWND)
pos_a = read_pbpos()
print("LEG1 captureA mean=%.1f posA=%s" % (a_mean if a_mean else -1, pos_a))

if inject:
    key(0x53)  # S down (背向=离开墙, 免疫顶墙)
    time.sleep(1.5)
    key(0x53, up=True)
    time.sleep(2)
    print("LEG2 W injected (1.5s)")

b_mean = printwindow_mean(WOW_HWND)
pos_b = read_pbpos()
print("LEG3 captureB mean=%.1f posB=%s" % (b_mean if b_mean else -1, pos_b))

moved = pos_a != pos_b and pos_a is not None
verdict = []
if a_mean and a_mean > 10 and b_mean and b_mean > 10:
    verdict.append("CAPTURE_OK")
else:
    verdict.append("CAPTURE_BLACK")
if inject:
    verdict.append("INJECT_" + ("OK" if moved else "NO_MOVE(顶墙?)"))
else:
    verdict.append("INJECT_SKIPPED_USER_PRESENT")
print("VERDICT:", " | ".join(verdict))




