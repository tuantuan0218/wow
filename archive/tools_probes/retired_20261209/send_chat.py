import ctypes, ctypes.wintypes as wt, time, subprocess

user32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32")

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
    inp0 = INPUT(); inp0.type = INPUT_KEYBOARD; inp0.ki.wVk = vk
    inp1 = INPUT(); inp1.type = INPUT_KEYBOARD; inp1.ki.wVk = vk; inp1.ki.dwFlags = KEYEVENTF_KEYUP
    user32.SendInput(2, (INPUT * 2)(inp0, inp1), ctypes.sizeof(INPUT))

def send_char(ch):
    inp0 = INPUT(); inp0.type = INPUT_KEYBOARD; inp0.ki.wScan = ord(ch); inp0.ki.dwFlags = KEYEVENTF_UNICODE
    inp1 = INPUT(); inp1.type = INPUT_KEYBOARD; inp1.ki.wScan = ord(ch); inp1.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
    user32.SendInput(2, (INPUT * 2)(inp0, inp1), ctypes.sizeof(INPUT))

def send_text(text):
    for ch in text:
        send_char(ch)
        time.sleep(0.01)

def find_game_window():
    import ctypes
    user32.EnumWindows.restype = wt.BOOL
    result = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, l):
        p = wt.DWORD(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == GAME_PID and user32.IsWindowVisible(h):
            t = ctypes.create_unicode_buffer(64)
            user32.GetWindowTextW(h, t, 64)
            if t.value:
                result.append(h)
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    return result[0] if result else None

pid_out = subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip()
GAME_PID = int(pid_out)
print(f"game pid: {GAME_PID}")
hwnd = find_game_window()
print(f"game window: {hwnd:#x}")
if not hwnd:
    print("game window not found")
    raise SystemExit(1)

# bring to foreground
user32.SetForegroundWindow(hwnd)
time.sleep(0.5)

TESTS = [
    '/run local f=CreateFrame("Frame") local t=f:CreateFontString() t:SetText(UnitHealth("player")) print("GT:"..(t:GetText() or "NIL"))',
]

for i, cmd in enumerate(TESTS):
    send_key_vk(VK_RETURN)  # open chat
    time.sleep(0.3)
    send_text(cmd)
    time.sleep(0.3)
    send_key_vk(VK_RETURN)  # send
    print(f"sent test {i+1}")
    time.sleep(1.0)

print("done - check game chat for GT: output")
