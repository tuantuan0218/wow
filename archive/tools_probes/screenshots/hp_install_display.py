# -*- coding: utf-8 -*-
# hp_install_display.py - 安装屏幕血量 ticker + Screenshot() 自证 + chatlog 复测
import ctypes, ctypes.wintypes as wt, time, subprocess, sys, os, glob

user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D
VK_MENU = 0x12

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

hwnd, gp = find_game_window()
if not hwnd: print("[-] no window"); sys.exit(1)
for i in range(3):
    user32.SetForegroundWindow(hwnd); time.sleep(0.5)
    if user32.GetForegroundWindow() == hwnd: break
    send_key(VK_MENU); send_key(VK_MENU, True); time.sleep(0.4)
if user32.GetForegroundWindow() != hwnd:
    print("[-] foreground FAIL"); sys.exit(2)
print("[+] foreground OK")

GAME = r"D:\World of Warcraft\_forever_"
SHOTS = os.path.join(GAME, "Screenshots")
LOG = os.path.join(GAME, "Logs", "WoWChatLog.txt")
shots_before = set(glob.glob(SHOTS + r"\*"))
log_mt0 = os.path.getmtime(LOG) if os.path.exists(LOG) else 0

def chat(cmd):
    send_key(VK_RETURN); time.sleep(0.35)
    send_text(cmd); time.sleep(0.35)
    send_key(VK_RETURN); time.sleep(0.9)
    print(f"[+] sent: {cmd[:64]}")

# 1) 再 toggle 一次 chatlog（上次状态未知，这次之后看文件是否更新来定论）
chat("/chatlog")
# 2) 安装屏幕中心血量 ticker（secret 直塞 SetText，无拼接）
chat('/run local f=CreateFrame("Frame","HPDispT",UIParent) f:SetPoint("CENTER",0,150) f:SetSize(300,80) local t=f:CreateFontString(nil,"OVERLAY","GameFontNormalHuge") t:SetPoint("CENTER") t:SetText(UnitHealth("player")) C_Timer.NewTicker(0.5,function() t:SetText(UnitHealth("player")) end) print("HPDISP2 OK")')
# 3) Lua 自拍两张（证明执行 + 留下原画质画面）
chat('/run Screenshot() print("SHOT1")')
time.sleep(1.0)
chat('/run Screenshot() print("SHOT2")')
time.sleep(3.0)

shots_after = set(glob.glob(SHOTS + r"\*"))
new = shots_after - shots_before
print(f"new screenshots: {len(new)}")
for p in sorted(new): print("   ", p)
log_mt1 = os.path.getmtime(LOG) if os.path.exists(LOG) else 0
print(f"chatlog updated: {log_mt1 != log_mt0}")
if log_mt1 != log_mt0:
    with open(LOG, "rb") as f:
        f.seek(0, 2); size = f.tell(); f.seek(max(0, size-4096))
        print("=== tail ===")
        print("\n".join(f.read().decode("utf-8","replace").splitlines()[-20:]))