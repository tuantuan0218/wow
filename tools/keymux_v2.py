#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""keymux_v2.py — 发键注册表 v2（五方统一互斥闸）
规格：docs/plan/2026-12-27-纯视觉重构/keymux-unify.md
协议：tools/keymux.json  {"v":2,"entries":[{pid,chan,prio,purpose,t,window,hb,tag}], "pid":<mirror>,"t":<mirror>}
原则：账本非锁——协调层永不阻塞、永不死锁、写失败静默；fail-closed 聊天闸；独占窗心跳租约。
兼容：v1 free()/stamp() 语义保留（prio 映射：stamp→prio1 combat；free→prio2 keeper 视角）。
优先级：0=AH 真钱独占窗 1=战斗轮转 2=补buff 3=工具/bridge/AHK；同级互让 window 秒。
"""
from __future__ import annotations
import ctypes, json, os, sys, time
from pathlib import Path

GRACE = 5.0          # 按键条目宽限秒
HB_TTL = 6.0         # 独占窗心跳存活秒
DEFAULT_WINDOW = 1.4 # GCD 口径
_REG = Path(os.environ.get("KEYMUX_PATH", str(Path(__file__).with_name("keymux.json"))))
_LOG = Path(os.environ.get("KEYMUX_LOG", str(_REG.with_name("keymux.log"))))


def _alive(pid: int) -> bool:
    """探活：探不动当活（宁可多让路，v1 口径）。"""
    if not pid or pid <= 0:
        return False
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return True
    try:
        code = ctypes.c_ulong()
        if k32.GetExitCodeProcess(h, ctypes.byref(code)):
            return code.value == 259  # STILL_ACTIVE
        return True
    finally:
        k32.CloseHandle(h)


def _read() -> dict:
    try:
        d = json.loads(_REG.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _write(reg: dict) -> None:
    tmp = _REG.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(reg, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, _REG)


def _prune(reg: dict, now: float) -> dict:
    keep = []
    for e in reg.get("entries", []):
        try:
            pid = int(e.get("pid", 0))
            prio = int(e.get("prio", 3))
        except Exception:
            continue
        if pid == os.getpid():
            keep.append(e); continue
        if not _alive(pid):
            continue
        win = float(e.get("window") or DEFAULT_WINDOW)
        hb = e.get("hb") or 0
        ttl = (HB_TTL + GRACE) if prio == 0 else (win + GRACE)
        if now - max(float(e.get("t") or 0), float(hb)) > ttl:
            continue
        keep.append(e)
    reg["entries"] = keep
    return reg


def km_stamp(chan: str = "keybd", prio: int = 3, purpose: str = "misc",
             window: float = DEFAULT_WINDOW, hb: float | None = None) -> None:
    """upsert 本进程条目 + v1 兼容镜像；写前顺手 pruner；失败静默。"""
    now = time.time()
    reg = _prune(_read(), now)
    me = {"pid": os.getpid(), "chan": chan, "prio": int(prio), "purpose": purpose,
          "t": now, "window": float(window), "hb": hb, "tag": ""}
    reg["entries"] = [e for e in reg.get("entries", []) if int(e.get("pid", 0)) != os.getpid()] + [me]
    reg["v"] = 2
    reg["pid"] = os.getpid()   # ★v1 兼容镜像：最近发键者
    reg["t"] = now
    try:
        _write(reg)
    except Exception:
        pass


def km_free(prio: int = 3) -> tuple[bool, str]:
    """→ (ok, reason)：更高/同级新鲜条目在窗内则让路（同级超窗不拦）。"""
    now = time.time()
    reg = _read()
    for e in reg.get("entries", []):
        try:
            pid, eprio = int(e.get("pid", 0)), int(e.get("prio", 3))
        except Exception:
            continue
        if pid == os.getpid() or not _alive(pid):
            continue
        win = float(e.get("window") or DEFAULT_WINDOW)
        hb = float(e.get("hb") or 0)
        fresh = (now - hb) < HB_TTL if eprio == 0 else (now - float(e.get("t") or 0)) < (win + GRACE)
        if not fresh:
            continue
        if eprio < prio:
            return False, f"yield→{e.get('purpose','?')}(pid{pid},prio{eprio})"
        if eprio == prio and (now - float(e.get("t") or 0)) < win:
            return False, f"peer-spacing(pid{pid})"
    return True, ""


def km_wait_free(prio: int = 3, timeout: float = 2.0, poll: float = 0.2,
                 degrade_after: dict | None = None) -> tuple[bool, str]:
    """带超时的轮询让路；非独占阻塞连续 N 次后降级直发（防饿死）；独占窗内硬拒。"""
    degrade_after = degrade_after or {2: 3, 3: 2}
    ddl, fails = time.time() + timeout, 0
    last = ""
    while time.time() < ddl:
        ok, why = km_free(prio)
        if ok:
            return True, why
        last = why
        if why.startswith("yield→") and ",prio0" in why:
            _log("refuse-exclusive", prio, why)
            return False, "refuse-exclusive"      # 真钱窗内绝不直发
        fails += 1
        time.sleep(poll)
    if fails >= degrade_after.get(prio, 2):
        _log("degrade-direct-send", prio, last)
        return True, "degraded"
    _log("refuse-timeout", prio, last)
    return False, "refuse-timeout"


# ---------- 聊天框污染闸（真值 A 插件 CHAT 格 / 真值 B 像素特征；fail-closed） ----------
_CHAT_PROVIDER = None  # 可注入：Callable[[], tuple[bool|None, float]] → (chat_open?, ts)；None=未知
_unknown_streak = 0


def set_chat_provider(fn) -> None:
    global _CHAT_PROVIDER
    _CHAT_PROVIDER = fn


def km_chat_gate() -> tuple[bool, str]:
    """→ (ok_to_send, reason)。读不到真值 → fail-closed（宁不补不被污染）。"""
    global _unknown_streak
    if _CHAT_PROVIDER is None:
        if os.environ.get("KEYMUX_CHAT_FAIL_OPEN") == "1":
            return True, "fail-open(no-provider)"
        _unknown_streak += 1
        return False, "truth-unavailable(no-provider)"
    try:
        chat_open, ts = _CHAT_PROVIDER()
    except Exception:
        chat_open, ts = None, 0.0
    if chat_open is not None and (time.time() - float(ts or 0)) < 1.0:
        _unknown_streak = 0
        return (not chat_open), "provider"
    if os.environ.get("KEYMUX_CHAT_FAIL_OPEN") == "1":
        return True, "fail-open(stale)"
    _unknown_streak += 1
    return False, "truth-unavailable(stale)"


# ---------- AH 真钱独占窗（prio0 会话租约：心跳 + hard_cap + finally end） ----------
class ExclusiveSession:
    def __init__(self, purpose: str = "ah-session", hard_cap: float = 320.0):
        self.purpose, self.hard_cap = purpose, float(hard_cap)
        self._stop = False

    def __enter__(self):
        import threading
        self._hb_evt = threading.Event()
        def beat():
            while not self._hb_evt.wait(2.0):
                if time.time() > self._t0 + self.hard_cap:
                    break  # hard_cap 硬顶：租约到期，心跳停发（窗口自然过期）
                km_stamp(chan="keybd", prio=0, purpose=self.purpose, hb=time.time())
        self._t0 = time.time()
        km_stamp(chan="keybd", prio=0, purpose=self.purpose, window=self.hard_cap, hb=self._t0)
        import threading as _t
        self._hb = _t.Thread(target=beat, daemon=True); self._hb.start()
        _log("session-begin", 0, self.purpose)
        return self

    def heartbeat(self):
        km_stamp(chan="keybd", prio=0, purpose=self.purpose, hb=time.time())

    def __exit__(self, *exc):
        self._hb_evt.set()
        try:  # end：清掉自己那条
            reg = _read()
            reg["entries"] = [e for e in reg.get("entries", []) if int(e.get("pid", 0)) != os.getpid()]
            _write(reg)
        except Exception:
            pass
        _log("session-end", 0, f"{self.purpose} exc={exc[0] if exc[0] else 'none'}")
        return False


def _log(event: str, prio: int, detail: str) -> None:
    try:
        line = json.dumps({"ts": time.time(), "pid": os.getpid(), "prio": prio,
                           "event": event, "detail": detail[:200]}, ensure_ascii=False)
        with open(_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ---------- v1 兼容壳（现有调用方零改动） ----------
def free(window: float = DEFAULT_WINDOW):
    """v1 语义：keeper 发键前让路门。返回 (ok, reason) 或 bool（按 v1 调用方习惯返回 bool）。"""
    ok, _ = km_free(2)
    return ok


def stamp():
    """v1 语义：发键后登记。"""
    km_stamp(chan="keybd", prio=1, purpose="combat")


# ---------- kmcli（AHK / bridge 等非 python 方的命令行闸口） ----------
def _cli(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: kmcli free|stamp|chat|session-begin|session-hb|session-end [--prio N] [--chan C] [--purpose P] [--window S]")
        return 3
    cmd = argv[1]
    opt = {}
    for i, a in enumerate(argv):
        if a.startswith("--"):
            opt[a[2:]] = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else ""
    if cmd == "free":
        ok, why = km_free(int(opt.get("prio", 3)))
        print(("FREE" if ok else "YIELDED") + f" {why}")
        return 0 if ok else 1
    if cmd == "stamp":
        km_stamp(chan=opt.get("chan", "keybd"), prio=int(opt.get("prio", 3)),
                 purpose=opt.get("purpose", "cli"), window=float(opt.get("window", DEFAULT_WINDOW) or DEFAULT_WINDOW))
        print("STAMPED")
        return 0
    if cmd == "chat":
        ok, why = km_chat_gate()
        print(("CHAT_CLOSED" if ok else "CHAT_OPEN_OR_UNKNOWN") + f" {why}")
        return 0 if ok else 1
    if cmd == "session-begin":
        s = ExclusiveSession(purpose=opt.get("purpose", "ah-session"),
                             hard_cap=float(opt.get("hard-cap", 320) or 320))
        Path(str(_REG) + ".session").write_text(str(os.getpid()), encoding="utf-8")
        s.__enter__()
        print("SESSION_BEGIN")
        return 0
    if cmd == "session-hb":
        km_stamp(chan="keybd", prio=0, purpose=opt.get("purpose", "ah-session"), hb=time.time())
        print("HB")
        return 0
    if cmd == "session-end":
        try:
            reg = _read()
            reg["entries"] = [e for e in reg.get("entries", []) if int(e.get("pid", 0)) != os.getpid()]
            _write(reg)
            Path(str(_REG) + ".session").unlink(missing_ok=True)
        except Exception:
            pass
        print("SESSION_END")
        return 0
    print(f"unknown cmd {cmd}")
    return 3


if __name__ == "__main__":
    sys.exit(_cli(sys.argv))
