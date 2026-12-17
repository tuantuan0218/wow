# -*- coding: utf-8 -*-
# 粘贴回环探针：验证本 boot 的剪贴板+Ctrl+V 输入通道是否存活
# （记忆：IME 劫持 VK 打字、DX 滤 unicode，唯有剪贴板+Ctrl+V 可靠）
import sys, time, os, ctypes, ctypes.wintypes as wt, struct

PID = int(sys.argv[1])
PROBE = 'XXProbeYY'
NOREAD = object()
HERE = os.path.dirname(os.path.abspath(__file__))

u32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')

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

def key(vk, up=False):
    sc = u32.MapVirtualKeyW(vk, 0)
    u32.keybd_event(vk, sc, 2 if up else 0, 0)
    time.sleep(0.03)

def combo_ctrl_v():
    key(0x11)          # Ctrl down
    key(0x56)          # V down
    key(0x56, True)    # V up
    key(0x11, True)    # Ctrl up

def set_clipboard(text):
    CF_UNICODETEXT = 13
    k32.GlobalAlloc.restype = ctypes.c_void_p
    k32.GlobalLock.restype = ctypes.c_void_p
    GMEM_MOVEABLE = 0x2
    h = k32.GlobalAlloc(GMEM_MOVEABLE, (len(text) + 1) * 2)
    p = k32.GlobalLock(ctypes.c_void_p(h))
    ctypes.memmove(p, ctypes.create_unicode_buffer(text), (len(text) + 1) * 2)
    k32.GlobalUnlock(ctypes.c_void_p(h))
    if not u32.OpenClipboard(0):
        print('[!!] OpenClipboard fail'); sys.exit(5)
    try:
        u32.EmptyClipboard()
        if not u32.SetClipboardData(CF_UNICODETEXT, ctypes.c_void_p(h)):
            print('[!!] SetClipboardData fail'); sys.exit(5)
    finally:
        u32.CloseClipboard()

# flash_tap 只读能力
TOOL = os.path.join(HERE, 'flash_tap.py')
src = open(TOOL, encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
exec(head, ns)

def gt_read(name):
    L2 = ns['find_L']()
    gt = ns['q'](L2 + 0x90)
    node = ns['q'](gt, 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        b = ns['rd'](nk, 48)
        if len(b) < 48:
            break
        kptr = struct.unpack_from('<Q', b, 24)[0]
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        t = ns['rd'](kptr + 0x10, 1)
        if not t or t[0] not in (4, 20):
            continue
        nm = ns['rd'](kptr + 0x20, 48).split(b'\x00')[0]
        if nm == name.encode():
            return struct.unpack_from('<Q', b, 0)[0], b[8]
    return NOREAD

hwnd = get_hwnd()
if not hwnd:
    print('[!!] 无游戏窗口'); sys.exit(1)
u32.SetForegroundWindow(hwnd)
time.sleep(0.5)

for attempt in range(3):
    set_clipboard('/script ' + PROBE + '=1337')
    time.sleep(0.2)
    key(0x1B)          # Esc 清场
    time.sleep(0.3)
    key(0x0D)          # Enter 开聊天
    time.sleep(0.5)
    combo_ctrl_v()     # 粘贴
    time.sleep(0.5)
    key(0x0D)          # 提交
    time.sleep(1.2)
    r = gt_read(PROBE)
    if r is not NOREAD:
        val, tt = r
        print(f'[OK] 粘贴回环通过 attempt={attempt+1} val={val:#x} tt={tt}')
        sys.exit(0)
    print(f'[{attempt+1}] 未读回，重试…')

print('[!!] 粘贴回环失败（输入管线全死）')
sys.exit(4)
