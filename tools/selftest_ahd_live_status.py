# -*- coding: utf-8 -*-
"""selftest_ahd_live_status.py — 活体验活模块自测（不碰真实游戏内存）。

覆盖：
  A. activation_verdict 决策矩阵（5 档）
  B. _find_field 嵌套提取（FakeGr 仿真内存：AHDriverDB→lastScan→version）
  C. lastScan 缺失/非表 → error 兜底，不抛
  D. 游戏未运行 → running=False，不启动游戏
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import ahd_live_status as M  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


# ── A. 决策矩阵 ─────────────────────────────────────────────
ok, d = M.activation_verdict("0.3.9", None)
check("A1 落盘已新 → 直接判活", ok and "落盘" in d, d)

ok, d = M.activation_verdict("0.2.0", None)
check("A2 落盘旧+游戏未运行 → FAIL 且不启动游戏", (not ok) and "待下次登录" in d, d)

ok, d = M.activation_verdict("0.2.0", {"running": False, "error": "游戏未运行"})
check("A3 落盘旧+running=False → 同 A2", (not ok) and "待下次登录" in d, d)

ok, d = M.activation_verdict("0.2.0", {"running": True, "version": "0.3.9"})
check("A4 落盘旧+活体新 → 判活并提示落盘时序", ok and "活体" in d and "落盘" in d, d)

ok, d = M.activation_verdict("0.2.0", {"running": True, "version": "0.2.0"})
check("A5 落盘旧+活体旧 → FAIL 指向 /rl", (not ok) and "0.2.0" in d and "/rl" in d, d)

ok, d = M.activation_verdict(None, {"running": True, "version": "0.3.9"})
check("A6 无扫描记录+活体新 → 判活", ok, d)


# ── B/C. 仿真内存读 ─────────────────────────────────────────
class FakeGr:
    """最小内存仿真：addr+offset → 单字节 映射。"""

    def __init__(self):
        self.mem = {}
        self.L = 0x10

    def put(self, addr: int, data: bytes):
        for i, b in enumerate(data):
            self.mem[addr + i] = bytes([b])

    def q(self, addr, off=0):
        raw = b"".join(self.mem.get(addr + off + i, b"\x00") for i in range(8))
        return struct.unpack("<Q", raw)[0]

    def b1(self, addr, off=0):
        return self.mem.get(addr + off, b"\x00")[0]

    def rd(self, addr, n):
        out = b""
        for i in range(n):
            out += self.mem.get(addr + i, b"\x00")
        return out

    def node_size(self, tbl):
        return 1  # 单槽表，够用

    def read(self, name):
        return self._root.get(name, (None, 0))


import struct  # noqa: E402

DB, LS, VS = 0x100000000, 0x200000000, 0x300000000


def build_fake(version=b"0.3.9", root_has=True, last_scan_table=True):
    gr = FakeGr()
    # version 字符串：len@+0x18, data@+0x20
    gr.put(VS + 0x18, struct.pack("<Q", len(version)))
    gr.put(VS + 0x20, version + b"\x00")
    # lastScan 表：node@+0x28，1 槽，key='version'，value=string(VS)
    node = LS + 0x100
    gr.put(LS + 0x28, struct.pack("<Q", node))
    kptr = LS + 0x200
    gr.put(kptr + 0x10, bytes([4]))                       # key tt=string
    gr.put(kptr + 0x20, b"version\x00")
    gr.put(node + 0, struct.pack("<Q", VS))               # value ptr
    gr.put(node + 8, bytes([4]))                          # value tt=string
    gr.put(node + 24, struct.pack("<Q", kptr))            # key ptr
    # AHDriverDB 表：node@+0x28，1 槽，key='lastScan'，value=table(LS)
    dnode = DB + 0x100
    gr.put(DB + 0x28, struct.pack("<Q", dnode))
    dk = DB + 0x200
    gr.put(dk + 0x10, bytes([4]))
    gr.put(dk + 0x20, b"lastScan\x00")
    gr.put(dnode + 0, struct.pack("<Q", LS))
    gr.put(dnode + 8, bytes([5]))
    gr.put(dnode + 24, struct.pack("<Q", dk))
    gr._root = {"AHDriverDB": (5, DB)} if root_has else {}
    if not last_scan_table:
        gr._root = {"AHDriverDB": (5, DB)}
        # 把 lastScan 槽改成 number 值，模拟字段缺失
        gr.put(dnode + 8, bytes([3]))
        gr.put(dnode + 0, struct.pack("<d", 1.0))
    return gr


gr = build_fake()
f = M._find_field(gr, DB, "lastScan")
check("B1 顶层找到 lastScan 表", bool(f) and f[0] == 5 and f[1] == LS)
v = M._find_field(gr, LS, "version")
check("B2 嵌套找到 version 字符串", bool(v) and v[0] == 4 and v[1] == VS)
check("B3 字符串读回 = 0.3.9", M._read_string(gr, VS) == "0.3.9")


def fake_live(gr):
    """把 live_scan_version 的读取段换成 FakeGr。"""
    if not gr.L:
        return {"running": False, "pid": 1, "version": None, "error": "L 未定位"}
    tt, tbl = gr.read("AHDriverDB")
    out = {"running": True, "pid": 1, "version": None, "error": None}
    if tt != 5:
        out["error"] = "AHDriverDB 不存在"
        out["running"] = False
        return out
    f = M._find_field(gr, tbl, "lastScan")
    if not f or f[0] != 5:
        out["error"] = "lastScan 不存在"
        return out
    v = M._find_field(gr, f[1], "version")
    if not v or v[0] != 4:
        out["error"] = "lastScan.version 不存在"
        return out
    out["version"] = M._read_string(gr, v[1])
    return out


check("C1 正常链路 version=0.3.9", fake_live(build_fake())["version"] == "0.3.9")
check("C2 lastScan 缺失 → error 兜底", fake_live(build_fake(last_scan_table=False))["error"] is not None)
ok, d = M.activation_verdict("0.2.0", fake_live(build_fake(version=b"0.3.9")))
check("C3 FakeGr 链路 → 判活", ok, d)


def test_not_running(monkeypatch_pid):
    old = M.find_wow_pid
    M.find_wow_pid = monkeypatch_pid
    try:
        return M.live_scan_version()
    finally:
        M.find_wow_pid = old


r = test_not_running(lambda: None)
check("D1 找不到游戏窗口 → running=False 不抛", r == {"running": False, "pid": None, "version": None, "error": None})
r = test_not_running(lambda: 0)
check("D2 pid=0 → running=False", not r["running"])

print()
if FAILS:
    print(f"FAIL {len(FAILS)}: {FAILS}")
    sys.exit(1)
print(f"ALL {12} PASS")
