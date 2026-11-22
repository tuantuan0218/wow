# -*- coding: utf-8 -*-
# hp_chatlog_test.py - 聊天日志数据链实测
# 流程：前台校验 -> /chatlog -> GetText 探针 print -> 读 WoWChatLog.txt 尾巴
# 安全：GetForegroundWindow 必须等于游戏窗口才发键盘
import ctypes, ctypes.wintypes as wt, time, subprocess, sys, os

user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
VK_MENU = 0x12  # ALT

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(wt.LONG))]
class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]
class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]

def send_key(vk, up=False):
    a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wVk = vk
    if up: a.ki.dwFlags = KEYEVENTF_KEYUP
    user32.SendInput(1, ctypes.byref(a), ctypes.sizeof(INPUT))

def send_text(text):
    for ch in text:
        a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wScan = ord(ch); a.ki.dwFlags = KEYEVENTF_UNICODE
        b = INPUT(); b.type = INPUT_KEYBOARD; b.ki.wScan = ord(ch); b.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
        user32.SendInput(2, (INPUT * 2)(a, b), ctypes.sizeof(INPUT))
        time.sleep(0.005)

def find_game_window():
    pid_out = subprocess.run(["powershell","-NoProfile","-Command",
        "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
        capture_output=True, text=True).stdout.strip()
    gp = int(pid_out); result = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, l):
        p = wt.DWORD(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == gp and user32.IsWindowVisible(h):
            rc = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(rc))
            if rc.right-rc.left > 400: result.append(h)
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    return (result[0], gp) if result else (None, gp)

LOG = r"D:\World of Warcraft\_forever_\Logs\WoWChatLog.txt"

def tail_log(n=25):
    if not os.path.exists(LOG): return "(no file)"
    with open(LOG, "rb") as f:
        f.seek(0, 2); size = f.tell()
        back = min(size, 8192); f.seek(size - back)
        data = f.read().decode("utf-8", "replace")
    return "\n".join(data.splitlines()[-n:])

hwnd, gp = find_game_window()
if not hwnd:
    print("[-] no game window"); sys.exit(1)
print(f"game pid={gp} hwnd={hwnd:#x}")

# 前台校验（最多重试 3 次）
fg = 0
for i in range(3):
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    fg = user32.GetForegroundWindow()
    if fg == hwnd: break
    # ALT 轻敲技巧解除前台锁
    send_key(VK_MENU); send_key(VK_MENU, True); time.sleep(0.4)
fg = user32.GetForegroundWindow()
if fg != hwnd:
    print(f"[-] foreground FAIL fg={fg:#x} != hwnd={hwnd:#x} -- 不发键盘，避免误输入")
    sys.exit(2)
print("[+] foreground OK")

mt0 = os.path.getmtime(LOG) if os.path.exists(LOG) else 0

def chat(cmd):
    send_key(VK_RETURN); time.sleep(0.35)
    send_text(cmd); time.sleep(0.35)
    send_key(VK_RETURN); time.sleep(0.9)
    print(f"[+] sent: {cmd[:70]}...")

# 1) 开聊天日志
chat("/chatlog")
time.sleep(0.5)

# 2) GetText 探针（若回读明文则 GT[数字][string]）
chat('/run local f=CreateFrame("Frame") local t=f:CreateFontString() t:SetText(UnitHealth("player")) local v=t:GetText() print("GT["..tostring(v).."]["..type(v).."]")')
time.sleep(0.8)

# 3) 再发一条辨识标记
chat('/run print("MARK2024")')
time.sleep(2.0)

mt1 = os.path.getmtime(LOG) if os.path.exists(LOG) else 0
print(f"log mtime before={mt0} after={mt1} updated={mt1 != mt0}")
print("=== log tail ===")
print(tail_log(30))