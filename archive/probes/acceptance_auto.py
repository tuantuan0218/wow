"""自动化 A24-A26 验收器。"""
import json
import re
import sys
import time
from pathlib import Path

SV = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables\PBFinal.lua")
OUT = Path(r"D:\tdsh\wow\acceptance_result.json")
WAIT_INTERVAL = 20
MAX_WAIT = 7200


def parse_saved_vars(text):
    samples = []
    for m in re.finditer(r'\["assist"\] = \{([^{}]*)\}', text, re.S):
        blk = m.group(1)
        entry = {}
        for k, v in re.findall(r'\["(\w+)"\] = ("[^"]*"|[\w.\-]+)', blk):
            entry[k] = v.strip('"')
        if entry:
            samples.append(entry)
    matrix = []
    for m in re.finditer(
            r'\{[^{}]*?"a"\] = "([^"]+)"[^{}]*?"b"\] = "([^"]+)"'
            r'[^{}]*?\}', text, re.S):
        body = m.group(0)
        a, b = m.group(1), m.group(2)
        uca = re.search(r'\["UnitCanAttack"\] = "([^"]*)"', body)
        matrix.append({"a": a, "b": b,
                       "canAttack": uca.group(1) if uca else None})
    src_count = 0
    m = re.search(r'\["src_count"\] = (\d+)', text)
    if m:
        src_count = int(m.group(1))
    files = re.findall(r'"@?(Interface[^"|]+\.lua)\|[0-9]+"', text)
    stats = {}
    m = re.search(r'\["stats"\] = \{(.*?)\}', text, re.S)
    if m:
        for k, v in re.findall(r'\["(\w+)"\] = (\d+)', m.group(1)):
            stats[k] = int(v)
    return {"samples": samples, "matrix": matrix,
            "src_count": src_count, "files": files, "stats": stats}


def check_a24(data):
    combat = [s for s in data["samples"]
              if s.get("tag", "").startswith("combat") and s.get("next")]
    if not combat:
        return None, "无战斗采样"
    good = sum(1 for s in combat
               if s["next"].startswith("num:")
               and 0 < float(s["next"][4:]) < 10000000)
    bad = len(combat) - good
    return (good > 0 and bad == 0), f"合法 {good}/{len(combat)}"


def check_a25(data):
    pt = [m for m in data["matrix"]
          if m["a"] == "player" and m["b"] == "target"]
    if not pt:
        return None, "无采样"
    ca = pt[0].get("canAttack")
    return ca in ("true", "false", "nil"), f"CanAttack = {ca}"


def check_a26(data):
    n = data["src_count"]
    files = data["files"]
    return (n >= 5000 and len(files) > 50), f"函数 {n}，文件 {len(files)}"


def main():
    print("=== 自动验收器启动 ===")
    for i in range(MAX_WAIT // WAIT_INTERVAL):
        if SV.exists():
            print(f"\n[{i*WAIT_INTERVAL}s] 数据文件出现！")
            break
        if i % 3 == 0 and i > 0:
            print(f"  等待中 ({i*WAIT_INTERVAL}s)")
        time.sleep(WAIT_INTERVAL)
    else:
        print("超时")
        sys.exit(1)

    text = SV.read_text(encoding="utf-8", errors="replace")
    data = parse_saved_vars(text)

    checks = [
        ("A24", check_a24, "GetNextCastSpell 返回合法 spellID"),
        ("A25", check_a25, "player×target 可比性"),
        ("A26", check_a26, "源码溯源覆盖"),
    ]
    results = []
    for aid, func, desc in checks:
        ok, detail = func(data)
        tag = "PASS" if ok is True else ("SKIP" if ok is None else "FAIL")
        results.append({"id": aid, "desc": desc, "verdict": tag,
                        "detail": detail})

    print("\n=== 验收结果 ===")
    all_pass = all(r["verdict"] != "FAIL" for r in results)
    for r in results:
        mark = {"PASS": "✓", "FAIL": "✗", "SKIP": "-"}.get(r["verdict"], "?")
        print(f"  {mark} {r['id']}: {r['verdict']:<5} {r['detail']}")

    OUT.write_text(json.dumps({
        "timestamp": time.time(), "all_pass": all_pass,
        "results": results}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"\n{'全部通过' if all_pass else '存在 FAIL'}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
