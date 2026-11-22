# -*- coding: utf-8 -*-
# keymux.py - 跨进程发键协调（2026-11-23，待办第 7 项）
#
# 问题：pixelbridge（战斗发键）与 buff_keeper（补 buff 发键）是两个独立
# 进程，同抢一个 GCD 会互相吞键（开怪 8→5→6→7 四键挤兑实证）。
#
# 设计（判断优先于算术）：
#   · 双方发键后调 stamp() 登记 (pid, 时刻) 到 keymux.json（原子写）
#   · keeper 发键前调 free()：其他活进程 1.4s 内发过键 → 让路等下一轮
#   · pixelbridge 不让路——它有 gcdleft 游戏真值门，keeper 的键造成的
#     GCD 会被 gcdleft 格如实反映，天然避让，不必引入跨进程等待
#   · pid 探活口径同 pixelbridge auto.lock：死的当不存在，宁可拒判活
#
# 用法：
#   keeper（tools/ 目录内直接运行）：import keymux; keymux.free() / stamp()
#   pixelbridge（根目录）：from tools.keymux import free, stamp
import ctypes
import json
import os
import time

KEYMUX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keymux.json')
WINDOW = 1.4          # GCD 让路窗口（秒），同 pixelbridge SWD _gcd_busy 兜底口径


def _alive(pid):
    if pid <= 0:
        return False
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        ec = ctypes.c_ulong()
        k32.GetExitCodeProcess(h, ctypes.byref(ec))
        k32.CloseHandle(h)
        return ec.value == 259                    # STILL_ACTIVE
    except Exception:
        return True                               # 探不动宁可让路


def _read():
    """→ (pid, t)；读不到/损坏 → (None, 0)"""
    try:
        with open(KEYMUX, encoding='utf-8') as f:
            d = json.load(f)
        return int(d.get('pid', 0)), float(d.get('t', 0))
    except Exception:
        return None, 0


def free(window=WINDOW):
    """发键前调用：其他活进程 window 秒内发过键 → False（让路）。"""
    pid, t = _read()
    if pid is None or pid == os.getpid() or not _alive(pid):
        return True
    return (time.time() - t) >= window


def stamp():
    """发键后调用：登记 (pid, 时刻)。写失败静默——协调层不许拖垮主流程。"""
    try:
        tmp = KEYMUX + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'pid': os.getpid(), 't': time.time()}, f)
        os.replace(tmp, KEYMUX)
    except Exception:
        pass
