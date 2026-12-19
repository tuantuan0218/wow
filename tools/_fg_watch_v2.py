# -*- coding: utf-8 -*-
# _fg_watch_v2.py — 前台事件驱动发键器（30 分钟常驻，游戏一变前台立即发命令序列）
# 不抢前台不碰鼠标：搭 owner 自然点击的便车。触发后自动发 CMDS 并退出。
import ctypes, ctypes.wintypes as wt, time, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.windll.user32

HWND = int(sys.argv[1], 0)
CMDS = sys.argv[2:]
WINDOW_MIN = 30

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

t0 = time.time()
fired = 0
print(f'监视中（最长{WINDOW_MIN}分钟）：等待游戏窗口 {HWND:#x} 成为前台...')
while time.time() - t0 < WINDOW_MIN * 60 and fired < len(CMDS):
    if u32.GetForegroundWindow() == HWND:
        cmd = CMDS[fired]
        time.sleep(0.15)  # 等窗口完全激活
        if u32.GetForegroundWindow() == HWND:  # 确认仍在
            key(0x0D); time.sleep(0.9)
            type_cmd(cmd); time.sleep(0.3)
            key(0x0D); time.sleep(1.5)
            print(f'[{time.time()-t0:.1f}s] 已发: {cmd}', flush=True)
            fired += 1
            # 等传送/动画完成再等下一次前台
            time.sleep(6)
    else:
        time.sleep(0.15)
print(f'结束: {fired}/{len(CMDS)}')
