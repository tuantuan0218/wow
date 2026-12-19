# -*- coding: utf-8 -*-
"""ah_price_archive_selftest.py — ah_price_archive.py 健壮化自测（T1）。

合成 GUGU.lua 片段（不依赖真实 74.6MB 源），覆盖：
  1. 基线解析：正常 scan → jsonl 行数与内容正确
  2. 幂等：--all 复跑行数不变
  3. 占用容错：模拟文件被独占（PermissionError）→ 本轮跳过 rc=0
  4. 坏行/缺字段容错：缺 data、坏 ts、坏 lots、浮点 ts
  5. market 特殊字符（引号/反斜杠/竖线）→ jsonl 转义正确、round-trip 幂等键一致
  6. watch 模式：游戏退出即停（wow_running 打桩 False），一轮等价 --all，poll 日志落盘

验收：python tools/ah_price_archive_selftest.py → rc=0
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import ah_price_archive as arch  # noqa: E402

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    tag = "PASS" if cond else "FAIL"
    print(f"[{tag}] {name}" + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def make_scan(ts, market: str, lots: str) -> str:
    return (
        "{\n"
        f'  ["timestamp"] = {ts},\n'
        '  ["receivedAt"] = 1700000000,\n'
        f'  ["market"] = "{market}",\n'
        '  ["listingCount"] = 100,\n'
        '  ["full"] = true,\n'
        f'  ["data"] = "{lots}",\n'
        "},\n"
    )


def write_gugu(path: Path, scans: list[str]) -> None:
    body = "".join(scans)
    path.write_text(
        'AuctionArbitrageDB = {\n'
        '  ["version"] = 42,\n'
        '  ["scans"] = {\n'
        + body +
        '},\n'
        '}\n',
        encoding="utf-8",
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "GUGU.lua"
        out = td / "hist.jsonl"

        lots = "3617:1:9900:0:1;190:2:450:0:1;bad;;7:3:0:0:1;x:y"
        write_gugu(src, [
            make_scan(1700000100, "CN5 Realm 1 PvP|Alliance|cn", lots),
            # 缺 data → aggregate None（注意数组中间元素需带逗号，否则状态机按收口处理）
            '{\n  ["timestamp"] = 1700000200,\n  ["market"] = "|Neutral|cn",\n},\n',
            # 坏 ts（非数字）→ aggregate None
            make_scan("badts", "|Alliance|cn", lots),
            # 浮点 ts → 截断
            make_scan("1700000400.75", "|Alliance|cn", lots),
            # market 带特殊字符（Lua 串内反斜杠转义引号 + 竖线）
            make_scan(1700000500, 'CN5 R\\"ealm \\"2\\"|Alliance|cn', lots),
        ])

        def lines_of(p: Path) -> list[str]:
            return [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

        # ── 1. 基线：--all 全量归档 ──
        rc = arch.main(["--src", str(src), "--out", str(out), "--all"])
        lines = lines_of(out)
        check("1 基线 rc=0", rc == 0)
        check("1 基线写 3 行（5 scan 中 2 个坏 ts/data 被跳）", len(lines) == 3, f"got {len(lines)}")

        # ── 2. 幂等复跑 ──
        rc2 = arch.main(["--src", str(src), "--out", str(out), "--all"])
        check("2 幂等复跑 rc=0 且行数不变", rc2 == 0 and len(lines_of(out)) == len(lines))

        # ── 3. 占用容错：模拟 PermissionError ──
        orig = arch.iter_scan_blocks
        def blocked(p):
            raise PermissionError(13, "模拟游戏进程占用")
        arch.iter_scan_blocks = blocked
        try:
            rc3 = arch.main(["--src", str(src), "--out", str(out), "--all"])
        finally:
            arch.iter_scan_blocks = orig
        # 单次 --all 源读取失败 → rc=1 报错给调用方（不崩溃）；
        # watch 轮内则静默跳过 rc=0（test 6 已覆盖）
        check("3 占用容错 rc=1 报错不崩溃", rc3 == 1)
        check("3 占用容错行数不变", len(lines_of(out)) == len(lines))

        # ── 4. 坏行容错细节 ──
        rec0 = json.loads(lines[0])
        check("4 坏 lots 丢弃、好 lots 保留",
              rec0["items"].get("3617", {}).get("n") == 1
              and rec0["items"].get("190", {}).get("n") == 1
              and "7" not in rec0["items"], json.dumps(rec0["items"])[:200])
        tss = {json.loads(l)["ts"] for l in lines}
        check("4 浮点 ts 截断入库、坏 ts 跳过", 1700000400 in tss and 1700000100 in tss, str(tss))

        # ── 5. market 特殊字符 round-trip ──
        rec5 = [json.loads(l) for l in lines if json.loads(l)["ts"] == 1700000500]
        check("5 特殊字符 market 已入库", len(rec5) == 1)
        if rec5:
            m = rec5[0]["market"]
            check("5 反斜杠+引号保留（json 转义正确）",
                  m == 'CN5 R\\"ealm \\"2\\"|Alliance|cn', repr(m))
        rc5 = arch.main(["--src", str(src), "--out", str(out), "--all"])
        check("5 特殊字符 market 幂等键 round-trip 一致",
              rc5 == 0 and len(lines_of(out)) == len(lines))

        # ── 6. watch 模式：游戏退出即停 ──
        out6 = td / "hist6.jsonl"
        args6 = argparse.Namespace(
            src=src, out=out6, all=False, once=False, json=False,
            watch=True, interval=30,
        )
        orig_wr = arch.wow_running
        arch.wow_running = lambda: False  # 立即判定游戏退出 → 一轮即停
        try:
            rcw = arch.watch_forever(args6)
        finally:
            arch.wow_running = orig_wr
        check("6 watch 游戏退出即停 rc=0", rcw == 0)
        l6 = lines_of(out6)
        check("6 watch 一轮写 3 行（等价 --all）", len(l6) == 3, f"got {len(l6)}")
        log_txt = arch.POLL_LOG.read_text(encoding="utf-8") if arch.POLL_LOG.exists() else ""
        check("6 poll 日志含 WATCH_START/STOP",
              "WATCH_START" in log_txt and "WATCH_STOP game exited" in log_txt)
        # watch 轮内占用容错：读失败不崩、返回 0
        arch.iter_scan_blocks = blocked
        try:
            rcw2 = arch.watch_forever(args6)
        finally:
            arch.iter_scan_blocks = orig
            arch.wow_running = orig_wr
        check("6 watch 轮内 READ_FAIL 不崩溃 rc=0", rcw2 == 0)

    print()
    if FAILS:
        print(f"SELFTEST FAILED: {len(FAILS)} 项 → {FAILS}")
        return 1
    print("SELFTEST ALL GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
