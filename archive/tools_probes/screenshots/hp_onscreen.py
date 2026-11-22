import ctypes, ctypes.wintypes as wt, time, subprocess

user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]
class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT)]
class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]

def send_key_vk(vk):
    a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wVk = vk
    b = INPUT(); b.type = INPUT_KEYBOARD; b.ki.wVk = vk; b.ki.dwFlags = KEYEVENTF_KEYUP
    user32.SendInput(2, (INPUT * 2)(a, b), ctypes.sizeof(INPUT))

def send_text(text):
    for ch in text:
        a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wScan = ord(ch); a.ki.dwFlags = KEYEVENTF_UNICODE
        b = INPUT(); b.type = INPUT_KEYBOARD; b.ki.wScan = ord(ch); b.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
        user32.SendInput(2, (INPUT * 2)(a, b), ctypes.sizeof(INPUT))
        time.sleep(0.008)

def find_game_window():
    result = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    pid_out = subprocess.run(["powershell", "-NoProfile", "-Command",
        "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
        capture_output=True, text=True).stdout.strip()
    gp = int(pid_out)
    def cb(h, l):
        p = wt.DWORD(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == gp and user32.IsWindowVisible(h):
            result.append(h)
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    return result[0] if result else None, gp

hwnd, GAME_PID = find_game_window()
print(f"game pid {GAME_PID} hwnd {hwnd:#x}")
user32.SetForegroundWindow(hwnd)
time.sleep(0.6)

CMD = '/run local f=CreateFrame("Frame","HPDisp",UIParent) f:SetPoint("CENTER",0,150) f:SetSize(300,80) local t=f:CreateFontString(nil,"OVERLAY","GameFontNormalHuge") t:SetPoint("CENTER") t:SetText("HP="..UnitHealth("player").." MP="..UnitPower("player"))'

send_key_vk(VK_RETURN)
time.sleep(0.35)
send_text(CMD)
time.sleep(0.35)
send_key_vk(VK_RETURN)
print("HP display command sent")
time.sleep(2.0)
