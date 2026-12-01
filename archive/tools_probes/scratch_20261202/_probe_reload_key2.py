# -*- coding: utf-8 -*-
# _probe_reload_key2.py — 用 PostMessage（keeper 同款、已验证对 / , . 有效）遍历按键找 reload 宏
# 判据：BuffProbe SavedVariables mtime 变化（reload 会重写）
import ctypes, ctypes.wintypes as wt, time, os, sys

user32 = ctypes.WinDLL('user32')
HWND = user32.FindWindowW(None, '魔兽世界')
if not HWND:
    print('未找到游戏窗口')
    sys.exit(1)
u32 = ctypes.WinDLL('user32')
u32.MapVirtualKeyW.restype = ctypes.c_uint

SV = r'D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\BuffProbe.lua'


def post_tap(vk):
    sc = u32.MapVirtualKeyW(vk, 0)
    # keeper 同款格式
    u32.PostMessageW(HWND, 0x0100, vk, 1 | ((sc & 0xFF) << 16) | (1 << 30))
    time.sleep(0.05)
    u32.PostMessageW(HWND, 0x0101, vk, 1 | ((sc & 0xFF) << 16) | (1 << 30) | (1 << 31))
    time.sleep(0.15)


base = os.path.getmtime(SV)
print('SV 基线:', time.strftime('%H:%M:%S', time.localtime(base)), '现在:', time.strftime('%H:%M:%S'))

# 候选：动作条6/7 的非战斗键 + 常用宏键
CANDS = [
    ('semicolon', 0xBA), ('backslash', 0xDC), ('rbracket', 0xDD), ('lbracket', 0xDB),
    ('grave', 0xC0), ('quote', 0xDE),
    ('F1', 0x70), ('F2', 0x71), ('F3', 0x72), ('F4', 0x73), ('F5', 0x74),
    ('F6', 0x75), ('F7', 0x76), ('F8', 0x77), ('F9', 0x78), ('F10', 0x79),
    ('F11', 0x7A), ('F12', 0x7B),
]
found = None
for name, vk in CANDS:
    post_tap(vk)
    for _ in range(8):
        time.sleep(1)
        now = os.path.getmtime(SV)
        if now > base:
            print(f'  ✅ {name} (vk={vk:#x}) 触发 reload！SV → {time.strftime("%H:%M:%S", time.localtime(now))}')
            found = name
            break
    if found:
        break
    print(f'  ✗ {name}')

print('结果:', found if found else '未找到')
