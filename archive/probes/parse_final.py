"""解析 PBFinal 的决定性实验结果。"""
import json
import re
import sys
from pathlib import Path

SRC = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
           r"\SavedVariables\PBFinal.lua")
B = Path(r"D:\tdsh\wow")


def main():
    if not SRC.exists():
        print("PBFinal.lua 未生成（等待 /reload）")
        return
    text = SRC.read_text(encoding="utf-8", errors="replace")
    print(f"文件 {len(text)/1024:.1f} KB\n")

    # ── samples: assist 段 ──
    samples = []
    for m in re.finditer(r'\["assist"\] = \{(.*?)\}', text, re.S):
        blk = m.group(1)
        if '["tag"]' not in blk:
            continue
        row = {}
        for k, v in re.findall(r'\["(\w+)"\] = ("[^"]*"|[\w.\-]+)', blk):
            row[k] = v.strip('"')
        samples.append(row)

    print("=== ① GetNextCastSpell 实测 ===\n")
    verdict = None
    for s in samples:
        print(f"  [{s.get('tag','?'):>12}] combat={s.get('combat')}  "
              f"next={s.get('next')}  spellID={s.get('spellID','-')}")
        nxt = s.get("next", "")
        if nxt.startswith("num:"):
            verdict = True
        elif "SECRET" in nxt or nxt.startswith("THROW"):
            if verdict is None:
                verdict = False

    print(f"\n  判定: "
          f"{'✓ 返回真实 spellID（官方辅助战斗 API 可用）' if verdict else ('✗ 受机密拦截' if verdict is False else '未定')}")

    # ── matrix ──
    print("\n=== ② 单位令牌可比矩阵 ===\n")
    # rows 内每个 row 是平坦表 {…}；逐块匹配 a/b 组合并块内搜字段
    row_iter = re.finditer(
        r'\{[^{}]*?"a"\] = "([^"]+)"[^{}]*?"b"\] = "([^"]+)"[^{}]*?\}',
        text, re.S)
    seen_pairs = []
    out_rows = []
    for mrow in row_iter:
        a, b2 = mrow.group(1), mrow.group(2)
        key = (a, b2)
        if key in seen_pairs:
            continue
        seen_pairs.append(key)
        body = mrow.group(0)
        u1 = re.search(r'\["UnitCanAttack"\] = "([^"]*)"', body)
        u2 = re.search(r'\["UnitHealth"\] = "([^"]*)"', body)
        out_rows.append((a, b2,
                         u1.group(1) if u1 else "?",
                         u2.group(1) if u2 else "?"))
    if out_rows:
        print(f"  矩阵采样 {len(out_rows)} 对（去重）:")
        for a, b2, uca, uh in out_rows:
            print(f"  {a:<12} × {b2:<12}  "
                  f"CanAttack={uca}  Health={uh}")

    # ── 源码溯源 ──
    print("\n=== ③ 源码溯源 ===\n")
    m = re.search(r'\["src_count"\] = (\d+)', text)
    if m:
        print(f"  函数总数 {m.group(1)}")
    fl = re.findall(r'"(Interface[^"|]*|[A-Z]:[^"|]*\|[0-9]+)"', text)
    fl2 = re.findall(r'"([^"|]+\.lua\|[0-9]+)"', text)
    print(f"  Lua 源文件条目 {len(fl2)}")
    seen = set()
    for f in fl2:
        p = f.rsplit("|", 1)[0]
        if p not in seen:
            seen.add(p)
            if len(seen) <= 14:
                print("    " + p)
    c_count = text.count('what="C"') + text.count('|C|')
    print(f"  C 侧标记粗计: {c_count}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
