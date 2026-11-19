# -*- coding: utf-8 -*-
"""两轮 reload 时序（仅前台==游戏时按 ；，绝不抢焦点）：
第 1 轮装载遥测版 → 等采集 → 第 2 轮落盘 → 轮询 SV mtime 确认落盘。"""
import ctypes
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
from press_macro import find_wow, tap

user32 = ctypes.windll.user32
SV = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables\PixelBridge.lua")


def fg_is_wow(hwnd):
    # hwnd 只取一次（本客户端窗口类可能有兜底匹配路径，重复 Find 可能漂）
    return user32.GetForegroundWindow() == hwnd


def wait_fg(hwnd, timeout=90):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if fg_is_wow(hwnd):
            return True
        time.sleep(2)
    return False


def wait_sv_fresh(old_mtime, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if SV.exists() and SV.stat().st_mtime > old_mtime:
            return True
        time.sleep(1.5)
    return False


hwnd = find_wow()
if not hwnd:
    print("[FAIL] 找不到游戏窗口")
    raise SystemExit(2)
print(f"游戏 hwnd=0x{hwnd:X}")
old_mt = SV.stat().st_mtime if SV.exists() else 0

if not wait_fg(hwnd, 90):
    print("[等待超时] 游戏窗口一直不在前台——请点一下游戏窗口后重跑")
    raise SystemExit(2)

print("[1/4] 第 1 次 ；（装载遥测版）")
tap(186)
time.sleep(15)          # 等 diag 首采（6s）+ 余量

print("[2/4] 等前台回游戏…")
if not wait_fg(hwnd, 90):
    print("[等待超时] 请再点一下游戏窗口")
    raise SystemExit(2)
print("[3/4] 第 2 次 ；（落盘遥测）")
tap(186)
ok = wait_sv_fresh(old_mt, 40)
print("[4/4] " + ("[OK] SV 已更新，可解析三键" if ok else
      "[WARN] SV mtime 未更新——第 2 次 ； 可能未生效，重试"))
