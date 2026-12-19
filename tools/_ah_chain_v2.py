# -*- coding: utf-8 -*-
# _ah_chain_v2.py — AH 开窗全链（传送落地后自动跑）：target全名→Interact→验证
# 用法: python _ah_chain_v2.py <hwnd_hex>
import ctypes, ctypes.wintypes as wt, time, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.windll.user32

HWND = int(sys.argv[1], 0)

def key(vk, shift=False):
    sc = u32.MapVirtualKeyW(vk, 0)
    if shift:
        u32.keybd_event(0x10, 0, 0, 0); time.sleep(0.01)
    u32.keybd_event(vk, sc, 0, 0); u32.keybd_event(vk, sc, 2, 0)
    if shift:
        u32.keybd_event(0x10, 0, 2, 0)
    time.sleep(0.035)

def type_cmd(cmd):
    SH = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    VK = {'/': 0xBF, ' ': 0x20, '.': 0xB4, '(': 0x39, ')': 0x30, '"': 0xDE}
    for ch in cmd:
        vk = VK.get(ch) or ord(ch.upper())
        key(vk, shift=ch in SH)

def wait_fg(timeout=300, label=''):
    """等游戏窗口变前台（owner 点它），最多 timeout 秒"""
    t0 = time.time()
    print(f'等待前台{label}...', flush=True)
    while time.time() - t0 < timeout:
        if u32.GetForegroundWindow() == HWND:
            time.sleep(0.15)
            if u32.GetForegroundWindow() == HWND:
                return True
        time.sleep(0.15)
    return False

def run_cmd(cmd, wait=1.5):
    key(0x0D); time.sleep(0.9)
    type_cmd(cmd); time.sleep(0.3)
    key(0x0D); time.sleep(wait)

# 链：每步都等 owner 点窗口（前台在手瞬间发）
# 步骤1：/targetexact 拍卖师弗拉塔（中文走剪贴板）
import win32clipboard
def paste_cmd(cmd, wait=1.5):
    key(0x0D); time.sleep(0.9)
    win32clipboard.OpenClipboard()
    win32clipboard.EmptyClipboard()
    win32clipboard.SetClipboardText(cmd, win32clipboard.CF_UNICODETEXT)
    win32clipboard.CloseClipboard()
    time.sleep(0.2)
    u32.keybd_event(0x11, 0, 0, 0); time.sleep(0.04)
    key(0x56)  # V
    u32.keybd_event(0x11, 0, 2, 0); time.sleep(0.6)
    key(0x0D); time.sleep(wait)

if wait_fg(300, '（步骤1: target）'):
    paste_cmd('/targetexact 拍卖师弗拉塔', 1.5)
    print('target 已发', flush=True)
if wait_fg(300, '（步骤2: Interact）'):
    paste_cmd('/run InteractUnit("target")', 3)
    print('InteractUnit 已发', flush=True)
print('链完成', flush=True)
