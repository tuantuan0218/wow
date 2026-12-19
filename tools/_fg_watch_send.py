# -*- coding: utf-8 -*-
# _fg_watch_send.py — 前台窗口期发键器：游戏一变前台立即发命令序列（60 秒窗）
# 纯后台策略：不抢前台，只搭 owner 自然点游戏窗口的便车
import ctypes, ctypes.wintypes as wt, time, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

HWND = int(sys.argv[1], 0)
CMDS = sys.argv[2:]  # 命令列表，依次发送
WINDOW = 60  # 秒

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
    VK = {'/': 0xBF, ' ': 0x20, '.': 0xB4}
    for ch in cmd:
        vk = VK.get(ch) or ord(ch.upper())
        key(vk, shift=ch in SH)

def send_cmd(cmd, chat_open_wait=0.9):
    key(0x0D); time.sleep(chat_open_wait)   # Enter 开聊天框
    type_cmd(cmd); time.sleep(0.3)
    key(0x0D)                                # Enter 执行
    time.sleep(1.5)

t0 = time.time()
fired = 0
while time.time() - t0 < WINDOW and fired < len(CMDS):
    fg = u32.GetForegroundWindow()
    if fg == HWND:
        # 游戏在前台！0.1 秒内开火
        cmd = CMDS[fired]
        send_cmd(cmd)
        fired += 1
        print(f'[{time.time()-t0:.1f}s] 已发: {cmd}')
        # 等待前台再次回到游戏（owner 可能切走）
        t_wait = time.time()
        while time.time() - t_wait < 8 and u32.GetForegroundWindow() != HWND:
            time.sleep(0.1)
    else:
        time.sleep(0.1)
print(f'完成: {fired}/{len(CMDS)} 命令已发')
