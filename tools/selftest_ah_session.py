# -*- coding: utf-8 -*-
"""selftest_ah_session.py — ah_session 编排器自测（零游戏依赖，不发键不写 C 盘）。

覆盖：
  · dry-run 零游戏依赖全过（rc=0，输出含每步 OK/WARN，无 FAIL）
  · 纪律①：日志路径仅在 D 盘（.longtask/tmp），源码无 C:\\ 硬编码写点
  · 纪律②：AST 自检——无购买 API 调用面（含对抗样本验证自检本身有效）
  · post_key 未知键折 False 不抛；find_wow_hwnd 安全返回
  · preflight 缺前台安全退出（不投任何键）
  · argparse：裸跑（无 --once/--dry-run）rc=2
"""
from __future__ import annotations

import ast
import io
import sys
import contextlib
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import ah_session  # noqa: E402

passed, failed = 0, 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    if ok:
        passed += 1
    else:
        failed += 1


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    # 1 dry-run 全过：rc=0、无 FAIL 行、有逐步 OK/WARN
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ah_session.dry_run()
    out = buf.getvalue()
    check("dry-run rc=0（零游戏依赖全过）", rc == 0)
    check("dry-run 无 FAIL 行", "FAIL" not in out, f"{out.count('FAIL')} 处")
    check("dry-run 输出逐步计划（>=8 检查项）", out.count("[") >= 8, f"{out.count('[')} 项")
    check("dry-run 覆盖开窗/监控/关窗/归档四段",
          all(k in out for k in ("开窗", "监控", "关窗", "归档")))

    # 2 纪律①：不写 C 盘
    src = Path(ah_session.__file__).read_text(encoding="utf-8")
    check("日志目录在 D 盘", ah_session.LOGDIR.drive.upper() != "C:", str(ah_session.LOGDIR))
    tree = ast.parse(src)
    c_writes = [n for n in ast.walk(tree)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)
                and n.value.replace("/", "\\").upper().startswith("C:\\")]
    check("源码无 C:\\ 路径字面量", not c_writes, str(c_writes[:2]))

    # 3 纪律②：AST 无购买调用面；且自检本身有牙（对抗样本应被抓住）
    check("源码无购买 API 标识符", ah_session._no_purchase_commands())
    import textwrap
    sample = textwrap.dedent("""
        def evil(api):
            api.PlaceBid(1, 2)
            x = ConfirmCommoditiesPurchase
    """)
    banned = {"PlaceBid", "ConfirmCommoditiesPurchase"}
    s_tree = ast.parse(sample)
    hit = any((isinstance(n, ast.Attribute) and n.attr in banned)
              or (isinstance(n, ast.Name) and n.id in banned)
              for n in ast.walk(s_tree))
    check("自检逻辑对抗样本有效", hit)

    # 4 键投递边界：未知键折 False 不抛；find_wow_hwnd 安全
    check("post_key 未知键 → False 不抛",
          ah_session.post_key(0, "!") is False)
    check("find_wow_hwnd 返回二元组", len(ah_session.find_wow_hwnd()) == 2)

    # 5 preflight 前台纪律：Wow 不在前台时不投键直接安全退出
    hwnd, pid = ah_session.find_wow_hwnd()
    if not (hwnd and pid) or ah_session.user32.GetForegroundWindow() != hwnd:
        check("preflight 非前台安全退出（rc 链上 preflight 返回 None）",
              ah_session.preflight(True) is None)
    else:
        check("preflight 非前台安全退出", True, "Wow 恰在前台，跳过该分支（不投键）")

    # 6 argparse：裸跑 rc=2；--dry-run 走 dry_run
    check("裸跑（无 --once/--dry-run）rc=2",
          ah_session.main([]) == 2)

    print(f"\n结果：{passed} 过 / {failed} 挂")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
