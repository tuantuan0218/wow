# -*- coding: utf-8 -*-
# _set_pbrnext.py — 通过游戏聊天框 /run 写测试用全局 PBRNextSpellID
#
# ══ 为什么需要（活体验证手段，非产线手段）══
# PBRotate 未加载（WTF AddOns.txt 里 disabled，且 /reload 不重读该文件——需重启
# 客户端）。为在不动游戏文件、不重启客户端的前提下完成「决策层 → tap 直发」
# 端到端活体验证，用 /run 手工写***同名全局变量*** PBRNextSpellID：
#   · 与 PBRotate 加载后写的完全是同一个变量同一个类型（number）
#   · pbread.GlobalReader 读取路径零改动
#   · 门禁/节流/施法链零改动
# 因此这次验证覆盖目标要求的全链路；等 PBRotate 真正加载后代码不用改一行。
#
# ══ 用法 ══
#   python _set_pbrnext.py 25064 589          # 写 589（暗言术：痛）
#   python _set_pbrnext.py 25064 0            # 清零
#   python _set_pbrnext.py 25064 --read       # 只读当前值
import ctypes, ctypes.wintypes as wt, sys, time
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import pbread

user32 = ctypes.WinDLL('user32', use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN = 0x0D


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class _U(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ('u',)
    _fields_ = [('type', wt.DWORD), ('u', _U)]


def key_vk(vk):
    a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wVk = vk
    b = INPUT(); b.type = INPUT_KEYBOARD; b.ki.wVk = vk
    b.ki.dwFlags = KEYEVENTF_KEYUP
    user32.SendInput(2, (INPUT * 2)(a, b), ctypes.sizeof(INPUT))


def key_char(ch):
    a = INPUT(); a.type = INPUT_KEYBOARD; a.ki.wScan = ord(ch)
    a.ki.dwFlags = KEYEVENTF_UNICODE
    b = INPUT(); b.type = INPUT_KEYBOARD; b.ki.wScan = ord(ch)
    b.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
    user32.SendInput(2, (INPUT * 2)(a, b), ctypes.sizeof(INPUT))


def type_text(s):
    for ch in s:
        key_char(ch)
        time.sleep(0.004)


def find_hwnd(pid):
    hwnds = []
    EP = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(h, lp):
        p = wt.DWORD(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h):
            r = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            hwnds.append((h, (r.right - r.left) * (r.bottom - r.top)))
        return True
    user32.EnumWindows(EP(cb), 0)
    return max(hwnds, key=lambda x: x[1])[0] if hwnds else None


def main():
    pid = int(sys.argv[1])
    gr = pbread.GlobalReader(pid)
    if len(sys.argv) < 3 or sys.argv[2] == '--read':
        print(f'PBRNextSpellID = {gr.read_number("PBRNextSpellID")!r}')
        return 0
    val = int(sys.argv[2], 0)
    hwnd = find_hwnd(pid)
    assert hwnd, '找不到游戏窗口'
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    cmd = f'/run PBRNextSpellID = {val}'
    key_vk(VK_RETURN)
    time.sleep(0.35)
    type_text(cmd)
    time.sleep(0.25)
    key_vk(VK_RETURN)
    time.sleep(0.6)
    print(f'[+] 已发送: {cmd}')
    got = gr.read_number('PBRNextSpellID')
    tt, _ = gr.read('PBRNextSpellID')
    print(f'[=] 读回 PBRNextSpellID = {got!r}  (tt={tt})  '
          f'{"✅ 一致" if got == float(val) else "⚠ 不一致/未生效"}')
    return 0 if got == float(val) else 1


if __name__ == '__main__':
    sys.exit(main())
