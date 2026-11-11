"""按宏键 —— 配合 PBRotate v6 的 API 判定。

架构（唯一同时满足"API判定"和"不被保护机制拦截"的方案）：

  ┌─ PBRotate 插件（API 判定）─────────────────────────────┐
  │  UnitAffectingCombat  → 是否在战斗中                    │
  │  UnitExists/UnitIsDead → 是否有活目标                   │
  │  GetSpellCooldown.isActive → 各 DoT 在不在身上          │
  │  决策出"下一个该放什么"，写进宏 PBRNEXT                  │
  └────────────────────────────────────────────────────────┘
                          ↓ （宏内容）
  ┌─ Python（机械按键）─────────────────────────────────────┐
  │  每 1.4 秒按一次宏绑定键                                │
  │  按键带硬件事件 → 游戏允许执行宏                         │
  │  宏内含 [combat,harm,nodead] 条件 → 再兜一层判断         │
  └────────────────────────────────────────────────────────┘

为什么这样分工：
  · 插件能读 API，但施法/点击动作受保护（ADDON_ACTION_FORBIDDEN）
  · Python 能发硬件事件（绕过保护），但读不到游戏数据
  · 宏 = 两者之间的桥：插件写内容，Python 触发执行

用法：
  python press_macro.py --key 0          # 按绑定到宏的键
  python press_macro.py --key 0 --gap 1.4
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(r"D:\tdsh\wow")
sys.path.insert(0, str(HERE))

import pixelbridge as p


def main():
    ap = argparse.ArgumentParser(description="按宏键（配合 PBRotate）")
    ap.add_argument("--key", default="0",
                    help="宏绑定的按键（默认 0）")
    ap.add_argument("--gap", type=float, default=1.4,
                    help="按击间隔秒（默认 1.4，对应 GCD）")
    ap.add_argument("--secs", type=float, default=0,
                    help="运行时长，0=一直跑")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    keys = p.WoWKeys(dry_run=a.dry)
    print(f"[*] 按宏键 '{a.key}'，间隔 {a.gap}s，dry={a.dry}")
    print("[*] 前提：插件已 /pbr on，且宏 PBRNEXT 已拖到动作条并绑定此键")
    print("[*] Ctrl+C 停止\n")

    t0 = time.time()
    n = 0
    last = -1e18
    try:
        while True:
            now = time.time() - t0
            if a.secs > 0 and now > a.secs:
                break
            if now - last >= a.gap:
                last = now
                keys.send_key_name(a.key)
                n += 1
                if n % 10 == 1:
                    print(f"  {now:7.1f}s  已按 {n} 次")
            time.sleep(0.02)
    except KeyboardInterrupt:
        print("\n[*] 已停止")
    print(f"\n[*] 共按 {n} 次")


if __name__ == "__main__":
    main()
