"""finalize.py — 决定性实验的自动判定与交付。

数据一到（PBFinal.lua 落盘）运行本脚本：
  1) 解析实验数据
  2) 输出 A24/A25/A26 判定
  3) A24 通过（GetNextCastSpell 可用）→ 自动启用 PBRotate v9
     并输出用户剩余操作（拖宏/绑键/运行 press_macro.py）
"""
import json
import re
import sys
from pathlib import Path

SV = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables")
ADDONS = Path(r"D:\World of Warcraft\_forever_\Interface\AddOns")
PF = SV / "PBFinal.lua"


def parse():
    text = PF.read_text(encoding="utf-8", errors="replace")
    # assist 块（平坦表，顺序无关）
    assists = []
    for blk in re.findall(r'\["assist"\] = \{([^{}]*)\}', text):
        tg = re.search(r'\["tag"\] = "([^"]*)"', blk)
        nx = re.search(r'\["next"\] = "([^"]*)"', blk)
        sid = re.search(r'\["spellID"\] = ([\d.]+)', blk)
        cb = re.search(r'\["combat"\] = "([^"]*)"', blk)
        if tg and nx:
            assists.append({"tag": tg.group(1), "next": nx.group(1),
                            "spellID": sid.group(1) if sid else None,
                            "combat": cb.group(1) if cb else None})
    # matrix rows
    matrix = []
    for m in re.finditer(
            r'\{[^{}]*?"a"\] = "([^"]+)"[^{}]*?"b"\] = "([^"]+)"'
            r'[^{}]*?\}', text):
        body = m.group(0)
        a, b2 = m.group(1), m.group(2)
        u1 = re.search(r'\["UnitCanAttack"\] = "([^"]*)"', body)
        u2 = re.search(r'\["UnitHealth"\] = "([^"]*)"', body)
        matrix.append({"a": a, "b": b2,
                       "canAttack": u1.group(1) if u1 else None,
                       "health": u2.group(1) if u2 else None})
    src_count = re.search(r'\["src_count"\] = (\d+)', text)
    files = re.findall(r'"@?(Interface[^"|]+\.lua)\|[0-9]+"', text)
    return assists, matrix, (int(src_count.group(1)) if src_count else 0), files


def main():
    if not PF.exists():
        print("[!] PBFinal.lua 未生成。请先：登录 → 打一场战斗 → /reload")
        sys.exit(2)
    assists, matrix, src_count, files = parse()

    print("=" * 68)
    print("决定性实验结果")
    print("=" * 68)

    # ── A24 ──
    combat_next = [a for a in assists
                   if a["tag"].startswith("combat") and a["next"]]
    good = sum(1 for a in combat_next
               if a["next"].startswith("num:")
               and 0 < float(a["next"][4:]) < 10000000)
    bad = len(combat_next) - good
    a24_ok = good > 0 and bad == 0
    print(f"\n① GetNextCastSpell（{len(assists)} 次采样）:")
    for a in assists:
        print(f"   [{a['tag']:>13}] combat={a['combat']}  "
              f"next={a['next']}  spellID={a['spellID']}")
    print(f"   → A24: {'PASS' if a24_ok else ('FAIL' if combat_next else 'SKIP')}"
          f"（战斗采样合法 {good} / 异常 {bad}）")

    # ── A25 ──
    pt = next((m for m in matrix
               if m["a"] == "player" and m["b"] == "target"), None)
    nb = next((m for m in matrix
               if m["a"] == "nameplate1" and m["b"] == "boss1"), None)
    print(f"\n② 可比矩阵:")
    if pt:
        print(f"   player×target     CanAttack={pt['canAttack']}  "
              f"Health={pt['health']}")
    if nb:
        print(f"   nameplate1×boss1  CanAttack={nb['canAttack']}  "
              f"Health={nb['health']}")
    a25_ok = pt is not None and pt["canAttack"] in ("true", "false", "nil")
    print(f"   → A25: {'PASS' if a25_ok else 'SKIP/FAIL'}"
          f"（player×target 可读、无 THROW = 与官方预言一致）")

    # ── A26 ──
    a26_ok = src_count >= 5000 and len(files) > 50
    print(f"\n③ 源码溯源: 函数 {src_count}，Lua 源文件 {len(files)}")
    print(f"   → A26: {'PASS' if a26_ok else 'FAIL'}")

    # ── 交付 ──
    print("\n" + "=" * 68)
    if a24_ok:
        print("★ A24 通过：官方辅助战斗引擎可用 → 启用 PBRotate v9")
        toc = ADDONS / "PBRotate" / "PBRotate.toc.disabled"
        new_toc = ADDONS / "PBRotate" / "PBRotate.toc"
        if toc.exists():
            # v9 替换主文件
            v9 = ADDONS / "PBRotate" / "PBRotate_v9.lua"
            main_lua = ADDONS / "PBRotate" / "PBRotate.lua"
            if v9.exists():
                main_lua.write_text(v9.read_text(encoding="utf-8"),
                                    encoding="utf-8")
            toc.rename(new_toc)
            print("   ✓ PBRotate v9 已启用（GetNextCastSpell 驱动 + DoT 兜底）")
            print("\n   你的剩余操作：")
            print("   1. 游戏里 /reload（加载 v9）")
            print("   2. /macro 找到 PBRNEXT 宏，拖到动作条，绑定一个键")
            print("   3. 告诉我键位，我运行 press_macro.py 循环按击")
        else:
            print("   （v9 已启用过）")
    else:
        print("A24 未通过 → 保持 v8 架构（DoT 判定 + 写宏），"
              "方案不变，按 press_macro.py 流程继续可用。")

    # 汇总写入
    result = {"a24": a24_ok, "a25": a25_ok, "a26": a26_ok,
              "assists": assists, "matrix": matrix,
              "src_count": src_count, "n_files": len(files)}
    (Path(r"D:\tdsh\wow") / "final_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n结果已存 final_result.json")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
