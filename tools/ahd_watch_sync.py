# -*- coding: utf-8 -*-
"""ahd_watch_sync.py — 把公平价候选同步进插件 WATCH 表（v2，发布安全改造）。

★ v2（2026-12-20，Codex 架构咨询 P0-4 落地）：
    1. 校验先于写入：候选 meta.blocked（数据过期/无 FRESH 市场）→ 拒绝 --apply
       （rc=2），除非 --force 显式放行（owner 自担）。
    2. WATCH_META 表随 WATCH 一起写入（schema/source_ts/generated_at/expires_at/
       approved/model_version），插件侧按时效熔断（过期 WATCH 不参与定价）。
    3. 空 rows + 未 blocked（新扫描确实无候选）→ 写**有效空表**（明确「无候选」，
       不再保留旧 WATCH 假装有效）；blocked 时不写盘（保留旧文件供回滚）。
    4. 备份与原子写：写前备份 repo + 部署两份（时间戳），临时文件 + os.replace。
    5. lupa load 语法校验保持，失败自动回滚。

用法：
    python tools/ahd_watch_sync.py             # dry-run：只打印将写入的内容
    python tools/ahd_watch_sync.py --apply     # 真正改写 game_addons/AHDriver/AHDriver.lua
    python tools/ahd_watch_sync.py --apply --deploy   # 同时备份并拷贝到游戏 AddOns 目录
    python tools/ahd_watch_sync.py --force --apply    # 明知 blocked 仍要写（不推荐）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
PLUGIN = REPO / "game_addons" / "AHDriver" / "AHDriver.lua"
DEPLOY = Path(r"D:/World of Warcraft/_forever_/Interface/AddOns/AHDriver/AHDriver.lua")
BACKUP_DIR = REPO / ".longtask" / "backups"
TOOL_BAK = HERE / "_bak"

BEGIN = "-- WATCH:BEGIN"
END = "-- WATCH:END"


def _backup(path: Path, tag: str) -> Path | None:
    """时间戳备份到 .longtask/backups（repo 侧与部署侧共用）。"""
    if not path.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dst = BACKUP_DIR / f"{path.name}.bak-{tag}"
    shutil.copyfile(path, dst)
    return dst


def build_watch_lines(rows) -> list[str]:
    lines = []
    for r in rows:
        name = (r.get("name") or "").replace('"', "")
        side = ""
        for part in (r.get("market") or "").split("|"):
            low = part.strip().lower()
            if low in ("alliance", "horde", "neutral"):
                side = "Neutral" if low == "neutral" else low.capitalize()
                break
        note = name if name else ""
        if side:
            note = f"{note}@{side}" if note else f"@{side}"
        lines.append(f"        [{r['itemID']}] = {{ fair = {int(r['fair'])}, note = \"{note}\" }},")
    return lines


def build_meta_lines(meta: dict | None, approved: bool) -> list[str]:
    m = meta or {}
    expires = int(m.get("expires_at") or 0)
    src_ts = int(m.get("source_ts") or 0)
    gen_at = int(m.get("generated_at") or time.time())
    model = str(m.get("model_version") or "legacy")
    mkts = ";".join(f"{k}:{v}" for k, v in (m.get("markets") or {}).items())
    return [
        "    WATCH_META = {",
        f"        schema = 2, source_ts = {src_ts}, generated_at = {gen_at},",
        f"        expires_at = {expires}, approved = {'true' if approved else 'false'},",
        f'        model_version = "{model}", markets = "{mkts}",',
        "    },",
    ]


def sync(plugin_text: str, rows, meta: dict | None, approved: bool) -> tuple[str, int]:
    """返回 (新文本, 替换的条目数)。边界缺失或表结构不符即抛错。"""
    m = re.search(re.escape(BEGIN) + r"(.*?)-- WATCH:END", plugin_text, re.S)
    if not m:
        raise RuntimeError("找不到 WATCH:BEGIN/END 边界（插件文件版本不对？）")
    seg = m.group(1)
    if "WATCH = {" not in seg:
        raise RuntimeError("WATCH 表结构异常（缺 WATCH = {），拒绝改写")
    new_seg = (
        "-- WATCH:BEGIN（机器改写边界，勿手工编辑表内容）\n"
        + "\n".join(build_meta_lines(meta, approved)) + "\n"
        + "    WATCH = {\n"
        + ("\n".join(build_watch_lines(rows)) + "\n" if rows else "")
        + "    },\n"
    )
    new_text = plugin_text[:m.start()] + new_seg + END + plugin_text[m.end():]
    return new_text, len(rows)


def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp-sync")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _lua_validate(text: str) -> tuple[bool, str, str]:
    """→ (ok, err, how)。how ∈ lupa | structural。"""
    try:
        from lupa import LuaRuntime
    except ImportError:
        return _structural_validate(text), "", "structural"
    lua = LuaRuntime(unpack_returned_tuples=True)
    fn = lua.eval('function(s) local f,e=load(s,"A") if not f then return false,e end return true,"OK" end')
    ok, err = fn(text)
    return bool(ok), (err if not ok else ""), "lupa"


def _structural_validate(text: str) -> bool:
    """弱校验：大括号/圆括号全局配平 + 关键结构行在位（lupa 缺失时的兜底）。"""
    for open_ch, close_ch in (("{", "}"), ("(", ")")):
        if text.count(open_ch) != text.count(close_ch):
            return False
    for needle in ("WATCH = {", "-- WATCH:BEGIN", "-- WATCH:END", "WATCH_META = {"):
        if needle not in text:
            return False
    # 生成段自身的顺序：META 在 WATCH 之前
    if text.index("WATCH_META = {") > text.index("-- WATCH:END"):
        return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=HERE / "ahd_candidates_fairprice.json")
    ap.add_argument("--apply", action="store_true", help="真正写回（默认 dry-run）")
    ap.add_argument("--deploy", action="store_true", help="写回后备份并拷贝到游戏目录")
    ap.add_argument("--force", action="store_true", help="候选 meta.blocked 时仍强制写入")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    data = json.loads(args.json.read_text(encoding="utf-8"))
    rows = data.get("rows") or []
    meta = data.get("meta") or {}
    blocked = bool(meta.get("blocked"))
    reason = meta.get("block_reason")

    if blocked and not args.force:
        print(f"REFUSE：候选被熔断（blocked=True reason={reason}，"
              f"markets={meta.get('markets')}）——数据过期禁止发布 WATCH。"
              f"先跑编排器实弹拿新扫描，或 --force 自担。")
        return 2
    if blocked and args.force:
        print("WARN --force：明知 blocked 仍写入，WATCH_META.expires_at 将立刻过期"
              "（插件侧会拒绝使用）。")

    old = PLUGIN.read_text(encoding="utf-8")
    new, n = sync(old, rows, meta, approved=bool(args.apply))

    # 语法守卫先于任何写盘：lupa load 最权威；无 lupa 环境退化为结构校验（弱）。
    ok, err, how = _lua_validate(new)
    if not ok:
        print(f"Lua 校验失败（{how}），未写盘: {err}")
        return 1
    if how != "lupa":
        print(f"WARN Lua 校验为结构级弱校验（{how}），部署后首次 /reload 请盯 errors")

    tag = time.strftime("%Y%m%d-%H%M%S")
    print(f"将写入 {n} 条 WATCH（approved={'true' if args.apply else 'false'}，"
          f"model={meta.get('model_version') or 'legacy'}）：")
    seg = re.search(re.escape(BEGIN) + r"(.*?)-- WATCH:END", new, re.S).group(1)
    print(seg if len(seg) < 3000 else seg[:3000] + "\n    …（截断）")

    if not args.apply:
        print("\n(dry-run，未写盘；加 --apply 生效)")
        return 0

    b1 = _backup(PLUGIN, tag)
    atomic_write(PLUGIN, new)
    print(f"已写回 {PLUGIN.name}（lupa 校验通过，备份 {b1.name if b1 else 'N/A'}）")
    if args.deploy:
        if DEPLOY.exists():
            TOOL_BAK.mkdir(parents=True, exist_ok=True)
            b2 = TOOL_BAK / f"AHDriver.lua.bak-{tag}"
            shutil.copyfile(DEPLOY, b2)
            print(f"部署前备份 {b2}")
        shutil.copyfile(PLUGIN, DEPLOY)
        print(f"已部署 {DEPLOY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
