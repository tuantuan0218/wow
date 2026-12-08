# -*- coding: utf-8 -*-
# drive_reload.py — 注入 /reload 激活 FlashTapDriver v2.9（剪贴板+Ctrl+V 通道）
# 前置：用户已授权全权操作；游戏须前台且脱战。
# 流程：disarm → 截图确认 → Enter 开聊天 → Ctrl+V 粘贴 → Enter 发送 → 等重载 → 验证 db.ver=v2.9
import subprocess, sys, time, os, ctypes, ctypes.wintypes as wt
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 19112

u32 = ctypes.WinDLL('user32')

def game_hwnd():
    res = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == PID and u32.IsWindowVisible(h):
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            res.append((h, (r.right - r.left) * (r.bottom - r.top)))
        return True
    u32.EnumWindows(cb, 0)
    return max(res, key=lambda x: x[1])[0] if res else None

def key(vk, sc=None):
    sc = sc if sc is not None else u32.MapVirtualKeyW(vk, 0)
    u32.keybd_event(vk, sc, 0, 0); time.sleep(0.04)
    u32.keybd_event(vk, sc, 2, 0); time.sleep(0.04)

# 1) 干净 disarm（铁律：reload 前 tap 不得带残留）
if os.path.exists(os.path.join(HERE, 'flash_tap_state.json')):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'flash_tap.py'), str(PID), 'disarm'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
    print((r.stdout or '').strip().splitlines()[-1] if (r.stdout or '').strip() else 'disarm 输出空')

# 2) 剪贴板放命令
cmd = '/reload'
subprocess.run(['powershell', '-NoProfile', '-Command', f'Set-Clipboard -Value "{cmd}"'],
               capture_output=True, timeout=30)
print('[+] 剪贴板已设:', cmd)

# 3) 前台化 + 注入
hwnd = game_hwnd()
assert hwnd, '游戏窗口未找到'
u32.SetForegroundWindow(hwnd)
time.sleep(0.5)
fg = u32.GetForegroundWindow()
print(f'[+] hwnd={hwnd:#x} 前台确认={fg == hwnd}')

key(0x0D)          # Enter 开聊天框
time.sleep(0.4)
u32.keybd_event(0x11, 0, 0, 0); time.sleep(0.04)   # Ctrl down
key(0x56)                                            # V
u32.keybd_event(0x11, 0, 2, 0); time.sleep(0.04)   # Ctrl up
time.sleep(0.4)
key(0x0D)          # Enter 发送
print('[+] /reload 已注入，等重载 15s …')

# 4) 等重载完成，验证 db.ver
sys.argv = ['flash_tap.py', str(PID)]
src = open(os.path.join(HERE, 'flash_tap.py'), encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx', '__file__': os.path.join(HERE, 'flash_tap.py')}

def read_dbver():
    try:
        exec(head, ns)
        L = ns['find_L']()
        if not L:
            return None
        ns['L'] = L
        q, rd, b1 = ns['q'], ns['rd'], ns['b1']
        G = q(L + 0x38)
        registry = q(G + 0xb8)
        arr = q(registry + 0x20)
        for idx in (1, 2):
            t = q(arr + idx * 24)
            if not (0x100000000 < t < 0x800000000000 and b1(t + 0x10) == 5):
                continue
            node = q(t, 0x28)
            for i in range(1 << 16):
                nk = node + i * 48
                kptr = q(nk, 24)
                if not (0x100000000 < kptr < 0x800000000000):
                    continue
                if b1(kptr + 0x10) not in (4, 20):
                    continue
                if rd(kptr + 0x20, 48).split(b'\x00')[0] != b'FlashTapDriverDB':
                    continue
                db = q(nk, 0)
                dnode = q(db, 0x28)
                for j in range(1 << 10):
                    dk = dnode + j * 48
                    dptr = q(dk, 24)
                    if not (0x100000000 < dptr < 0x800000000000):
                        continue
                    if b1(dptr + 0x10) not in (4, 20):
                        continue
                    nm = rd(dptr + 0x20, 32).split(b'\x00')[0]
                    if nm == b'ver':
                        v = q(dk, 0)
                        vt = b1(dk + 8)
                        if vt in (4, 20):
                            return rd(v + 0x20, 16).split(b'\x00')[0].decode()
            return 'DB无ver字段'
    except Exception as e:
        return f'读取异常 {e!r}'
    return None

deadline = time.time() + 60
ver = None
while time.time() < deadline:
    time.sleep(5)
    ver = read_dbver()
    print(f'  ver = {ver}')
    if ver == 'v2.9':
        break
print('[OK] v2.9 已激活' if ver == 'v2.9' else f'[!] 未确认 v2.9（ver={ver}）')
