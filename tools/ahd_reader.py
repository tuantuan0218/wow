"""ahd_reader.py — 读取 AHDriver 插件的 SavedVariables 报告。

用法：
    from tools.ahd_reader import read_report
    rep = read_report()          # {'deals': [...], 'meta': {...}} 或 None
    rep = read_report(char='本地词元每天-不限次数六米')

SavedVariables 在 /reload（或登出）时才落盘：WTF/Account/<acc>/<realm>/<char>/SavedVariables/AHDriver.lua
本项目账户目录：WTF/Account/155878451#2/95/<char>/SavedVariables/
"""
from __future__ import annotations

import json
import re
from pathlib import Path

GAME = Path(r"D:/World of Warcraft/_forever_")
ACC = GAME / "WTF/Account/155878451#2"


def _unquote(s: str) -> str:
    if s.startswith('"') and s.endswith('"'):
        body = s[1:-1]
        # Lua 转义的最小还原
        for a, b in (("\\\\", "\x00"), ('\\"', '"'), ("\\n", "\n")):
            body = body.replace(a, b)
        return body.replace("\x00", "\\")
    return s

def parse_lua_table(text: str):
    """解析 AHDriver.lua 的 SavedVariables 子集：
    数字/字符串/布尔/嵌套表/数组。够用，不追求通用。
    自适应头部：'AHDriverDB = {' 或直接 '{'。"""
    m = re.match(r"\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*", text)
    if m and text[m.end():].lstrip().startswith("{"):
        text = text[m.end():]
    pos = 0
    n = len(text)

    def skip_ws():
        nonlocal pos
        while pos < n and text[pos] in " \t\r\n":
            pos += 1

    def parse_value():
        nonlocal pos
        skip_ws()
        c = text[pos]
        if c == "{":
            return parse_table()
        if c == '"':
            m = re.match(r'"(?:\\.|[^"\\])*"', text[pos:])
            if not m:
                raise ValueError(f"坏字符串 @{pos}")
            pos += m.end()
            return _unquote(m.group(0))
        m = re.match(r"[-0-9.eE+]+", text[pos:])
        if m:
            tok = m.group(0)
            pos += m.end()
            if re.fullmatch(r"-?\d+", tok):
                return int(tok)
            return float(tok)
        m = re.match(r"(true|false|nil)", text[pos:])
        if m:
            pos += m.end()
            return {"true": True, "false": False, "nil": None}[m.group(1)]
        raise ValueError(f"无法解析 @{pos}: {text[pos:pos + 40]!r}")

    def parse_table():
        nonlocal pos
        skip_ws()
        assert text[pos] == "{"
        pos += 1
        out = {}
        arr = []
        while True:
            skip_ws()
            if pos >= n:
                break
            if text[pos] == "}":
                pos += 1
                break
            if text[pos] == ",":
                pos += 1
                continue
            # [key] = v | key = v | v（数组元素）
            if text[pos] == "[":
                pos += 1
                key = parse_value()
                skip_ws()
                assert text[pos] == "]", f"缺 ] @{pos}"
                pos += 1
                skip_ws()
                assert text[pos] == "=", f"缺 = @{pos}"
                pos += 1
            else:
                m = re.match(r'([A-Za-z_][A-Za-z0-9_]*)\s*=\s*', text[pos:])
                if m:
                    key = m.group(1)
                    pos += m.end()
                else:
                    key = None
            val = parse_value()
            if key is None:
                arr.append(val)
            elif isinstance(key, int):
                # 数字键：稀疏数组按槽放
                while len(arr) < key:
                    arr.append(None)
                arr[key - 1] = val
            else:
                out[key] = val
        # 数组在前（Lua 数组是字符串键 "__index"？这里 AHDriver 用纯键值）
        if arr and out:
            out["__array"] = arr
            return out
        return arr if (arr and not out) else out

    return parse_value()


def read_report(char: str = "本地词元每天-不限次数六米"):
    """读最近一次落盘的 AHDriver 报告。无文件/未生成 → None。

    AHDriver.toc 声明账户级 SavedVariables：WTF/Account/<acc>/SavedVariables/AHDriver.lua
    （2026-12-01 实证）。仍兼容角色级路径，取 mtime 更新的那份。
    """
    cands = [
        ACC / "SavedVariables" / "AHDriver.lua",
        ACC / "95" / char / "SavedVariables" / "AHDriver.lua",
    ]
    existing = [p for p in cands if p.exists()]
    if not existing:
        return None
    p = max(existing, key=lambda q: q.stat().st_mtime)
    text = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"AHDriverDB\s*=\s*", text)
    if not m:
        return None
    body = text[m.end():]
    try:
        db = parse_lua_table(body)
    except Exception as e:
        return {"__error__": f"解析失败: {e}"}
    return db


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rep = read_report()
    if rep is None:
        print("AHDriver.lua 尚不存在（插件未 /reload 过）")
    else:
        print(json.dumps(rep, ensure_ascii=False, indent=1)[:4000])
