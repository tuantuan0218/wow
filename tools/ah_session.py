# -*- coding: utf-8 -*-
"""ah_session.py — AH 会话编排器（只开窗+守望+关窗，绝不触发购买）。

职责边界（★铁律）：购买只由 AHDriver 插件 BUY 状态机自发做（AUCTION_HOUSE_SHOW
→ 扫描 → onScanPersisted → schedule_next）。本脚本只负责：
  前置校验 → 开 AH（动作条宏键）→ 等就绪 → 监控 buyProbe 推进 →
  超时/跑完 → 关 AH（ESC）→ 调 ah_price_archive.py --once（存在才调）。

调研结论（2026-12-19，只读侦察）：
  ① 活体状态读取链：ahd_live_status.py → pbread.GlobalReader.find_L →
     _ANCHOR_RVAS 硬编码（0x817f7b8=71427 主 VM 实测槽，无 71542 档）；
     build_anchors.json 无 71542 条目。客户端已更 71542（.data +0x49000），
     锚槽值大概率落在错位地址 → **活体读不可用**（本脚本运行时自证：
     find_L 拿不到主 VM 就降级，绝不瞎信）。降级链：
       活体读（71542 重标后自动恢复）→ 定时窗 + 300s 硬顶。
     SV 落盘（AHDriver.lua）只在 /rl 或登出时写 → 会话内监控不可用，仅退出后判读
     （ahd_probe_reader.py 的角色，不在本脚本实时路径内）。
  ② 开 AH 通道：游戏前台 + 动作条宏键。**PostMessage 直投已实证不可靠**
     （send_cmd.py / press_macro.py 均实测宏/命令从未真正生效），默认改走
     --open-mode hw：tools/ah_interact.py 的 keybd_event 硬件事件（系统输入
     队列，含 MapVirtualKeyW 扫描码，前台校验绝不抢焦点，单次不重试）。
     --open-mode post 保留原 PostMessage 配方仅作回退/对照。
     ★ T3 实弹侦察（2026-12-20，双实证）：宏键断点①已解除——AHInteract 走
     Bindings.xml 绑定键方案（非动作条宏，宏非必需）：auto_bind() 登录时自动挑
     空闲键绑定 AHI_INTERACT，实测绑定 SHIFT-F8（bindings-cache.wtf
     `bind SHIFT-F8 AHI_INTERACT` + SavedVariables/AHInteract.lua
     `boundKey="SHIFT-F8"` 双证）。F8 本身空闲未绑任何动作。开窗键=--key
     默认 SHIFT-F8，实际以 recon_ah_binding() 只读侦察为准。

用法：
    python tools/ah_session.py --once [--key SHIFT-F8] [--open-mode hw|post]
                            [--timeout 300] [--skip-zone-check]
    python tools/ah_session.py --dry-run   # 零游戏依赖：逐步打印将做什么/依赖是否满足
日志：.longtask/tmp/ah_session_YYYYmmdd-HHMMSS.log（--dry-run 不落日志）
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import datetime
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))

LOGDIR = REPO / ".longtask" / "tmp"
DEFAULT_TIMEOUT = 300          # 硬顶秒数
READY_GRACE = 20               # 开窗后等扫描就绪的宽限（活体判据缺失时）
# STEP_QUIET_LIMIT=90 推演（T3，2026-12-20）：设计意图「90s 无 steps 增量就收窗」，
# 但定时模式下无任何进展信号可观测（SV 只在 /rl/登出写；WoWChatLog 11-20 后停写
# 且无 AHI 标记，CVAR 态不可靠）→ 当前定时分支实际=宽限 20s + 固定睡满硬顶 300s。
# 该参数保留给活体模式（71542 重标后接 steps 增量）使用，勿在定时分支假引用。
# 300s 硬顶合理性：单次会话超顶即 ESC 收窗+归档，失败可整会话重跑，无粘状态。
STEP_QUIET_LIMIT = 90          # 活体模式预留：这么久无 steps 增量就收窗（定时模式不用）

_WOW_CLASSES = ("GxWindowClass", "waApplication Window", "GxWindowClassD3d")
_STORMWIND_MARKERS = ("暴风城", "Stormwind")   # 窗口标题不含地名，占位：活体/落盘判据待重标后接入

user32 = ctypes.windll.user32
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = ctypes.c_int
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT
user32.GetForegroundWindow.restype = wt.HWND

# ══ T3 侦察真值（2026-12-20 只读实测，只读不改）══════════════════════════
# AHI_INTERACT 实际绑定键 = SHIFT-F8（bindings-cache.wtf + AHInteract.lua SV 双证）。
# 插件 auto_bind() 会自动挑空闲键——若用户/插件日后换键，以
# recon_ah_binding() 只读侦察结果为准，它优先于本常量。
DEFAULT_OPEN_KEY = "SHIFT-F8"

_WM_KEYDOWN, _WM_KEYUP = 0x0100, 0x0101
_VK = {ch: ord(ch) for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
_VK.update({
    "`": 0xC0, "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, "\\": 0xDC,
    ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF,
})


class Log:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(path, "a", encoding="utf-8")

    def __call__(self, msg: str):
        line = f"[{datetime.datetime.now():%H:%M:%S}] {msg}"
        print(line, flush=True)
        self.fh.write(line + "\n")
        self.fh.flush()


def find_wow_hwnd() -> tuple[int | None, int | None]:
    """→ (hwnd, pid)；仿 ahd_live_status.find_wow_pid 但带 hwnd。"""
    for cls in _WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            return h, pid.value or None
    return None, None


def post_key(hwnd: int, ch: str) -> bool:
    """前台 PostMessage 直投按键（含扫描码），配方同 buff_keeper.post_char。
    返回投递成功 ≠ 游戏执行——真实确认靠后续就绪/推进信号。"""
    vk = _VK.get(ch.upper())
    if vk is None:
        return False
    scan = user32.MapVirtualKeyW(vk, 0)
    lp_down = 1 | (scan << 16)
    try:
        ok1 = user32.PostMessageW(hwnd, _WM_KEYDOWN, vk, lp_down)
        time.sleep(0.03)
        ok2 = user32.PostMessageW(hwnd, _WM_KEYUP, vk, lp_down | 0xC0000000)
        return bool(ok1) and bool(ok2)
    except Exception:
        return False


def live_reader(pid: int):
    """尝试活体读（71542 锚槽重标后自动恢复；失败返回 None，绝不抛）。"""
    try:
        import ahd_live_status
        lv = ahd_live_status.live_scan_version(pid)
        if lv.get("running") and lv.get("version") not in (None, "0.2.0"):
            return lv
        return None
    except Exception:
        return None


def _dep(name: str) -> tuple[bool, str]:
    """探依赖：可导入/存在即满足，失败折成 (False, 原因)，绝不抛。"""
    try:
        __import__(name)
        return True, ""
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


# ══ T3 开窗前置检查单（只读侦察，绝不写 WTF）════════════════════════════
# 三证齐全 = 开窗链路 100% 准备度：
#   证A AHI_INTERACT 绑定键（bindings-cache.wtf）→ 决定投哪个键
#   证B 插件自记 boundKey（SavedVariables/AHInteract.lua）→ 与证A 互验
#   证C 目标键可解析（ah_interact.parse_key）→ hw 通道可投递
# 备选通道：NUMPADDECIMAL=原生 INTERACTTARGET（bindings-cache 实证已绑）。
_AHI_ACCOUNT_DIR = "WTF/Account/155878451#2"


def _parse_bindings_cache(text: str) -> dict[str, str]:
    """bindings-cache.wtf → {键: 动作}（'bind SHIFT-F8 AHI_INTERACT' 行；
    NONE 动作跳过=键已解绑空闲）。容错：空行/缺字段行忽略。"""
    out: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 3 and parts[0].lower() == "bind" and parts[2].upper() != "NONE":
            out[parts[1].upper()] = parts[2]
    return out


def _parse_sv_boundkey(text: str) -> str | None:
    """AHInteract.lua SV → boundKey 字符串（找 boundKey = "X" 行）。"""
    import re as _re
    m = _re.search(r'boundKey"\]\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else None


def recon_ah_binding(game_dir: Path | None = None,
                     account_dir: Path | None = None) -> dict:
    """开窗前置检查单：只读侦察 AHI_INTERACT 绑定真值。绝不抛、绝不写盘。
    account_dir 可注入（selftest 合成数据用）；默认=真游戏目录+账号 155878451#2。
    → {'bind_key': 'SHIFT-F8'|None, 'sv_key': ...|None, 'consistent': bool,
       'key_parseable': bool, 'parse_why': str, 'occupied_by': {...同键冲突...},
       'fallback_interacttarget': bool, 'sources': [存在的证据文件名]}"""
    if account_dir is not None:
        acc = account_dir
    else:
        import ahd_reader  # 纯路径常量，只读
        acc = (game_dir or ahd_reader.GAME) / _AHI_ACCOUNT_DIR
    r: dict = {"bind_key": None, "sv_key": None, "consistent": False,
               "key_parseable": False, "parse_why": "", "occupied_by": {},
               "fallback_interacttarget": False, "sources": []}
    # 证A：账号级 bindings-cache.wtf（角色级无 bindings 文件，实测确认）
    bc = acc / "bindings-cache.wtf"
    if bc.exists():
        r["sources"].append("bindings-cache.wtf")
        table = _parse_bindings_cache(bc.read_text(encoding="utf-8", errors="replace"))
        for k, a in table.items():
            if a == "AHI_INTERACT":
                r["bind_key"] = k
            elif k == "F8":           # 默认值 F8 若被占要如实报
                r["occupied_by"]["F8"] = a
        r["fallback_interacttarget"] = table.get("NUMPADDECIMAL") == "INTERACTTARGET"
    # 证B：插件自记 boundKey（SV 只在 /rl 或登出写，可能滞后于证A——冲突以证A为准）
    sv = acc / "SavedVariables" / "AHInteract.lua"
    if sv.exists():
        r["sources"].append("SavedVariables/AHInteract.lua")
        r["sv_key"] = _parse_sv_boundkey(sv.read_text(encoding="utf-8", errors="replace"))
    r["consistent"] = (r["bind_key"] is not None and r["bind_key"] == r["sv_key"])
    # 证C：键可被 hw 通道解析（parse_key 支持 SHIFT-/CTRL-/ALT- 前缀组合键）
    k = r["bind_key"]
    if k:
        try:
            import ah_interact
            ah_interact.parse_key(k)
            r["key_parseable"] = True
        except Exception as e:  # noqa: BLE001
            r["parse_why"] = f"{type(e).__name__}: {e}"
    return r


def dry_run(key: str | None = None) -> int:
    """零游戏依赖：逐步打印本次 --once 将做什么 + 依赖是否满足。全过 rc=0。
    key=None（默认）→ 以 recon_ah_binding() 侦察真值为准（实测 SHIFT-F8）。"""
    import ahd_reader  # 仅为拿 GAME 路径常量（纯读，不碰进程）

    checks: list[tuple[str, bool, str]] = []

    # 1 前置校验（dry-run 只探环境，不要求游戏在线）
    # severity：fail=配置/纪律缺陷；warn=环境态（游戏侧，真跑时才判）
    hwnd, pid = find_wow_hwnd()
    checks.append(("前置① Wow 进程探测（在线则用，不在线 dry-run 仍过）",
                   True, f"pid={pid}" if pid else "未运行——真跑时会在这一步安全退出", "warn"))
    fg = user32.GetForegroundWindow()
    checks.append(("前置② 前台判定（真跑要求 Wow 在前台，绝不抢焦点）",
                   bool(hwnd) and fg == hwnd,
                   "Wow 在前台" if hwnd and fg == hwnd else
                   "Wow 不在前台（真跑时此处安全退出）", "warn"))

    # 2 开窗：绑定键只读侦察（T3 实弹侦察：AHInteract=绑定键方案，宏非必需）
    rec = recon_ah_binding()
    if key is None:
        key = rec["bind_key"] or DEFAULT_OPEN_KEY
    if rec["bind_key"]:
        mutual = ("，双证一致" if rec["consistent"]
                  else f"，⚠ SV boundKey={rec['sv_key']} 与绑定文件不一致（SV 可能滞后，以绑定文件为准）")
        checks.append(("开窗① AHI_INTERACT 绑定键侦察（bindings-cache 实测）",
                       True, f"绑定键={rec['bind_key']}{mutual}", "warn"))
    else:
        checks.append(("开窗① AHI_INTERACT 绑定键侦察", False,
                       "bindings-cache.wtf 无 AHI_INTERACT 条目——游戏侧未绑过键，"
                       "需登录一次让插件 auto_bind() 自动绑，或手动 /click 面板绑", "fail"))
    if rec["fallback_interacttarget"]:
        checks.append(("开窗①b 备选通道 NUMPADDECIMAL=INTERACTTARGET（原生与目标互动）",
                       True, "已绑定——主键失效时的回退投递目标", "warn"))
    key_ok, key_why = False, "键名不可解析"
    try:
        import ah_interact
        ah_interact.parse_key(key)
        key_ok = True
    except ah_interact.KeyParseError as e:
        key_why = str(e)
    except Exception as e:  # noqa: BLE001
        key_why = f"{type(e).__name__}: {e}"
    checks.append((f"开窗② 键位 {key!r} 投递配方（默认 hw=keybd_event 硬件事件，"
                   "PostMessage 已实证不可靠，仅 --open-mode post 回退）",
                   key_ok, "键名可解析" if key_ok else key_why, "fail"))

    # 3 监控：活体读依赖（71542 重标后自动转正，缺失则降级定时）
    ok_l, why = _dep("pbread")
    ok_s, why2 = _dep("ahd_live_status")
    checks.append(("监控① 活体读链（pbread+ahd_live_status 导入）", ok_l and ok_s,
                   "可导入；71542 锚槽未重标时运行时自动降级定时模式" if ok_l and ok_s
                   else why or why2, "fail"))
    lv = live_reader(pid) if pid else None
    checks.append(("监控② 活体读实况（在线才探）", True,
                   f"version={lv.get('version')}" if lv else
                   "不可用（未运行/71542 未重标）→ 定时窗+硬顶兜底", "warn"))

    # 4 关窗 + 归档
    checks.append(("关窗 ESC（VK_ESCAPE=0x1B 单次投递）", True, "配方内建", "fail"))
    arc = HERE / "ah_price_archive.py"
    checks.append(("归档 ah_price_archive.py --once（存在才调）", arc.exists(),
                   "存在" if arc.exists() else f"{arc.name} 尚未建立，真跑记 SKIP", "warn"))
    checks.append(("纪律① 不写 C 盘：日志仅落 D 盘 .longtask/tmp", LOGDIR.drive.upper() != "C:",
                   str(LOGDIR), "fail"))
    checks.append(("纪律② 不发购买指令：源码无 PlaceBid/Confirm/PlaceAuction 投递面",
                   _no_purchase_commands(), "源码自检通过", "fail"))

    print("═══ ah_session --dry-run（零游戏依赖）═══")
    bad = 0
    for name, ok, detail, sev in checks:
        mark = "OK  " if ok else ("WARN" if sev == "warn" else "FAIL")
        if mark == "FAIL":
            bad += 1
        print(f"[{mark}] {name}  {detail}")
    print(f"═══ dry-run 结论：{'全过' if bad == 0 else f'{bad} 项 FAIL'}"
          f"（真跑命令：python tools/ah_session.py --once）═══")
    return 1 if bad else 0


def _no_purchase_commands() -> bool:
    """源码自检：本文件 AST 里的调用/标识符不得出现任何购买 API 名
    （只查代码标识符，字符串/注释/文档里的提及不算）。"""
    import ast as _ast
    banned = {"PlaceBid", "ConfirmCommoditiesPurchase", "StartCommoditiesPurchase",
              "PlaceAuctionBid", "SendSearchQuery", "SendBrowseQuery"}
    try:
        tree = _ast.parse(Path(__file__).read_text(encoding="utf-8"))
    except SyntaxError:
        return False
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Attribute) and node.attr in banned:
            return False
        if isinstance(node, _ast.Name) and node.id in banned:
            return False
        if isinstance(node, _ast.Call) and getattr(node.func, "id", "") in banned:
            return False
    return True


def preflight(skip_zone: bool) -> tuple[int, int, Log] | None:
    """前置校验：进程在、前台、角色区可跳过。失败返回 None。"""
    log = Log(LOGDIR / f"ah_session_{datetime.datetime.now():%Y%m%d-%H%M%S}.log")
    log("== ah_session 开始 ==")
    hwnd, pid = find_wow_hwnd()
    if not hwnd or not pid:
        log("FAIL 前置：Wow 进程未找到（GxWindowClass 等三类窗口全无）——安全退出")
        return None
    log(f"OK 前置：pid={pid} hwnd={hwnd:#x}")
    fg = user32.GetForegroundWindow()
    if fg != hwnd:
        log("FAIL 前置：Wow 不在前台（纪律：绝不抢前台）——安全退出，请把游戏切到前台再跑")
        return None
    log("OK 前置：Wow 在前台")
    if not skip_zone:
        # 71542 活体读未重标，暂无可靠「在暴风城」判据（SV 只在登出写、
        # 截图判读未接）。默认跳过或由 --skip-zone-check 显式放行；
        # 这里只做占位记录，不作为失败项。
        log("WARN 区位：在暴风城判据暂缺（待 71542 重标/截图判读接入），仅记录不拦截")
    return hwnd, pid, log


def open_ah(hwnd: int, key: str, log: Log, mode: str = "hw") -> bool:
    """按动作条宏键开 AH。宏位未部署时投递会成功但无效果，
    由就绪等待阶段超时兜底暴露——绝不重试投递（防重复开窗/误触）。
    mode='hw'（默认）：keybd_event 硬件事件（PostMessage 已实证不可靠）；
    mode='post'：原 PostMessage 直投，仅作回退/对照。"""
    if mode == "hw":
        import ah_interact
        try:
            mods, vk = ah_interact.parse_key(key)
        except ah_interact.KeyParseError as e:
            log(f"FAIL 开窗：键名解析失败 {e}")
            return False
        if not ah_interact.foreground_is_wow(hwnd):
            log("FAIL 开窗：Wow 不在前台（纪律：绝不抢焦点）——安全退出")
            return False
        log(f"开窗：keybd_event 键 {key!r}（vk=0x{vk:02X}，AHI_INTERACT 绑定键，"
            "单次不重试；PostMessage 已实证不可靠故弃用）")
        ok = ah_interact.send_key(mods, vk)
        log("OK 开窗：键已发送" if ok else "FAIL 开窗：keybd_event 发送失败")
        return ok
    log(f"开窗：PostMessage 键 {key!r}（回退模式 post；注意该通道对本游戏已实证不可靠）")
    ok = post_key(hwnd, key)
    log("OK 开窗：键已投递" if ok else "FAIL 开窗：键投递失败（vk 不支持？）")
    return ok


def wait_and_monitor(hwnd: int, pid: int, timeout: int, log: Log) -> str:
    """等就绪 + 监控 buyProbe 推进。→ 'done' | 'timeout' | 'livedead'。
    只观察不干预：无任何补发键/点击逻辑（购买由插件状态机自发）。"""
    t0 = time.time()
    reader = live_reader(pid)
    if reader:
        log(f"OK 就绪判据：活体可用 version={reader.get('version')}（监控 steps 增量）")
        last_steps = None
        while time.time() - t0 < timeout:
            lv = live_reader(pid)
            if not lv:
                log("WARN 活体读掉线（L 换槽/掉线？）——转定时模式收尾")
                return "livedead"
            steps = (lv.get("buyProbe") or {}).get("steps")
            # live_scan_version 目前只回 version；steps 增量待 71542 重标后接
            # _find_field 深读。当前以「版本在 + 时窗」为准。
            time.sleep(5)
        log(f"TIMEOUT 硬顶 {timeout}s 到，收窗")
        return "timeout"
    # 定时模式：就绪宽限 + 固定睡满硬顶（无进展信号可观测，静默上限无意义——
    # 见文件头 STEP_QUIET_LIMIT 推演；宁可多守望，也不瞎收窗）
    log(f"WARN 活体读不可用（71542 锚槽未重标）→ 定时模式：宽限 {READY_GRACE}s + "
        f"硬顶 {timeout}s（静默上限活体模式预留，定时模式无信号可判）")
    time.sleep(READY_GRACE)
    log("OK 定时窗开完（插件 BUY 状态机自决；本侧只等）")
    while time.time() - t0 < timeout:
        time.sleep(5)
    log(f"TIMEOUT 定时硬顶 {timeout}s 到，收窗")
    return "timeout"


def close_ah(hwnd: int, log: Log) -> None:
    log("关窗：投递 ESC（VK_ESCAPE=0x1B，单次，不重试）")
    _post_escape(hwnd)


def _post_escape(hwnd: int) -> None:
    vk = 0x1B
    scan = user32.MapVirtualKeyW(vk, 0)
    lp = 1 | (scan << 16)
    user32.PostMessageW(hwnd, _WM_KEYDOWN, vk, lp)
    time.sleep(0.03)
    user32.PostMessageW(hwnd, _WM_KEYUP, vk, lp | 0xC0000000)


def run_archive(log: Log) -> None:
    """ah_price_archive.py --once（存在才调，不存在只记录）。"""
    arc = HERE / "ah_price_archive.py"
    if not arc.exists():
        log(f"SKIP 归档：{arc.name} 不存在（待建），跳过")
        return
    log("归档：调 ah_price_archive.py --once")
    r = subprocess.run([sys.executable, "-X", "utf8", str(arc), "--once"],
                       capture_output=True, text=True, timeout=120)
    log(f"归档完成 rc={r.returncode} tail={(r.stdout or r.stderr).strip()[-200:]!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--key", default=None,
                    help="开 AH 键（AHI_INTERACT 绑定键，实测 SHIFT-F8；"
                         "默认取 recon_ah_binding() 侦察真值，回退 %s）" % DEFAULT_OPEN_KEY)
    ap.add_argument("--open-mode", choices=("hw", "post"), default="hw",
                    help="开窗投键通道：hw=keybd_event 硬件事件（默认，"
                         "PostMessage 已实证不可靠）；post=PostMessage 回退")
    ap.add_argument("--skip-zone-check", action="store_true")
    ap.add_argument("--dry-run", action="store_true",
                    help="零游戏依赖：逐步打印将做什么/依赖是否满足，不落日志不发键")
    args = ap.parse_args(argv)
    if args.dry_run:
        return dry_run(args.key)
    if not args.once:
        print("需要 --once（本脚本只做单次会话编排）")
        return 2
    if args.key is None:
        args.key = recon_ah_binding()["bind_key"] or DEFAULT_OPEN_KEY

    pre = preflight(args.skip_zone_check)
    if pre is None:
        return 1
    hwnd, pid, log = pre
    try:
        if not open_ah(hwnd, args.key, log, mode=args.open_mode):
            return 1
        verdict = wait_and_monitor(hwnd, pid, args.timeout, log)
        close_ah(hwnd, log)
        log(f"收窗完成 verdict={verdict}")
        run_archive(log)
        log("== ah_session 结束 ==")
        return 0 if verdict == "done" else 1
    except Exception as e:  # noqa: BLE001 — 任何异常都安全退出，绝不重复触发
        log(f"FAIL 异常安全退出：{type(e).__name__}: {e}")
        try:
            close_ah(hwnd, log)
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
