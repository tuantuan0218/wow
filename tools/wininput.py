# -*- coding: utf-8 -*-
# wininput.py — SendInput 硬件级发键共享层（库）
#
# 为什么有这个文件（2026-11-29 复盘沉淀）：
#   2026-11-28 曾把「发键没反应」误判为「客户端拦截」，先后在 buff_keeper.py 与
#   send_key.py 两处各踩一次 INPUT 结构体坑：x64 下 INPUT = 4B type + 最大 32B union
#   = 40 字节；旧实现写成 32 字节 → SendInput 返回 0 且不报错，一个键都没发出去。
#   教训：判定「外部限制」前必须先检查调用返回值 + 结构体尺寸。
#   本模块把这件事做成一次正确的实现，所有发键方 import 它，不再各写一份。
#
# 用法：
#   import wininput
#   wininput.press_vk(0xBF)                    # 按一下（down+up）
#   wininput.send_vk(0xBF, down=True)          # 只发 down / up
#   wininput.ensure_input_size()               # 自检：返回 sizeof(INPUT)，x64 应为 40
#
# 安全约定：send_vk/press_vk 返回值恒为 bool；返回 False 时调用方必须当失败处理
#           （2026-11-28 教训：投递失败被误记为成功 → 后续逻辑全错）。

import ctypes
import ctypes.wintypes as wt
import time

user32 = ctypes.WinDLL('user32', use_last_error=True)

_ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong

KEYEVENTF_KEYUP = 0x0002
INPUT_KEYBOARD = 1


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD), ('dwExtraInfo', _ULONG_PTR)]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', _ULONG_PTR)]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [('uMsg', wt.DWORD), ('wParamL', wt.WORD), ('wParamH', wt.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [('mi', _MOUSEINPUT), ('ki', _KEYBDINPUT), ('hi', _HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    """x64 下 sizeof == 40（4B type + 32B union + 4B 对齐填充）。"""
    _anonymous_ = ('u',)
    _fields_ = [('type', wt.DWORD), ('u', _INPUTUNION)]


user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wt.UINT
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT


def ensure_input_size():
    """自检结构体尺寸。x64 必须 40；返回实际值供调用方断言。
    曾因写成 32 字节静默失败——这个函数就是那道护栏。"""
    n = ctypes.sizeof(INPUT)
    if ctypes.sizeof(ctypes.c_void_p) == 8 and n != 40:
        raise RuntimeError(
            f'INPUT 结构体尺寸={n}，x64 下必须 40（type 4B + union 32B + 对齐 4B）。'
            '少写 union 会让 SendInput 返回 0 且不报错。')
    return n


def send_vk(vk, down=True):
    """发单个键的 down 或 up 事件。返回 True 表示 SendInput 确实投递了 1 个事件。"""
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki.wVk = vk
    inp.ki.wScan = user32.MapVirtualKeyW(vk, 0)
    inp.ki.dwFlags = 0 if down else KEYEVENTF_KEYUP
    # 关键：必须检查返回值，不能假定成功（2026-11-28 血泪坑）
    return user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) == 1


def press_vk(vk, hold=0.004):
    """按一下：down → hold 秒 → up。返回 down 与 up 都成功才为 True。
    hold 默认 4ms（cc09af8 实测：游戏识别只需几毫秒，原 60ms 是纯延迟）。"""
    ok1 = send_vk(vk, True)
    time.sleep(hold)
    ok2 = send_vk(vk, False)
    return ok1 and ok2
