# -*- coding: utf-8 -*-
# level_check.py — loop goal check 第二段：零输入只读游戏内存读等级
# 骨架照 tools/airbak/goal_check_transfer.ps1 语义：
#   等级 >= 60 → print SCORE: <lv>; exit 0
#   等级 <  60 → print SCORE: <lv>; exit 2
#   读不到     → print SCORE: 0;    exit 2
# 铁律：只读（GlobalReader 全 RPM），绝不发键/注入/写内存/杀进程。
import re
import sys
import os
import ctypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pbread import GlobalReader

TARGET_LEVEL = 60


def find_pid(name):
    """Toolhelp 快照找指定进程名 pid（只读，name 如 'Wow.exe'）。→ int 或 None。

    x64 实证坑（2026-12-26，三连坑全踩过）：
    1. HANDLE 是 64 位，缺省 restype=c_int 截断句柄 → 枚举恒空；
    2. 该结构 Windows 头按 4 字节打包（szExeFile@44，sizeof=564），
       自然对齐版本（576）会读串名字；
    3. 系统实测要 dwSize=568 ≠ sizeof(564) → 忄须用 568 字节缓冲再
       from_buffer 覆盖，直接 byref 564 对象填 568 会被内核越界写 4 字节。
    """
    TH32CS_SNAPPROCESS = 0x2

    class PE32W(ctypes.Structure):
        _pack_ = 4
        _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong),
                    ('th32ProcessID', ctypes.c_ulong),
                    ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', ctypes.c_ulong), ('cntThreads', ctypes.c_ulong),
                    ('th32ParentProcessID', ctypes.c_ulong),
                    ('pcPriClassBase', ctypes.c_size_t),
                    ('dwFlags', ctypes.c_ulong), ('szExeFile', ctypes.c_wchar * 260)]

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
    k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k32.Process32FirstW.restype = ctypes.c_int
    k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k32.Process32NextW.restype = ctypes.c_int
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    INVALID = ctypes.c_void_p(-1).value
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID:
        return None
    try:
        buf = ctypes.create_string_buffer(568)          # 系统期望 dwSize=568
        ctypes.memmove(buf, ctypes.byref(ctypes.c_ulong(568)), 4)
        e = PE32W.from_buffer(buf)
        ok = k32.Process32FirstW(snap, buf)
        while ok:
            if e.szExeFile == name:
                return int(e.th32ProcessID)
            ctypes.memmove(buf, ctypes.byref(ctypes.c_ulong(568)), 4)
            ok = k32.Process32NextW(snap, buf)
    finally:
        k32.CloseHandle(snap)
    return None


def find_wow_pid():
    return find_pid('Wow.exe')


def read_level():
    """只读玩家等级。→ int 或 None（读不到）"""
    pid = find_wow_pid()
    if not pid:
        return None
    try:
        gr = GlobalReader(pid)
    except Exception:
        return None
    if not gr.L:
        return None
    # 优先 AGRSTATE（AutoGrind60 refreshHUD 导出 "lv<X> xp<Y>%"）
    s = gr.read_string('AGRSTATE')
    if s:
        m = re.search(r'lv(\d+)', s)
        if m:
            return int(m.group(1))
    # 兜底 AGRHudLine（HUD 行内 lv<digits>）
    s = gr.read_string('AGRHudLine')
    if s:
        m = re.search(r'lv(\d+)', s)
        if m:
            return int(m.group(1))
    return None


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    lv = read_level()
    if lv is None:
        print('NOT-READY: 读不到玩家等级（游戏未开/未进世界/AGRSTATE 未部署）——纯只读失败，不动游戏')
        print('SCORE: 0')
        sys.exit(2)
    print(f'LEVEL: {lv}')
    print(f'SCORE: {lv}')
    sys.exit(0 if lv >= TARGET_LEVEL else 2)
