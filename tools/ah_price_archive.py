# -*- coding: utf-8 -*-
"""ah_price_archive.py — 构建拍卖行价格史（GUGU scans 源 / AHDriver itemStats 源）。

★列 3 语义 caveat（2026-12-20 T2 实锤，历史行全局适用）：
    GUGU scan.data 列 3 是**整堆 buyout**（GUGU G.CacheScan: unit=b/q；readListing
    写入的是 GetReplicateItemInfo 原始 buyout），不是单件价。2026-12-20 之前归档的
    ah_price_history.jsonl 历史行按「单件价」聚合 → stack>1 挂单的 unit/p25/med
    **系统性偏大 stack 倍**。stack=1 的装备候选不受影响（WATCH 首单结论不翻）。
    本版已修正：gugu 源聚合前按 b/q 折算单件价；ahdriver 源（v0.4.1+）本来就
    存单件价。历史数据行不改（幂等键是 ts|market，改行会破坏去重），消费方
    （ah_fairprice 等）对 stack>1 占比高的商品类历史值需打折使用。

源 1（默认，--src gugu）：GUGU.lua 的 AuctionArbitrageDB.scans
源结构（2026-12-19 实勘，74.6MB）：
    AuctionArbitrageDB = { ..., ["scans"] = { { ...scan 元素... }, ... } }
    scan 元素为扁平表，关键字段：
      ["timestamp"]  = unix 秒（解析完成时刻；与 parseCompletedAt 相同）
      ["receivedAt"] = unix 秒（收到原始数据时刻）
      ["market"]     = "CN5 Realm 1 PvP|Alliance|cn" / "|Alliance|cn" / "|Neutral|cn"（含中立市场）
      ["listingCount"] / ["full"] / ["addonVersion"] / ["build"] 等
      ["data"]       = 单行巨串，挂单以 ';' 分隔，每条 "itemID:stack:buyout:0:1"
                       （buyout = 整堆买价，铜；单件价 = buyout/stack）

源 2（--src ahdriver）：AHDriver.lua（v0.4.1+ AH-B1）的 AHDriverDB.itemStats
    AHDriverDB = { ..., ["itemStats"] = { [market_key] = { gens = { {ts=, reason=,
        items={ ["itemID"] = {n,low,p25,med,p75,max} } }, ... } } } }
    预聚合单件价（buyout/stack），环形保留最近 8 代；聚合在游戏内完成，
    无需解析 61 万原始挂单。★GUGU 升级陷阱（只记档不动手）：GUGU 0.3.73+ 的
    getDb() **加载即压缩** AuctionArbitrageDB.scans 旧记录——补归档（--src gugu --all）
    必须在 GUGU 升级部署**之前**做，赶在「首次成功保存」之前也来不及。

输出：tools/ah_price_history.jsonl，每行
    {"ts": int, "market": str, "src": "gugu"|"ahdriver",
     "items": {itemID: {"n","low","p25","med","p75","max"}}}
幂等：jsonl 中已存在的 (ts, market, src) 跳过（同 ts 不同市场/源仍写入）。

解析方式：行级流式状态机（不整文件入 Lua 解析器），内存 ~O(单 scan 聚合)。
用法：
    python tools/ah_price_archive.py            # 读最新 scan 并追加 jsonl
    python tools/ah_price_archive.py --all      # 全部 scan 逐个追加（幂等）
    python tools/ah_price_archive.py --json     # 打印本次聚合结果摘要
    python tools/ah_price_archive.py --src ahdriver [--all]
        # 读 AHDriverDB.itemStats（AHDriver v0.4.1+），预聚合，环形 8 代全量归档
    python tools/ah_price_archive.py --watch-forever [--interval 300]
        # 前台轮询（Sleep 循环，非后台服务）：每 interval 秒一轮全量幂等归档
        # （等价 --all：两次轮询间攒下的多个 scan 不丢；聚合前先查幂等键，
        # 已归档的 scan 不做 data 解析，稳态开销≈流式读文件）。
        # 日志落 .longtask/tmp/ah_archive_poll.log；Wow.exe 进程消失即自动退出。
        # 注意：--watch-forever 需游戏开着才有新数据（GUGU 只在游戏内扫描，
        # 游戏退出即停——本来就是正确行为，不会空转）。
    python tools/ah_price_archive_selftest.py   # 合成数据自测（不依赖真实 GUGU.lua）
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
GUGU_SV = Path(r"D:/World of Warcraft/_forever_/WTF/Account/155878451#2/SavedVariables/GUGU.lua")
AHDRIVER_SV = Path(r"D:/World of Warcraft/_forever_/WTF/Account/155878451#2/SavedVariables/AHDriver.lua")
OUT = HERE / "ah_price_history.jsonl"
POLL_LOG = HERE.parent / ".longtask" / "tmp" / "ah_archive_poll.log"

SCAN_KEYS = {"timestamp", "receivedAt", "market", "data", "listingCount", "full"}


def open_shared(path: Path, retries: int = 4, delay: float = 0.5):
    """Windows 容错打开：游戏进程写 SavedVariables / AV 扫盘瞬间会短暂独占，
    用 FILE_SHARE_READ|WRITE|DELETE 语义的 os.open 重试若干次。
    全部失败抛最后一次异常（调用方记日志后本轮放弃，不算致命）。"""
    last_exc: Exception | None = None
    for _ in range(retries):
        try:
            return open(path, "r", encoding="utf-8", errors="replace", opener=_shared_opener)
        except (PermissionError, FileNotFoundError, OSError) as e:
            last_exc = e
            time.sleep(delay)
    raise last_exc  # type: ignore[misc]


def _shared_opener(path, flags):
    # os.O_BINARY：Windows 上避免文本模式换行转换叠加
    return os.open(path, flags | getattr(os, "O_BINARY", 0) | os.O_NOINHERIT)


def iter_scan_blocks(path: Path):
    """流式产出 scans[] 里的每个 scan 元素（dict，仅保留 SCAN_KEYS）。
    状态机：进入 ["scans"] = { 后，行 '{' 开元素、'}' 关元素，'}' 单独成行且不在元素内 = scans 收口。
    """
    in_scans = False
    in_elem = False
    depth = 0  # 元素内嵌套深度（防万一出现嵌套表；正常为 0）
    cur: dict[str, str] = {}

    with open_shared(path) as f:
        for line in f:
            s = line.strip()
            if not in_scans:
                if s.startswith('["scans"]'):
                    in_scans = True
                continue
            if not in_elem:
                if s == "{":
                    in_elem = True
                    depth = 0
                    cur = {}
                elif s.startswith("}"):        # scans 收口
                    break
                continue
            # 元素内
            if depth == 0:
                if s == "},":                  # 元素结束（数组元素带逗号）
                    yield cur
                    in_elem = False
                    cur = {}
                    continue
                if s.startswith("}"):          # 最后一个元素（无逗号）
                    yield cur
                    break
                # 键行：["k"] = value,
                m = s.split("] = ", 1)
                if m and m[0].startswith('["'):
                    key = m[0][2:].rstrip('"')
                    val = m[1].rstrip(",").rstrip() if len(m) > 1 else ""
                    if key in SCAN_KEYS:
                        cur[key] = val
            elif s.startswith("}"):
                depth -= 1
            elif s.endswith("{"):
                depth += 1


def parse_data(data: str) -> dict[int, list[int]]:
    """'iid:stack:buyout:0:1;...' → {itemID: [unit,...]}。

    ★列 3 语义修正（T2 实锤）：列 3 是**整堆 buyout**（GUGU G.CacheScan: unit=b/q），
    单件价 = buyout/stack（stack<=0 防御性丢弃整条）。unit<=0 丢弃。"""
    out: dict[int, list[int]] = {}
    for lot in data.split(";"):
        f = lot.split(":")
        if len(f) < 3:
            continue
        try:
            iid = int(f[0])
            stack = int(f[1])
            buyout = int(f[2])
        except ValueError:
            continue
        if buyout > 0 and stack > 0:
            out.setdefault(iid, []).append(buyout // stack)
    return out


def _parse_ts(raw: str) -> int | None:
    """时间戳容错：整数字符串直取；浮点字符串截断；其余 None。"""
    raw = (raw or "").strip().strip('"')
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        try:
            return int(float(raw))
        except ValueError:
            return None


def aggregate(scan: dict) -> dict | None:
    """单 scan → jsonl 行 dict；缺关键字段返回 None。单价=buyout/stack（列 3 修正后）。"""
    ts = _parse_ts(scan.get("timestamp") or scan.get("receivedAt") or "")
    if ts is None:
        return None
    market = (scan.get("market") or "").strip('"')
    data = scan.get("data", "").strip('"')
    if not data:
        return None
    units = parse_data(data)
    items = {}
    for iid, us in units.items():
        us.sort()
        n = len(us)
        items[str(iid)] = {
            "n": n,
            "low": us[0],
            "p25": us[max(0, int(round(0.25 * (n - 1))))],
            "med": us[n // 2] if n % 2 else (us[n // 2 - 1] + us[n // 2]) // 2,
            "p75": us[min(n - 1, int(round(0.75 * (n - 1))))],
            "max": us[-1],
        }
    return {"ts": ts, "market": market, "src": "gugu", "items": items}


def iter_itemstats_gens(path: Path):
    """AHDriverDB.itemStats → 逐代产出 scan 形状的 dict（ts/market/src/items）。

    源结构（AHDriver v0.4.1+）：
        AHDriverDB = { ..., ["itemStats"] = { ["realm|side|map"] =
            { ["gens"] = { { ["ts"]=, ["reason"]=, ["items"] = { ["iid"] = {n,low,...} } }, ... } } } }
    行级流式状态机（与 iter_scan_blocks 同风格）：进入 ["itemStats"] 后按
    ["gens"] 数组元素切块。不整文件入内存。"""
    in_stats = False
    in_gens = False
    in_gen = False
    cur: dict[str, str] = {}
    market = ""

    with open_shared(path) as f:
        for line in f:
            s = line.strip()
            if not in_stats:
                if s.startswith('["itemStats"]'):
                    in_stats = True
                continue
            if not in_gens:
                if s.startswith('["gens"]'):
                    in_gens = True
                elif s.startswith("}"):        # itemStats 收口（或全表收口）
                    break
                continue
            if not in_gen:
                if s == "{":
                    in_gen = True
                    cur = {}
                elif s.startswith("}"):        # gens 收口
                    break
                continue
            if s.startswith('["ts"] ='):
                cur["ts"] = s.split("] = ", 1)[1].rstrip(",").strip()
            elif s.startswith('["reason"] ='):
                cur["reason"] = s.split("] = ", 1)[1].rstrip(",").strip()
            elif s.startswith('["items"] ='):
                # items 单行巨串（Lua SV 序列化风格）：{["123"]={...},...} → JSON dict
                raw = s.split("] = ", 1)[1].rstrip(",").strip()
                cur["items"] = raw
            elif s.startswith("}"):            # 元素结束（带/不带逗号）
                in_gen = False
                if cur.get("items") and cur.get("ts"):
                    yield {"ts": _parse_ts(cur["ts"]),
                           "market": market,
                           "src": "ahdriver",
                           "items_json": cur["items"]}
                cur = {}
                continue
            elif s.startswith('["') and not cur.get("_market_set"):
                # gens 前的顶层键 = market_key（形如 ["realm|side|map"] = {）
                if not in_gens or market == "":
                    pass
            elif s.endswith("{") and not in_gens:
                market = s.split("] = ", 1)[0][2:-1] if s.startswith('["') else market


def aggregate_itemstats(rec: dict) -> dict | None:
    """iter_itemstats_gens 的产出 → jsonl 行 dict；items 解析失败返回 None。"""
    ts = rec.get("ts")
    if not ts:
        return None
    raw = rec.get("items_json", "")
    if not raw:
        return None
    try:
        items = json.loads(_lua_items_to_json(raw))
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(items, dict) or not items:
        return None
    return {"ts": ts, "market": rec.get("market") or "", "src": "ahdriver", "items": items}


def _lua_items_to_json(raw: str) -> str:
    """Lua 表文本 {["iid"]={["n"]=3,...},...} → JSON {"iid":{...},...}。
    SV 串无字符串值（全数字），只需处理键引号与 = / 分隔。"""
    s = re.sub(r'\["([^"]+)"\]\s*=', r'"\1":', raw)
    s = s.replace("=", ":")
    s = re.sub(r":\s*{", ":{", s)
    return s


def existing_keys(path: Path) -> set[str]:
    """已归档的 'ts|market|src' 集合（幂等去重；兼容旧两段键 'ts|market'）。"""
    keys: set[str] = set()
    if not path.exists():
        return keys
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                keys.add(f"{rec.get('ts')}|{rec.get('market')}|{rec.get('src', 'gugu')}")
            except json.JSONDecodeError:
                continue
    return keys


def wow_running() -> bool:
    """Wow.exe 是否在运行（tasklist 探测，零依赖）。探测失败按在运行处理（宁可多守一轮）。"""
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Wow.exe", "/NH"],
            capture_output=True, text=True, timeout=10,
        )
        return "Wow.exe" in (r.stdout or "")
    except Exception:
        return True


def _poll_log(msg: str) -> None:
    """watch 轮询日志：一行一事件，落 .longtask/tmp/ah_archive_poll.log。"""
    POLL_LOG.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with POLL_LOG.open("a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {msg}\n")
    except OSError:
        pass  # 日志写不进不影响归档主流程


def archive_round(args, scans=None) -> int:
    """一轮归档：流式解析 → 逐 scan 幂等追加 → 返回写入行数。
    --all / --watch-forever 走全量（两轮间隔攒下的 scan 不丢）；
    默认/--once 只取最新。源文件被占用等 I/O 异常在此兜住记日志。
    scans 可传入已解析列表（--json 摘要复用，避免二次解析大文件）。"""
    done = existing_keys(args.out)
    if scans is None:
        try:
            scans = list(iter_scan_blocks(args.src))
        except (PermissionError, OSError) as e:
            print(f"源文件读取失败（本轮跳过）：{e!r}")
            _poll_log(f"READ_FAIL {e!r}")
            return 0
    targets = scans if (getattr(args, "all", False) or getattr(args, "watch", False)) else scans[-1:]

    written = 0
    for scan in targets:
        rec = aggregate(scan)
        if rec is None:
            print("跳过：scan 缺 timestamp/data")
            continue
        key = f"{rec['ts']}|{rec['market']}|{rec.get('src', 'gugu')}"
        if key in done:
            continue
        with args.out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
        done.add(key)
        written += 1
        print(f"已归档：ts={rec['ts']} market={rec['market'] or '(空)'} items={len(rec['items'])}")
        if args.json:
            print(json.dumps({**rec, "items": dict(list(rec["items"].items())[:5])},
                             ensure_ascii=False)[:1200])
    print(f"共写入 {written} 行 → {args.out}")
    return written


def watch_forever(args) -> int:
    """前台 Sleep 轮询：每 interval 秒跑一轮 --all 等价幂等归档。
    游戏退出（Wow.exe 消失）→ 完成本轮后自动停止。非后台服务，Ctrl+C 可中断。"""
    interval = max(30, args.interval)
    _poll_log(f"WATCH_START interval={interval}s pid={os.getpid()}")
    print(f"watch-forever 启动：interval={interval}s，Wow.exe 退出即停；日志 {POLL_LOG}")
    try:
        while True:
            t0 = time.time()
            n = archive_round(args)
            msg = f"round written={n} elapsed={time.time()-t0:.1f}s wow_running={wow_running()}"
            print(msg, flush=True)
            _poll_log(msg)
            if not wow_running():
                _poll_log("WATCH_STOP game exited (Wow.exe not found)")
                print("Wow.exe 已退出，watch 停止。")
                return 0
            # 扣掉本轮耗时，保持固定节奏
            time.sleep(max(5, interval - (time.time() - t0)))
    except KeyboardInterrupt:
        _poll_log("WATCH_STOP KeyboardInterrupt")
        print("watch 已手动中断。")
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=GUGU_SV)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--all", action="store_true", help="归档全部 scan（默认只取最新一个）")
    ap.add_argument("--once", action="store_true", help="同默认：只取最新一个（显式别名）")
    ap.add_argument("--json", action="store_true", help="打印本次写入的行")
    ap.add_argument("--watch-forever", dest="watch", action="store_true",
                    help="前台轮询模式：每 --interval 秒一轮全量幂等归档，Wow.exe 退出即停")
    ap.add_argument("--interval", type=int, default=300,
                    help="watch 轮询间隔秒数（默认 300，下限 30）")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    t0 = time.time()

    if args.watch:
        return watch_forever(args)

    done_keys = existing_keys(args.out)
    try:
        scans = list(iter_scan_blocks(args.src))
    except (PermissionError, OSError) as e:
        print(f"源文件读取失败：{e!r}")
        _poll_log(f"READ_FAIL {e!r}")
        return 1
    print(f"解析完成：{len(scans)} 个 scan，耗时 {time.time()-t0:.1f}s")
    if args.json:
        # 摘要：scan 数 / 覆盖 itemID 数 / 最新 ts / 市场清单
        union: set[str] = set()
        for sc in scans:
            data = sc.get("data", "").strip('"')
            for lot in data.split(";"):
                f = lot.split(":")
                if len(f) >= 3 and f[0].isdigit() and int(f[2]) > 0:
                    union.add(f[0])
        tss = [_parse_ts(s.get("timestamp") or s.get("receivedAt") or "") or 0
               for s in scans]
        tss = [t for t in tss if t > 0]
        mkts = [s.get("market", "").strip('"') for s in scans]
        print(json.dumps({
            "scans": len(scans),
            "items_covered": len(union),
            "latest_ts": max(tss) if tss else None,
            "latest_market": mkts[tss.index(max(tss))] if tss else None,
            "markets": sorted(set(mkts)),
        }, ensure_ascii=False))

    # 幂等复跑无新行也返回 0（常态）；
    archive_round(args, scans=scans)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
