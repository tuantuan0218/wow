# -*- coding: utf-8 -*-
# 登录盲驱：Enter/Esc 键驱登录直到进世界（L 可寻址 + gt 有 CastSpellByID + 非白屏）
# 用法: python _drive_login.py <pid> [最大秒数=480]
import sys, time, os, ctypes, ctypes.wintypes as wt, struct

PID = int(sys.argv[1])
MAXS = int(sys.argv[2]) if len(sys.argv) > 2 else 480
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

u32 = ctypes.WinDLL('user32')
g32 = ctypes.WinDLL('gdi32')

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flash_tap.py')
src = open(TOOL, encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx', '__file__': TOOL}
exec(head, ns)

def get_hwnd():
    hwnds = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == PID and u32.IsWindowVisible(h):
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            hwnds.append((h, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumWindows(cb, 0)
    return max(hwnds, key=lambda x: x[1] * x[2])[0] if hwnds else None

def key(vk):
    sc = u32.MapVirtualKeyW(vk, 0)
    u32.keybd_event(vk, sc, 0, 0)
    time.sleep(0.03)
    u32.keybd_event(vk, sc, 2, 0)
    time.sleep(0.03)

def white_ratio():
    hwnd = get_hwnd()
    if not hwnd:
        return 1.0
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, hh = r.right - r.left, r.bottom - r.top
    if w <= 0 or hh <= 0:
        return 1.0
    hdc = u32.GetWindowDC(hwnd); mem = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, hh); g32.SelectObject(mem, bmp)
    g32.BitBlt(mem, 0, 0, w, hh, hdc, 0, 0, 0x00CC0020)
    class BMIH(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                    ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                    ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG),
                    ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
    bmi = BMIH(ctypes.sizeof(BMIH), w, -hh, 1, 24, 0, 0, 0, 0, 0, 0)
    row = ((w * 3 + 3) // 4) * 4
    buf = ctypes.create_string_buffer(row * hh)
    g32.GetDIBits(mem, bmp, 0, hh, buf, ctypes.byref(bmi), 0)
    data = buf.raw
    white = 0; total = 0
    for y in range(0, hh, 8):
        for x in range(0, w, 8):
            o = y * row + x * 3
            total += 1
            if data[o] > 0xE0 and data[o + 1] > 0xE0 and data[o + 2] > 0xE0:
                white += 1
    return white / max(total, 1)

def in_world():
    L2 = ns['find_L']()
    if not L2:
        return False
    ns['L'] = L2
    try:
        cast = ns['walk_gt_all'](b'CastSpellByID')
        return len(cast) > 0
    except Exception:
        return False

t0 = time.time()
rnd = 0
while time.time() - t0 < MAXS:
    rnd += 1
    hwnd = get_hwnd()
    if not hwnd:
        print(f'[t={time.time()-t0:.0f}s] 无窗口（进程死了？）')
        sys.exit(2)
    alive = ns['process_alive']()
    if not alive[0]:
        print(f'[t={time.time()-t0:.0f}s] 进程终止 退出码={alive[1]:#x}')
        sys.exit(2)
    if in_world():
        wr = white_ratio()
        if wr < 0.5:
            print(f'[OK] 进世界 L={ns["L"]:#x} t={time.time()-t0:.0f}s white={wr:.2f}')
            sys.exit(0)
    # 盲驱：Enter 推进登录流（密码已存 → 服务器选 → 角色选）
    u32.SetForegroundWindow(hwnd)
    key(0x0D)
    if rnd % 6 == 0:
        key(0x1B)  # 偶尔 Esc 脱困
    print(f'[t={time.time()-t0:.0f}s] Enter 驱动中… L={"有" if in_world() else "无"}')
    time.sleep(4)
print('[!!] 超时未进世界（输入僵尸/登录失败——需用户手动登录）')
sys.exit(3)
