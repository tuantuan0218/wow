# -*- coding: utf-8 -*-
"""ahd_live_status.py — AHDriver 活体激活判定（内存直读，不依赖退出落盘）。

背景（2026-12-02 增量51）：SavedVariables 只在 /rl 或登出落盘，且 version 字段
只在新扫描时盖章——preflight 原先只看落盘，游戏在线+已激活也报 FAIL。
本模块在落盘 stale 时直读活体内存 `AHDriverDB.lastScan.version` 兜底判定。

纪律：游戏未运行时**绝不启动游戏**（用户令：没有必要的时候游戏不要在线），
只报告「待下次登录」。只读：底层 pbread.GlobalReader 仅有 RPM 调用面。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import struct
import sys
from pathlib import Path

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from pbread import NODE_STRIDE  # noqa: E402

# 视为「未激活」的版本集合：None=没有扫描记录，"0.2.0"=旧版
STALE_VERSIONS = {None, "0.2.0"}

WOW_CLASSES = ("GxWindowClass", "waApplication Window", "GxWindowClassD3d")


def find_wow_pid() -> int | None:
    """→ 游戏主窗口进程 pid，找不到返回 None。"""
    user32 = ctypes.windll.user32
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            return pid.value or None
    return None


def _find_field(gr, tbl: int, want: str):
    """在 Lua 表（地址）里按 string 键查字段 → (vtt, value) 或 None。

    节点布局与 pbread._walk_find 同口径：value@+0 / tt@+8 / key@+24，
    步长 NODE_STRIDE=56，槽数按 lsizenode 收口（node_size）。
    """
    node = gr.q(tbl, 0x28)
    if not (0x100000000 < node < 0x800000000000):
        return None
    slots = gr.node_size(tbl) or (1 << 18)
    for i in range(min(slots, 1 << 18)):
        nk = node + i * NODE_STRIDE
        kptr = gr.q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if gr.b1(kptr + 0x10) not in (4, 20):
            continue
        nb = gr.rd(kptr + 0x20, 64).split(b"\x00")[0]
        if nb != want.encode():
            continue
        return (gr.b1(nk, 8), gr.q(nk))
    return None


def _read_string(gr, sptr: int) -> str | None:
    """TString：len@+0x18，data@+0x20（pbread 同口径）。"""
    n = gr.q(sptr, 0x18)
    if not (0 < n < 4096):
        return None
    return gr.rd(sptr + 0x20, n).decode("utf-8", "replace")


def live_scan_version(pid: int | None = None) -> dict:
    """→ {'running': bool, 'pid': int|None, 'version': str|None, 'error': str|None}

    version 取活体 AHDriverDB.lastScan.version；running=False 时其余字段无意义。
    任何读取异常都折成 error 字符串，绝不抛出（preflight 兜底路径要稳）。
    """
    out = {"running": False, "pid": None, "version": None, "error": None}
    try:
        pid = pid or find_wow_pid()
        if not pid:
            return out
        out["pid"] = pid
        from pbread import GlobalReader

        gr = GlobalReader(pid)
        if not gr.L:
            out["error"] = "Lua L 未定位（可能在登录界面/读图）"
            return out
        tt, tbl = gr.read("AHDriverDB")
        if tt != 5:
            out["error"] = "AHDriverDB 不存在或非表（插件未加载？）"
            return out
        f = _find_field(gr, tbl, "lastScan")
        if not f or f[0] != 5 or not (0x100000000 < f[1] < 0x800000000000):
            out["error"] = "lastScan 不存在（新插件已载入但尚未扫描）"
            return out
        v = _find_field(gr, f[1], "version")
        if not v or v[0] != 4:
            out["error"] = "lastScan.version 不存在（尚未完成扫描）"
            return out
        out["version"] = _read_string(gr, v[1])
        out["running"] = True
        return out
    except Exception as e:  # noqa: BLE001 — 判定路径必须稳定返回
        out["error"] = f"{type(e).__name__}: {e}"
        return out


def activation_verdict(disk_ver: str | None, live: dict | None) -> tuple[bool, str]:
    """纯函数：落盘版本 + 活体状态 → (activated, detail)。自测覆盖决策矩阵。"""
    if disk_ver not in STALE_VERSIONS:
        return True, f"落盘 version={disk_ver}"
    if not live or not live.get("running"):
        reason = (live or {}).get("error") or "游戏未运行"
        return False, f"落盘 version={disk_ver}；活体不可判（{reason}）——按在线纪律待下次登录，不主动启动游戏"
    lv = live.get("version")
    if lv not in STALE_VERSIONS:
        return True, f"活体 version={lv}（落盘仍 {disk_ver}，下次退出自动落盘）"
    return False, f"活体 version={lv}（游戏在线但旧版在跑，需 /rl 或重登加载新版）"
