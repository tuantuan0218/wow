# -*- coding: utf-8 -*-
"""ahd_preflight.py — AHDriver 一键验收（/rl 前后都能跑）。

检查项：
  1. 部署一致性：游戏目录插件 == 仓库插件（sha256）
  2. 版本一致：toc Version == 代码内 version 字符串
  3. 测试套件：4 个 selftest 全跑（lupa 端到端 + 复筛 + 判读）
  4. 激活状态：落盘版本优先；落盘 stale 时直读活体内存兜底（游戏未运行不启动）
  5. 探针结论：委托 ahd_probe_reader（退出码 0=买入通/1=API 抛错/2=未激活）

退出码：0=全部通过；1=存在失败项（见输出）。
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
PLUGIN_REPO = REPO / "game_addons" / "AHDriver" / "AHDriver.lua"
PLUGIN_GAME = Path(r"D:/World of Warcraft/_forever_/Interface/AddOns/AHDriver/AHDriver.lua")
TOC_REPO = REPO / "game_addons" / "AHDriver" / "AHDriver.toc"
SV = Path(r"D:/World of Warcraft/_forever_/WTF/Account/155878451#2/SavedVariables/AHDriver.lua")

SELFTESTS = ["selftest_ahdriver_lua.py", "selftest_ahd_rescreen.py",
             "selftest_ahd_probe_reader.py", "selftest_ahd_live_status.py"]

failures = []


def check(name: str, ok: bool, detail: str = ""):
    mark = "OK  " if ok else "FAIL"
    print(f"[{mark}] {name}" + (f"  {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("═══ AHDriver 验收 ═══")

    # 1. 部署一致性
    if PLUGIN_GAME.exists():
        same = sha(PLUGIN_REPO) == sha(PLUGIN_GAME)
        check("部署一致性（仓库==游戏目录）", same, sha(PLUGIN_REPO)[:12])
    else:
        check("部署一致性", False, f"游戏目录缺 {PLUGIN_GAME}")

    # 2. 版本一致
    toc_ver = ""
    for line in TOC_REPO.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Version:"):
            toc_ver = line.split(":", 1)[1].strip()
    code_ver = ""
    for m in __import__("re").finditer(r'version = "([\d.]+)"', PLUGIN_REPO.read_text(encoding="utf-8")):
        code_ver = m.group(1)
    check("版本一致（toc==代码）", toc_ver == code_ver and bool(toc_ver), f"toc={toc_ver} code={code_ver}")

    # 3. 测试套件
    for st in SELFTESTS:
        p = HERE / st
        if not p.exists():
            check(f"selftest {st}", False, "文件不存在")
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(p)],
                           capture_output=True, text=True)
        passed = r.returncode == 0 and ("PASS" in r.stdout)
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
        check(f"selftest {st}", passed, last)

    # 4. 激活状态：落盘优先，stale 时活体内存兜底（增量51：SavedVariables 只在
    #    /rl 或登出落盘、version 只在新扫描盖章——游戏在线+已激活也可能落盘 stale）
    import ahd_reader
    import ahd_live_status
    rep = ahd_reader.read_report()
    ver = (rep or {}).get("lastScan", {}).get("version")
    live = ahd_live_status.live_scan_version()
    activated, detail = ahd_live_status.activation_verdict(ver, live)
    check("插件已激活（落盘或活体版本≥0.3.x）", activated, detail)

    # 5. 探针结论
    print("── 探针判读 ──")
    import ahd_probe_reader
    rc = ahd_probe_reader.main([])
    check("探针结论", rc in (0, 2), f"ahd_probe_reader 退出码 {rc}"
          + ("（买入通道打通）" if rc == 0 else "（未激活，/rl 后复跑）" if rc == 2 else "（API 抛错，看上方 detail）"))

    print("═══")
    if failures:
        print(f"存在 {len(failures)} 个失败项: {failures}")
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
