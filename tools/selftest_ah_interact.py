# -*- coding: utf-8 -*-
"""selftest_ah_interact.py — ah_interact 单键硬件投递器自测（零游戏依赖，不发真键）。

覆盖：
  · 键名解析：F8 / SHIFT-F8 / CTRL-F9 / ALT-F7 / 叠加修饰 / 非法键报错
  · 修饰键 VK 序列：mock user32 记录 keybd_event 调用序列 down/up 且带扫描码
  · 前台判定分支：mock 返回非前台 → run() 返回 2，绝不发键
  · AST 无购买标识符（含对抗样本验证自检本身有效）
  · 日志文件落盘（真跑路径 run() 落 .longtask/tmp）
"""
from __future__ import annotations

import ast
import contextlib
import io
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import ah_interact  # noqa: E402

passed, failed = 0, 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    if ok:
        passed += 1
    else:
        failed += 1


class MockUser32:
    """记录 keybd_event 调用序列；MapVirtualKeyW 返回 vk+0x100 做可辨识扫描码。"""

    def __init__(self, foreground_hwnd=1):
        self.calls: list[tuple] = []
        self.foreground = foreground_hwnd

    def MapVirtualKeyW(self, vk, code):
        return vk + 0x100

    def keybd_event(self, vk, scan, flags, extra):
        self.calls.append(("up" if flags & ah_interact.KEYEVENTF_KEYUP else "down",
                           vk, scan, flags))

    def FindWindowW(self, cls, title):
        return self.foreground  # 假装有 Wow 窗口

    def GetForegroundWindow(self):
        return self.foreground


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    # 1 键名解析
    check("parse_key F8 → 主键 VK_F8", ah_interact.parse_key("F8") == ([], 0x77))
    check("parse_key SHIFT-F8 → [VK_SHIFT]+VK_F8",
          ah_interact.parse_key("SHIFT-F8") == ([0x10], 0x77))
    check("parse_key CTRL-F9 → [VK_CONTROL]+VK_F9",
          ah_interact.parse_key("CTRL-F9") == ([0x11], 0x78))
    check("parse_key ALT-F7 → [VK_MENU]+VK_F7",
          ah_interact.parse_key("ALT-F7") == ([0x12], 0x76))
    check("parse_key SHIFT-CTRL-F2 修饰叠加",
          ah_interact.parse_key("SHIFT-CTRL-F2") == ([0x10, 0x11], 0x71))
    bad = 0
    for k in ("F13", "SHIFT-", "BOGUS-F1", "", "F1-CTRL"):
        try:
            ah_interact.parse_key(k)
        except ah_interact.KeyParseError:
            bad += 1
        except Exception:
            pass
    check("非法键 5 例全部 KeyParseError 报错", bad == 5)

    # 2 修饰键 VK 序列（mock user32）
    m = MockUser32()
    ok = ah_interact.send_key([0x10], 0x77, _user32=m)
    check("send_key 返回 True", ok)
    seq = [(c[0], c[1]) for c in m.calls]
    check("序列 = Shift down → F8 down → F8 up → Shift up",
          seq == [("down", 0x10), ("down", 0x77), ("up", 0x77), ("up", 0x10)], str(seq))
    f8 = [c for c in m.calls if c[1] == 0x77]
    check("主键事件带扫描码（scan=vk+0x100 mock 值）",
          all(c[2] == 0x77 + 0x100 for c in f8))
    check("修饰键事件也带扫描码",
          all(c[2] == c[1] + 0x100 for c in m.calls))
    check("按下事件不带 KEYUP，抬起事件带 KEYUP",
          m.calls[0][3] == 0 and m.calls[2][3] == ah_interact.KEYEVENTF_KEYUP)
    m2 = MockUser32()
    ah_interact.send_key([0x10, 0x11], 0x41, _user32=m2)
    check("双修饰序列对称（down 正序 4 键 + up 倒序）",
          [(c[0], c[1]) for c in m2.calls] == [
              ("down", 0x10), ("down", 0x11), ("down", 0x41), ("up", 0x41),
              ("up", 0x11), ("up", 0x10)], str([(c[0], c[1]) for c in m2.calls]))

    # 3 前台判定分支：非前台 → rc=2 且不发键
    class NotFgUser32(MockUser32):
        def FindWindowW(self, cls, title):
            return 7  # 有 Wow 窗口

        def GetForegroundWindow(self):
            return 99  # 但前台是别的

    nf = NotFgUser32()
    rc = ah_interact.run("F8", logs := [], _user32=nf)
    check("非前台 run → rc=2", rc == 2, f"rc={rc}")
    check("非前台绝不发键", nf.calls == [])
    # 无 Wow 窗口 → rc=3
    class NoWowUser32(MockUser32):
        def FindWindowW(self, cls, title):
            return 0
    nowow = NoWowUser32()
    rc = ah_interact.run("F8", [], _user32=nowow)
    check("无 Wow 窗口 run → rc=3", rc == 3, f"rc={rc}")
    check("无窗口也不发键", nowow.calls == [])
    # 前台在 → rc=0 且发键（mock，全假）
    fg = MockUser32(foreground_hwnd=5)
    fg.FindWindowW = lambda cls, title: 5
    rc = ah_interact.run("F8", [], _user32=fg)
    check("前台在 run → rc=0", rc == 0, f"rc={rc}")
    check("前台在发出 2 个 keybd_event（无修饰：主键 down+up）", len(fg.calls) == 2)
    # 发送异常 → rc=4
    class BoomUser32(MockUser32):
        def keybd_event(self, vk, scan, flags, extra):
            raise OSError("boom")
    boom = BoomUser32()
    boom.FindWindowW = lambda cls, title: 1
    rc = ah_interact.run("F8", [], _user32=boom)
    check("keybd_event 抛异常 → rc=4", rc == 4, f"rc={rc}")

    # 4 AST 无购买标识符（+对抗样本验证自检有效）
    check("ah_interact AST 无购买 API 标识符", ah_interact._no_purchase_commands())
    banned = {"PlaceBid", "ConfirmCommoditiesPurchase", "StartCommoditiesPurchase",
              "PlaceAuctionBid", "SendSearchQuery", "SendBrowseQuery"}
    probe = HERE / "_probe_purchase_adversarial.py"
    probe.write_text("def x():\n    return PlaceBid(1)\n", encoding="utf-8")
    try:
        check("对抗样本：AST 自检能识别购买标识符",
              _no_purchase_in(str(probe), banned) is False)
    finally:
        probe.unlink(missing_ok=True)
    check("ah_session AST 自检仍通过", _no_purchase_in(
        str(HERE / "ah_session.py"), banned) is True)

    # 5 dry-run 零副作用 rc=0
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ah_interact.dry_run("F8")
    out = buf.getvalue()
    check("dry-run F8 rc=0", rc == 0)
    check("dry-run 打印解析/前台/日志计划",
          all(k in out for k in ("vk=0x77", "前台", "日志")))
    buf2 = io.StringIO()
    with contextlib.redirect_stdout(buf2):
        rc = ah_interact.dry_run("SHIFT-F8")
    check("dry-run SHIFT-F8 rc=0 且显示修饰键", rc == 0 and "0x10" in buf2.getvalue())

    # 6 CLI --dry-run rc=0
    import subprocess
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "ah_interact.py"),
                        "--dry-run"], capture_output=True, text=True)
    check("CLI ah_interact.py --dry-run rc=0", r.returncode == 0, r.stdout[-120:])

    # 7 日志落盘（用 run() 走一遍成功路径，日志内容回传验证）
    logs: list[str] = []
    fg2 = MockUser32(foreground_hwnd=3)
    fg2.FindWindowW = lambda cls, title: 3
    logs2: list[str] = []
    rc = ah_interact.run("F8", logs2.append, _user32=fg2)
    logs = logs2
    check("run 成功路径产生日志行", rc == 0 and len(logs) >= 1, str(logs))
    tmp = ah_interact.LOGDIR / "_selftest_ah_interact_log_probe.log"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("\n".join(logs) + "\n", encoding="utf-8")
    check("日志文件可落盘且非 C 盘",
          tmp.exists() and tmp.drive.upper() != "C:", str(tmp))
    tmp.unlink(missing_ok=True)

    print(f"\n═══ selftest_ah_interact：{passed} 过 / {failed} 败 ═══")
    return 1 if failed else 0


def _no_purchase_in(path: str, banned: set[str]) -> bool:
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in banned:
            return False
        if isinstance(node, ast.Name) and node.id in banned:
            return False
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") in banned:
            return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())
