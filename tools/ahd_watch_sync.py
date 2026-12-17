# -*- coding: utf-8 -*-
"""ahd_watch_sync.py — 把复筛结果（tools/ahd_candidates.json）同步进插件 WATCH 表。

用途：每次游戏内新扫描后，跑 ahd_rescreen.py --json tools/ahd_candidates.json，
再跑本工具刷新 AHDriver.lua 的 WATCH 表（装备通道卖出定价的公平价来源）。
离线可做，不碰游戏。

用法：
    python tools/ahd_watch_sync.py             # dry-run：只打印将写入的内容
    python tools/ahd_watch_sync.py --apply     # 真正改写 game_addons/AHDriver/AHDriver.lua
    python tools/ahd_watch_sync.py --apply --deploy   # 同时拷贝到游戏 AddOns 目录

安全：只替换 -- WATCH:BEGIN 与 -- WATCH:END 之间、WATCH 表的字段行；
     表结构行（WATCH = { / },）与边界注释永不触碰；改写后跑 lupa load 校验。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
PLUGIN = REPO / "game_addons" / "AHDriver" / "AHDriver.lua"
DEPLOY = Path(r"D:/World of Warcraft/_forever_/Interface/AddOns/AHDriver/AHDriver.lua")

BEGIN = "-- WATCH:BEGIN"
END = "-- WATCH:END"


def build_watch_lines(rows) -> list[str]:
    lines = []
    for r in rows:
        name = (r.get("name") or "").replace('"', "")
        note = name if name else ""
        lines.append(f"        [{r['itemID']}] = {{ fair = {int(r['fair'])}, note = \"{note}\" }},")
    lines.append("    },")
    return lines


def sync(plugin_text: str, rows) -> tuple[str, int]:
    """返回 (新文本, 替换的条目数)。边界缺失或表结构不符即抛错。"""
    m = re.search(re.escape(BEGIN) + r"(.*?)-- WATCH:END", plugin_text, re.S)
    if not m:
        raise RuntimeError("找不到 WATCH:BEGIN/END 边界（插件文件版本不对？）")
    seg = m.group(1)
    if "WATCH = {" not in seg:
        raise RuntimeError("WATCH 表结构异常（缺 WATCH = {），拒绝改写")
    # 保留边界内 WATCH = { 之前的注释头；表体（含结尾 },）整体重建
    head = seg[:seg.index("WATCH = {") + len("WATCH = {")]
    new_seg = head + "\n" + "\n".join(build_watch_lines(rows)) + "\n    "
    new_text = plugin_text[:m.start()] + BEGIN + new_seg + END + plugin_text[m.end():]
    return new_text, len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=HERE / "ahd_candidates.json")
    ap.add_argument("--apply", action="store_true", help="真正写回（默认 dry-run）")
    ap.add_argument("--deploy", action="store_true", help="写回后拷贝到游戏目录")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data = json.loads(args.json.read_text(encoding="utf-8"))
    rows = data.get("rows") or []
    if not rows:
        print("候选为空：不刷新 WATCH（保留现状）")
        return 0

    old = PLUGIN.read_text(encoding="utf-8")
    new, n = sync(old, rows)
    watch_block = re.search(re.escape(BEGIN) + r"(.*?)-- WATCH:END", new, re.S).group(1)
    print(f"将写入 {n} 条 WATCH：")
    print(watch_block)

    if not args.apply:
        print("\n(dry-run，未写盘；加 --apply 生效)")
        return 0

    PLUGIN.write_text(new, encoding="utf-8")
    # 语法守卫：lupa load
    from lupa import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)
    fn = lua.eval('function(s) local f,e=load(s,"A") if not f then return false,e end return true,"OK" end')
    ok, err = fn(new)
    if not ok:
        PLUGIN.write_text(old, encoding="utf-8")   # 回滚
        print(f"lupa 校验失败，已回滚: {err}")
        return 1
    print(f"已写回 {PLUGIN.name}（lupa 校验通过）")
    if args.deploy:
        shutil.copyfile(PLUGIN, DEPLOY)
        print(f"已部署 {DEPLOY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
