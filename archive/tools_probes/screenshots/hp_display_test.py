# -*- coding: utf-8 -*-
# hp_display_test.py - 屏幕血量显示测试（Set secret 值直接 SetText，禁止拼接）
# 发两条命令：
#   1) 屏幕中心常驻大号血量数字（C_Timer 每 0.5s 自更新）
#   2) GetText 回读探针（若返回明文 -> 打印 G1:<数字>）
# 然后 PrintWindow 截图（不抢焦点、被遮挡也能截）保存三个区域。
import ctypes, ctypes.wintypes as wt, time, subprocess, sys

user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(wt.LONG))]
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
        time.sleep(0.006)

def find_game_window():
    pid_out = subprocess.run(["powershell", "-NoProfile", "-Command",
        "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
        capture_output=True, text=True).stdout.strip()
    if not pid_out:
        print("[-] no Wow process"); sys.exit(1)
    gp = int(pid_out)
    result = []
    EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, l):
        p = wt.DWORD(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == gp and user32.IsWindowVisible(h):
            rc = wt.RECT(); user32.GetWindowRect(h, ctypes.byref(rc))
            if rc.right - rc.left > 400:
                result.append((h, rc))
        return True
    user32.EnumWindows(EnumProc(cb), 0)
    if not result:
        print("[-] no game window"); sys.exit(1)
    return result[0]

# 命令1：屏幕中心常驻血量（secret 直塞 SetText，无拼接）
CMD1 = ('/run local f=CreateFrame("Frame") local t=f:CreateFontString(nil,"OVERLAY","GameFontNormalHuge") '
        't:SetPoint("CENTER",0,150) t:SetText(UnitHealth("player")) '
        'C_Timer.NewTicker(0.5,function() t:SetText(UnitHealth("player")) end) print("D1 OK")')
# 命令2：GetText 回读探针
CMD2 = ('/run local f=CreateFrame("Frame") local t=f:CreateFontString() '
        't:SetText(UnitHealth("player")) print("G1:"..tostring(t:GetText()))')

hwnd, rc = find_game_window()
print(f"game hwnd {hwnd:#x} rect {rc.left},{rc.top},{rc.right},{rc.bottom}")
user32.SetForegroundWindow(hwnd)
time.sleep(0.8)

for i, cmd in enumerate((CMD1, CMD2), 1):
    send_key_vk(VK_RETURN); time.sleep(0.4)
    send_text(cmd); time.sleep(0.4)
    send_key_vk(VK_RETURN); time.sleep(0.8)
    print(f"[+] cmd{i} sent ({len(cmd)} chars)")

time.sleep(2.5)

# PrintWindow 截图（PW_RENDERFULLCONTENT=2，DXGI 渲染也能截）
import ctypes as C
gdi32 = C.WinDLL("gdi32")
w, h = rc.right - rc.left, rc.bottom - rc.top
hdc = user32.GetDC(hwnd)
memdc = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
gdi32.SelectObject(memdc, bmp)
ok = user32.PrintWindow(hwnd, memdc, 2)
print("PrintWindow:", ok)
gdi32.BitBlt(memdc, 0, 0, w, h, memdc, 0, 0, 0x00CC0020)

# BMP -> PNG via PIL
from PIL import Image
class BMIH(C.Structure):
    _fields_ = [("biSize", C.c_uint32), ("biWidth", C.c_long), ("biHeight", C.c_long),
                ("biPlanes", C.c_word), ("biBitCount", C.c_word), ("biCompression", C.c_uint32),
                ("biSizeImage", C.c_uint32), ("biXPelsPerMeter", C.c_long), ("biYPelsPerMeter", C.c_long),
                ("biClrUsed", C.c_uint32), ("biClrImportant", C.c_uint32)]
header_len = C.sizeof(C.c_uint32) * 2 + C.sizeof(BMIH)
buf = C.create_string_buffer(header_len + w * h * 4)
gdi32.GetDIBits(memdc, bmp, 0, h, C.byref(buf, header_len), C.byref(buf), 0)
im = Image.frombuffer("RGBA", (w, h), bytes(buf)[header_len:], "raw", "BGRA", 0, 1)
im = im.transpose(Image.FLIP_TOP_BOTTOM).convert("RGB")
im.save(r"D:\tdsh\wow\tools\hp_full.png")
# 中心区（血量数字）+ 左下聊天区
cx, cy = w // 2, h // 2
im.crop((cx - 250, cy - 220, cx + 250, cy - 60)).save(r"D:\tdsh\wow\tools\hp_center.png")
im.crop((0, h - 350, w // 2, h)).save(r"D:\tdsh\wow\tools\hp_chat.png")
print("[+] saved hp_full/hp_center/hp_chat")
gdi32.DeleteObject(bmp); gdi32.DeleteDC(memdc); user32.ReleaseDC(hwnd, hdc)
