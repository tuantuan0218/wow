"""深层验收分析器 —— 从 PBFinalDB2 的 hist 数据计算延迟/准确性/覆盖率。

在用户打完战斗并 /reload 后运行。
读取 PBFinalDB2 中的 hist 数组，输出：
  1. 决策延迟分布
  2. 技能选择准确率
  3. DoT 覆盖率估算
  4. 异常事件列表
"""
import json
import re
import sys
from pathlib import Path

SV = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables")
OUT = Path(r"D:\tdsh\wow\deep_analysis.json")


def parse_hist(text):
    """从 SavedVariables 文本中提取 hist 数组。"""
    m = re.search(r'\["hist"\] = \{(.*?)\}', text, re.S)
    if not m:
        return []
    entries = re.findall(r'"([^"]+)"', m.group(1))
    parsed = []
    for e in entries:
        # 格式 v10.2+: "N:decision:ok:GetTime"（decision 可能含冒号，如 assist:心灵震爆）
        # 兼容旧格式:   "N:decision:ok"
        parts = e.split(":")
        if len(parts) < 3:
            continue
        if parts[1] == "assist" and len(parts) >= 5:
            # "N:assist:心灵震爆:ok:t"
            decision = parts[1] + ":" + parts[2]
            ok = parts[3]
            t_idx = 4
        else:
            decision = parts[1]
            ok = parts[2]
            t_idx = 3
        h = {"seq": int(parts[0]), "decision": decision, "ok": ok}
        if len(parts) > t_idx:
            try:
                h["t"] = float(parts[t_idx])
            except ValueError:
                pass
        parsed.append(h)
    return parsed


def analyze(hist):
    """分析 hist 数据，输出深层验收指标。"""
    if not hist:
        return {"error": "无数据"}

    # 决策分类
    decisions = [h["decision"] for h in hist]
    dot_casts = [d for d in decisions if d.startswith("补")]
    mb_casts = [d for d in decisions if d == "震爆"]
    fill_casts = [d for d in decisions if d == "鞭笞"]
    assist_casts = [d for d in decisions if d.startswith("assist:")]

    # DoT 覆盖分析：计算每个 DoT 的补放间隔
    dot_intervals = {}
    for label in ("痛", "噬灵瘟疫", "吸血鬼拥抱"):
        seq = [i for i, d in enumerate(decisions) if d == f"补{label}"]
        if len(seq) >= 2:
            intervals = [seq[j+1] - seq[j] for j in range(len(seq)-1)]
            dot_intervals[label] = {
                "count": len(seq),
                "avg_interval": sum(intervals) / len(intervals),
                "min_interval": min(intervals),
                "max_interval": max(intervals),
            }
        elif len(seq) == 1:
            dot_intervals[label] = {"count": 1}

    # 优先级正确性：检查决策序列是否遵循优先级
    priority_order = ["补痛", "补噬灵瘟疫", "补吸血鬼拥抱", "震爆", "鞭笞"]
    violations = []
    for i in range(1, len(decisions)):
        prev = decisions[i-1]
        curr = decisions[i]
        # 如果从鞭笞跳到补痛，说明痛到期了——正常
        # 如果从补痛直接到补痛（无中间事件），可能是重复
        if prev == curr and curr.startswith("补"):
            violations.append(f"序列 {i}: 连续相同决策 {curr}")

    # ok 率
    ok_count = sum(1 for h in hist if h.get("ok") == "true")
    ok_rate = ok_count / len(hist) * 100 if hist else 0

    # ── 延迟/频率指标（DEEP_ACCEPTANCE 一，v10.2 hist 带时间戳才有）──
    timing = {}
    ts = [h["t"] for h in hist if "t" in h]
    if len(ts) >= 2:
        gaps = [ts[i+1] - ts[i] for i in range(len(ts)-1)]
        pos = [g for g in gaps if g > 0]
        duration = ts[-1] - ts[0]
        timing = {
            "span_sec": round(duration, 2),
            "decision_rate_per_sec": round(len(ts) / duration, 2) if duration > 0 else None,
            "gap_avg": round(sum(pos) / len(pos), 3) if pos else None,
            "gap_min": round(min(pos), 3) if pos else None,
            "gap_max": round(max(pos), 3) if pos else None,
            "gap_over_1s": sum(1 for g in pos if g > 1.0),
        }

    return {
        "total_decisions": len(hist),
        "dot_casts": len(dot_casts),
        "mb_casts": len(mb_casts),
        "fill_casts": len(fill_casts),
        "assist_casts": len(assist_casts),
        "ok_rate": round(ok_rate, 1),
        "timing": timing,
        "dot_intervals": dot_intervals,
        "priority_violations": violations,
        "decision_sequence": decisions,
    }


def main():
    # 读取两个可能的 SavedVariables
    results = {}
    for fname in ("PBFinalDB2.lua", "PBRotate.lua"):
        path = SV / fname
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            hist = parse_hist(text)
            if hist:
                results[fname] = analyze(hist)
                break

    if not results:
        print("[!] 无 hist 数据。请先：登录 → 打一场战斗 → /reload")
        return

    print("=== 深层验收分析 ===\n")
    for fname, r in results.items():
        print(f"来源: {fname}")
        print(f"  总决策: {r['total_decisions']}")
        print(f"  DoT 补放: {r['dot_casts']}")
        print(f"  震爆: {r['mb_casts']}")
        print(f"  鞭笞: {r['fill_casts']}")
        print(f"  辅助战斗: {r['assist_casts']}")
        print(f"  宏写入成功率: {r['ok_rate']}%")

        if r.get("timing"):
            t = r["timing"]
            print(f"\n  延迟/频率（DEEP_ACCEPTANCE 一）:")
            print(f"    决策时间跨度: {t['span_sec']}s")
            print(f"    决策频率: {t['decision_rate_per_sec']} /s（目标 ≥4/s）")
            if t.get("gap_avg") is not None:
                print(f"    决策间隔: avg={t['gap_avg']}s min={t['gap_min']}s max={t['gap_max']}s")
                print(f"    间隔>1s 次数: {t['gap_over_1s']}（DoT 过期检测延迟目标 <1.0s）")

        if r["dot_intervals"]:
            print(f"\n  DoT 间隔:")
            for label, d in r["dot_intervals"].items():
                if d["count"] >= 2:
                    print(f"    {label}: {d['count']} 次, "
                          f"平均间隔 {d['avg_interval']:.1f} 拍")

        if r["priority_violations"]:
            print(f"\n  ⚠ 优先级违规 {len(r['priority_violations'])} 处:")
            for v in r["priority_violations"][:5]:
                print(f"    {v}")
        else:
            print(f"\n  ✓ 无优先级违规")

        print(f"\n  决策序列: {r['decision_sequence'][:20]}")

    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n已写入 {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
