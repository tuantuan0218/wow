import ctypes, ctypes.wintypes as wt, time, subprocess
import struct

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
time.sleep(0.5)

TESTS = [
    '/run print("HP1:"..UnitHealth("player"))',
    '/run local f=CreateFrame("Frame") local t=f:CreateFontString() t:SetText(UnitHealth("player")) print("HP2:"..(t:GetText() or "NIL"))',
]

for i, cmd in enumerate(TESTS):
    send_key_vk(VK_RETURN)
    time.sleep(0.35)
    send_text(cmd)
    time.sleep(0.35)
    send_key_vk(VK_RETURN)
    print(f"sent test {i+1}")
    time.sleep(1.5)

print("both sent - capturing chat area")
# screenshot bottom-left chat area
gdi32 = ctypes.WinDLL("gdi32")
user32.GetWindowRect.restype = wt.BOOL
class RECT(ctypes.Structure):
    _fields_ = [("L", wt.LONG), ("T", wt.LONG), ("R", wt.BONG if False else wt.LONG), ("B", wt.LONG)]
import ctypes.wintypes as wt2
class RECT2(ctypes.Structure):
    _fields_ = [("left", wt2.LONG), ("top", wt2.LONG), ("right", wt2.LONG), ("bottom", wt2.LONG)]
rect = RECT2()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
print(f"window rect: {rect.left},{rect.top} {rect.right}x{rect.bottom}")
