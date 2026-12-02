# -*- coding: utf-8 -*-
"""ahd_probe_reader 判定逻辑测试（构造临时 SV 文件，不读真游戏数据）。"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("apr", HERE / "ahd_probe_reader.py")
apr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apr)

import ahd_reader  # noqa: E402


def run_with(db_text, tmp):
    tmp.write_text(db_text, encoding="utf-8")
    orig = ahd_reader.read_report
    ahd_reader.read_report = lambda *a, **k: __import__("ahd_reader").parse_lua_table(
        db_text.split("AHDriverDB = ", 1)[1])
    try:
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = apr.main([])
        return rc, buf.getvalue()
    finally:
        ahd_reader.read_report = orig


# ── 1：未激活（无 lastScan）→ 2 ─────────────────────────────────────────────
rc, out = run_with("AHDriverDB = {\n}", HERE / "_tmp_sv1.lua")
assert rc == 2 and "未激活" in out, (rc, out)
print("[1] 无 lastScan → VERDICT_INACTIVE OK")

# ── 2：0.2.0 旧落盘 → 2 + 提示 ─────────────────────────────────────────────
rc, out = run_with(
    'AHDriverDB = {\n["lastScan"] = {\n["version"] = "0.2.0",\n["at"] = 1796079064,\n},\n}',
    HERE / "_tmp_sv2.lua")
assert rc == 2 and "0.2.0" in out, (rc, out)
print("[2] 0.2.0 旧落盘 → INACTIVE + 提示 OK")

# ── 3：bid_error → VERDICT_ERROR ───────────────────────────────────────────
rc, out = run_with(
    'AHDriverDB = {\n["lastScan"] = {\n["version"] = "0.3.0",\n["at"] = 1796079064,\n'
    '["seq"] = 1,\n["parsedCount"] = 100,\n["dealCount"] = 1,\n},\n'
    '["buyProbe"] = {\n["done"] = true,\n["steps"] = {\n'
    '{ at = 1796079064, step = "start", itemID = 16735 },\n'
    '{ at = 1796079065, step = "bid_error", detail = "ADDON_ACTION_FORBIDDEN" },\n},\n},\n}',
    HERE / "_tmp_sv3.lua")
assert rc == 1 and "bid_error" in out and "ADDON_ACTION_FORBIDDEN" in out, (rc, out)
print("[3] bid_error → VERDICT_ERROR OK")

# ── 4：bid_confirmed → VERDICT_OK + 卖出等待提示 ───────────────────────────
rc, out = run_with(
    'AHDriverDB = {\n["lastScan"] = {\n["version"] = "0.3.0",\n["at"] = 1796079064,\n'
    '["seq"] = 1,\n},\n["buyProbe"] = {\n["done"] = true,\n["steps"] = {\n'
    '{ at = 1796079065, step = "bid_confirmed", itemID = 16735, amount = 25000 },\n},\n},\n'
    '["purchases"] = { { seq = 1, at = 1796079066, itemID = 16735, '
    'channel = "item", unit = 25000, qty = 1 } },\n}',
    HERE / "_tmp_sv4.lua")
assert rc == 0 and "买入通道打通" in out and "等待邮件进包" in out, (rc, out)
assert "seq=1" in out and "16735" in out, out   # purchases 数组被逐笔打印
print("[4] bid_confirmed → OK + purchases 打印 + 卖出等待提示 OK")

print("\nALL 4 PASS")
