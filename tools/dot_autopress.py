# -*- coding: utf-8 -*-
"""dot_autopress.py — 战斗中自动补 DoT：账无痛→按5(痛)；账有痛+瘟疫缺→按6(噬灵瘟疫)。

══ 决策口径（2026-12-03 定案 + 2026-12-04 增量90）══
真值来源只用 **PBRDotSecs 回执账**（HANDOFF 已验证：SUCCEEDED 记账 /
FAILED 清账 / oocVerify 脱战校正），**不读目标光环**：
  · 战斗中 GetAuraDataByIndex 全抛 ERR（2269+ 帧实测）；
  · 脱战对野怪 target 也读不到（harm=None 抛错 + tfilter=0）；
  · 更危险的是假阳性——打会施「痛/鞭笞」的怪时，收到你身上的同名 debuff
    会被置成 tgtdots[589]=True → 误报"痛已在身"从而跳过施痛。
    （gt 13315 实证，见 current.md「假阳性地雷」）

══ 触发条件（两规则独立，公共门全过才按）══
  公共门：probe fresh+src='BPState' / 未死 / combat / has_target /
          frd∈{'0','?'}（非友善；enm 不作门） / 账编码合法
  规则A（按5=痛）：账痛段==00 且 nxt==589
    ★跟插件决策走，不自己抢跑：decide() 在 GCD 中导出 0，此时按键会被
    服务器吞掉（03:46:36-40 实测连按不落地）＝「反应慢/不挂痛」真因。
    nxt=589 = GCD 已结束且插件判定缺痛，此刻按必落地；挂上后 nxt 自动
    变 2944，天然不重复（12-04 03:46:40-41 双按 #24/#25 实证旧法浪费）。
    ★nxt==589 仍要放行的原因不变：PBRotate 只导出决策不施法。
  规则B（按6=噬灵瘟疫）：账痛段>0（用户口径：目标身上有痛）且账瘟段==00
    且 nxt==2944
    瘟疫 24s CD=24s 持续，账瘟段>0 即 CD 未好/在位，自动停按；
    插件 decide() 本就优先 痛→瘟疫→拥抱，nxt=2944 与本规则天然对齐。

══ 判定可信度（对用户的诚实说明）══
  战斗中目标 aura 通道全封（ERR/harm=None），痛真值只有回执账。
  账的已知盲区：痛被驱散/抵抗时账虚挂最长 18s（SUCCEEDED 不知道 miss）。
  本脚本每次按键后 3s 内核对账是否上账，未上账打 [?] 日志（可观测）。

══ 冷却与安全 ══
  · 每键独立冷却（5→1.5s，6→2.5s≈GCD+余量），防掉帧时连发。
  · 只在**前台确实是游戏窗口**时按，避免把数字打进别的程序。
  · 只读内存 + 只发按键：无写内存、无注入（CONTRACT.md 铁律五）。
  · 账编码异常（非 6 位数字）→ 本拍跳过，不猜。

══ 用法 ══
    python -u tools/dot_autopress.py              # 常驻
    python -u tools/dot_autopress.py --dry        # 只打印不按键（演练）
    python -u tools/dot_autopress.py -w 60        # 跑 60 秒
    python -u tools/dot_autopress.py --key 5 --key6 6   # 换键
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import wininput                     # SendInput 硬件级发键（40B INPUT，已自检）
# ★账编码解析：用 dot_check.parse_dotsecs（接受 6 位数字串，已验证）——
#   pixelbridge.parse_dotsecs 是 OCR 管线的 int 版（传字符串恒返 None），勿误用。
from dot_check import parse_dotsecs
from bp_tape import read_ledger, wow_pid  # 账直读（pbread + 节点缓存，已验证）

STATE = os.path.join(HERE, 'buffprobe_state.json')
LOG = os.path.join(HERE, 'dot_autopress.log')

user32 = ctypes.windll.user32
WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")

VK = {
    "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39, "0": 0x30,
}

STALE_SEC = 3.0        # state 落后墙钟超过此值 → 视为不可用（probe 挂了/读图中）
COOLDOWN = {"5": 1.5, "6": 2.5}   # 每键独立冷却（≈GCD+余量）
PAIN_INDEX = 0         # PBRDotSecs 前两位 = 暗言术：痛
PLAGUE_INDEX = 1       # 中两位 = 噬灵瘟疫（2944）
PAIN_ID = 589
PLAGUE_ID = 2944
VERIFY_SEC = 3.0       # 按键后账确认窗口（超时打 [?]）


def log(msg):
    line = f'{time.strftime("%H:%M:%S")} {msg}'
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def find_wow():
    for cls in WOW_CLASSES:
        h = user32.FindWindowW(cls, None)
        if h:
            return h
    return None


def foreground_is_wow(hwnd=None):
    """只在游戏确实在前台时按键：前台窗口的进程必须是 Wow。
    （pid 判定比 hwnd 相等稳：游戏可能有多窗口/子窗口，句柄比对会误报）"""
    fg = user32.GetForegroundWindow()
    if not fg:
        return False
    pid = ctypes.wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    return pid.value == (wow_pid() or -1)


def read_state():
    """→ dict 或 None（原子写容忍：读失败/半写直接跳过本拍）"""
    for _ in range(2):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            time.sleep(0.03)
    return None


def decide(st, dotsecs=None, nxt=None, now=None):
    """纯函数：→ (action 或 None, reason)。action ∈ {'5','6'}。

    ★这是本文件唯一的判断逻辑；改判据只改这里。
    st      = buffprobe_state.json 内容（probe 输出）
    dotsecs = PBRDotSecs 账串（bp_tape.read_ledger 直读）
    nxt     = PBRNextSpellID（插件决策；None/0=无建议）
    """
    now = time.time() if now is None else now
    if not st:
        return None, '无 state'
    age = now - (st.get('wall_ts') or 0)
    if age > STALE_SEC:
        return None, f'state 陈旧 {age:.1f}s'
    if not st.get('fresh'):
        return None, 'fresh=False'
    if st.get('src') != 'BPState':
        return None, f"数据源是 {st.get('src')}（非 BPState，兜底源不可信）"
    if st.get('dead'):
        return None, '玩家死亡'
    if not st.get('combat'):
        return None, '脱战'
    if not st.get('has_target'):
        return None, '无目标'

    frd = st.get('frd')
    if frd == '1':
        return None, '友善目标（不上 DoT）'
    if frd not in ('0', '?'):
        return None, f'目标门不可用 frd={frd!r}（v12 未生效？）'

    trio = parse_dotsecs(dotsecs or '')
    if trio is None:
        return None, '账编码异常（跳过，不猜）'
    pain, plague, _embrace = trio

    nx = int(nxt) if isinstance(nxt, (int, float)) else None

    # 规则A：账无痛 → 按5，但只在插件要痛(nxt=589)时。
    # nxt=0 = GCD 中/决策待定（decide() 冻结导出）——此刻按键会被吞，等。
    if pain == 0:
        if nx != PAIN_ID:
            return None, f'账无痛但插件未要痛（nxt={nxt}，GCD 中/待定）→ 等'
        return '5', '账无痛 + 插件要痛(589) → 补痛'

    # 规则B：账有痛 + 瘟疫缺 → 按6，同样只在插件要瘟疫(nxt=2944)时。
    if plague == 0:
        if nx != PLAGUE_ID:
            return None, f'账有痛瘟缺但插件未要瘟疫（nxt={nxt}）→ 等'
        return '6', f'账有痛（剩 {pain}s）+ 瘟疫缺 + 插件要瘟疫 → 按6'

    return None, f'账痛 {pain}s 瘟疫 {plague}s（都在位）'


def main():
    ap = argparse.ArgumentParser(
        description='战斗中自动补 DoT：无痛按5(痛)；有痛瘟疫缺按6(噬灵瘟疫)')
    ap.add_argument('--key', default='5', help='痛的键（默认 5 = MULTIACTIONBAR6BUTTON1）')
    ap.add_argument('--key6', default='6', help='噬灵瘟疫的键（默认 6 = MULTIACTIONBAR6BUTTON2）')
    ap.add_argument('-w', '--watch', type=float, default=0, help='运行秒数，0=常驻')
    ap.add_argument('--dry', action='store_true', help='只打印不按键')
    ap.add_argument('--poll', type=float, default=0.15, help='轮询间隔秒')
    a = ap.parse_args()

    vks = {}
    for label, k in (('5', a.key), ('6', a.key6)):
        vk = VK.get(k)
        if vk is None:
            log(f'[FAIL] 未知按键 {k!r}（{label}）')
            return 2
        vks[label] = vk
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    try:
        wininput.ensure_input_size()
    except Exception as e:
        log(f'[FAIL] {e}')
        return 2

    log(f'start keys=5:{a.key}(0x{vks["5"]:X}) 6:{a.key6}(0x{vks["6"]:X}) dry={a.dry} poll={a.poll}s')
    t0 = time.time()
    last_press = {}               # key → ts（每键独立冷却）
    presses = 0
    last_reason = None
    pending = {}                  # key → (press_ts, expect_idx)  上账核对
    gr_box = [None, 0]            # [GlobalReader, pid] 跨拍复用（见 bp_tape）

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        st = read_state()
        dotsecs, nxt, _harm = read_ledger(gr_box)
        action, why = decide(st, dotsecs, nxt)
        if why != last_reason:
            log(('  ✓ ' if action else '  · ') + why)
            last_reason = why

        # 上账核对：按键后 VERIFY_SEC 内账应有值，否则打 [?]（可观测「能不能判断」）
        trio = parse_dotsecs(dotsecs or '')
        for k in list(pending):
            pts, idx = pending[k]
            if trio and trio[idx] > 0:
                log(f'  [OK] 按{k}后账上账 {trio[idx]}s')
                del pending[k]
            elif time.time() - pts > VERIFY_SEC:
                log(f'  [?] 按{k}后 {VERIFY_SEC:.0f}s 账仍缺（miss/驱散/GCD？）')
                del pending[k]

        if action and time.time() - last_press.get(action, -1e18) >= COOLDOWN[action] \
                and action not in pending:   # ★上账确认中不重按（防双按 #24/#25）
            if a.dry:
                log(f'  [DRY] 应当按 {a.key if action == "5" else a.key6}')
                last_press[action] = time.time()
            elif not foreground_is_wow():
                log('  ! 游戏不在前台，跳过（不抢焦点）')
                last_reason = None      # 下拍重评，避免刷屏
            elif wininput.press_vk(vks[action]):
                presses += 1
                last_press[action] = time.time()
                keyname = a.key if action == '5' else a.key6
                label = '痛' if action == '5' else '瘟疫'
                log(f'  [PRESS] #{presses} 按 {keyname}（{label}）')
                pending[action] = (time.time(),
                                   PAIN_INDEX if action == '5' else PLAGUE_INDEX)
            else:
                log('  [FAIL] SendInput 未投递（检查 INPUT 尺寸/权限）')
                last_reason = None
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次')
    return 0


if __name__ == '__main__':
    sys.exit(main())
