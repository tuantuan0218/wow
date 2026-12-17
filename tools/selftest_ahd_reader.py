# -*- coding: utf-8 -*-
"""ahd_reader 自测：合成 SavedVariables 同构样本 → 解析断言。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ahd_reader import parse_lua_table, read_report  # noqa: E402

SAMPLE = r'''AHDriverDB = {
  ["lastScan"] = {
    ["at"] = 1795999000,
    ["version"] = "0.1.0",
    ["replicateCount"] = 12345,
    ["elapsed"] = 4210,
    ["dealCount"] = 2,
    ["deals"] = {
      {
        ["itemID"] = 12360,
        ["name"] = "奥金锭",
        ["lowest"] = 36509000,
        ["median"] = 58000000,
        ["p25"] = 40000000,
        ["lots"] = 12,
        ["ratio"] = 0.629,
        ["roi"] = 0.371,
      },
      {
        ["itemID"] = 7078,
        ["name"] = "黑莲花\"引号\n测试",
        ["lowest"] = 7889600,
        ["median"] = 15000000,
        ["p25"] = 9000000,
        ["lots"] = 9,
        ["ratio"] = 0.526,
        ["roi"] = 0.474,
      },
    },
  },
  ["errors"] = {},
}
'''


def main():
    db = parse_lua_table(SAMPLE)
    ls = db["lastScan"]
    assert ls["replicateCount"] == 12345
    assert ls["elapsed"] == 4210
    assert ls["deals"][0]["name"] == "奥金锭"
    assert ls["deals"][0]["roi"] == 0.371
    d2 = ls["deals"][1]
    assert d2["itemID"] == 7078
    assert d2["name"] == '黑莲花"引号\n测试', repr(d2["name"])
    assert db["errors"] == {}
    # 空数组 + 数字键
    db2 = parse_lua_table('{ ["a"] = { 1, 2, 3 }, ["b"] = { } }')
    assert db2["a"] == [1, 2, 3], db2
    assert db2["b"] == {}
    print("parse_lua_table 自测通过")

    r = read_report()
    if r is None:
        print("实况：AHDriver.lua 尚未落盘（插件未 /reload）— 符合预期")
    else:
        print("实况报告 keys:", list(r.keys())[:6])
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
