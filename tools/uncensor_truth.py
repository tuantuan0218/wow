# -*- coding: utf-8 -*-
"""uncensor_truth.py — 现场读 Wow 进程 overrideArchive 真值（只读，供 prod_status 判定）。

★2026-12-13 为什么需要它：
  本机对 .NET pin 进程的 OpenProcess 被外部拦截（err=5），uncensor_watch 的无
  --handle 模式已不可用；现行启动链是 launch_uncensor_suspended.py 句柄继承，
  不经过 uncensor_watch.py → 它既无进程也不落 uncensor_state.json。
  旧 prod_status 口径（查 watcher 进程 + state 产物）于是永久报红，即使内存真值
  已经是 0（12-13 08:11 实测：byte=0/slots=0 全绿而 prod_status DEAD）。
  现改为「Wow 在跑就现场读内存」：byte=0 且 svc 两槽全 '0' 且三元组归零才算绿；
  无游戏 → None（无从判定，不算红：维护期无游戏，pin 自然也不在）。

偏移与 _uncensor_check.py 同源（71542：uncensor=0x862A5C8 / svc=0x862A510 /
violence=0x85A6F64，2026-12-19 重标定；三偏移相对 71427 统一 +0x49000）。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt

# 偏移常量单一来源：_uncensor_check.py（同目录）。两套判据各存一份常量正是
# 客户端更新后「只改一边 → 静默错判」的起点。该模块只做 ctypes 声明，无副作用。
from _uncensor_check import (SVC_RVA, SLOTS, TRIPLE_OFF, UNCENSOR_RVA,
                             VIOLENCE_RVA)  # noqa: F401

_k32 = ctypes.WinDLL('kernel32', use_last_error=True)
_k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
_k32.OpenProcess.restype = wt.HANDLE
_k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
_k32.ReadProcessMemory.restype = wt.BOOL


class _PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('pid', wt.DWORD),
                ('defHeap', ctypes.c_void_p), ('modID', wt.DWORD),
                ('cntThreads', wt.DWORD), ('ppid', wt.DWORD),
                ('priClass', ctypes.c_long), ('flags', wt.DWORD),
                ('exe', ctypes.c_wchar * 260)]


class _ME32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('mid', wt.DWORD), ('ppid', wt.DWORD),
                ('gcnt', wt.DWORD), ('pcnt', wt.DWORD),
                ('base', ctypes.POINTER(ctypes.c_byte)), ('size', wt.DWORD),
                ('hmod', ctypes.c_void_p), ('name', ctypes.c_wchar * 256),
                ('path', ctypes.c_wchar * 260)]


def _rd(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if _k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def _q(h, addr):
    d = _rd(h, addr, 8)
    return int.from_bytes(d, 'little') if len(d) == 8 else 0


def wow_pid():
    """→ 最年轻的 Wow.exe pid（0=没在跑）"""
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)
    try:
        pe = _PE32(); pe.dwSize = ctypes.sizeof(_PE32)
        ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
        found = 0
        while ok:
            if pe.exe.lower() == 'wow.exe':
                found = pe.pid
            ok = _k32.Process32NextW(snap, ctypes.byref(pe))
        return found
    finally:
        _k32.CloseHandle(snap)


def module_base(pid):
    snap = _k32.CreateToolhelp32Snapshot(0x8, pid)   # TH32CS_SNAPMODULE
    try:
        me = _ME32(); me.dwSize = ctypes.sizeof(_ME32)
        if _k32.Module32FirstW(snap, ctypes.byref(me)):
            return ctypes.cast(me.base, ctypes.c_void_p).value or 0
        return 0
    finally:
        _k32.CloseHandle(snap)


def read(pid=0):
    """→ {'ok','byte','slots','pid'} 或 None（无游戏/读不到/偏移不符）

    ok=True 的充要条件：默认值字节 0 且 svc 两槽都指向 "0" 且三元组全 0。
    只把 +0x118/+0x160 当信息展示的旧口径不变——它们是写集，不是判据。"""
    pid = pid or wow_pid()
    if not pid:
        return None
    base = module_base(pid)
    if not base:
        return None
    h = _k32.OpenProcess(0x1F0FFF, False, pid) or _k32.OpenProcess(0x0438, False, pid)
    if not h:
        return None
    try:
        val = _rd(h, base + UNCENSOR_RVA, 1)
        svc = _q(h, base + SVC_RVA)
        if not val or not svc:
            return None
        name = _rd(h, svc + 0x88, 16).split(b'\x00')[0]
        if name != b'overrideArchive':
            return None      # 偏移随 build 漂移 → 交给调用方报「不可判」
        slots = []
        for off in SLOTS:
            p = _q(h, svc + off)
            slots.append(_rd(h, p, 1).split(b'\x00')[0].decode('utf-8', 'replace')
                         if p else '')
        tri = _rd(h, svc + TRIPLE_OFF, 12)
        # ★2026-12-14 violenceLevel 展示位（2=红血正常档；判据纳入待用户视觉确认）
        vio = _rd(h, base + VIOLENCE_RVA, 4)
        vio_val = int.from_bytes(vio, 'little') if vio and len(vio) == 4 else None
        # ★2026-12-14 18:4x 用户视觉确认反和谐成功 → violence==2 纳入判据：
        #   双层缺一不可绿（archive=模型/坟包层，violence=血液/gore 层）。
        return {'ok': val[0] == 0 and all(s == '0' for s in slots)
                and tri == bytes(12) and vio_val == 2,
                'byte': val[0], 'slots': slots, 'pid': pid,
                'triple_zero': tri == bytes(12),
                'violence': vio_val}
    finally:
        _k32.CloseHandle(h)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    r = read(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    print(r if r else '[!] 无游戏或读不到（偏移不符时同样返回 None）')
    sys.exit(0 if (r and r['ok']) else 1)
