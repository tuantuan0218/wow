# -*- coding: utf-8 -*-
"""dot_autopress.py — 战斗中自动施放 DoT/心爆：完全跟随 PBRotate 的 nxt 决策。

══ 口径（2026-12-04 增量92，用户定案）══
  「5 没有痛就补痛；6 噬灵瘟疫没有冷却就打；7 吸血鬼拥抱同理；8 心灵震爆同理」

  = PBRotate.decide() 点名哪个技能，就按对应键。插件本身就是优先级引擎：
    痛(589) → 噬灵瘟疫(2944) → 吸血鬼拥抱(15286) → 心灵震爆(8092)
  且它已内置 GCD 冻结（GCD 中导出 0）、CD 判定、DoT 在位判定（回执账）。

══ 为什么必须跟 nxt 而不是自己判（增量91 铁证）══
  03:46:36 账无痛但 next=0.0（GCD 中，decide 冻结导出 0）→ 旧判据硬按 5
  → 被服务器 GCD 全吞（不挂痛）；03:46:41 next=589.0 才是可按时刻。
  GCD 里抢跑 = 按键被吞 + 1s 内双按浪费。跟着 nxt 按 = 一拍一法术必落地。

══ 真值边界（勿翻案）══
  · 目标光环战斗中全封（GetAuraDataByIndex ERR / harm=None，6563 帧实证）；
  · tgtdots 有假阳性（把「你收到的痛」当你的痛，gt13315 实证）；
  · 痛被驱散/抵抗时回执账虚挂最长 18s（SUCCEEDED 不知道 miss）——本脚本
    按键后 3s 核对账，未上账打 [?]，这是唯一可观测手段。

══ 键映射（bindings-cache.wtf 实证）══
  bind 5 MULTIACTIONBAR6BUTTON1 / 6 ...BUTTON2 / 7 ...BUTTON3 / 8 ...BUTTON4

══ 安全 ══
  · 公共门：probe fresh+src='BPState' / 未死 / combat / has_target /
            frd∈{'0','?'}（非友善；enm 不作门；
            战斗中 UnitIsFriend 已明文实测可用）
  · nxt 不在 SKILL_KEY 里（未知/异常值）→ 不按，不猜。
  · 前台 pid==Wow pid 才按；每键独立冷却；上账核对期间不重按。
  · 只读内存 + 只发按键（CONTRACT.md 铁律五）。

══ 用法 ══
    python -u tools/dot_autopress.py            # 常驻
    python -u tools/dot_autopress.py --dry      # 演练
    python -u tools/dot_autopress.py -w 60      # 跑 60 秒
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

# 技能 → 键（increment 92：完全跟 PBRotate 决策；键位与 bindings-cache.wtf 一致）
SKILL_KEY = {
    589:   ("5", "痛",      0),   # SW:P     → 账段 0
    2944:  ("6", "噬灵瘟疫", 1),   # DP       → 账段 1
    15286: ("7", "吸血鬼拥抱", 2),  # VE       → 账段 2
    8092:  ("8", "心灵震爆", -1),  # MB       → 无账段（直伤）
}

STALE_SEC = 3.0        # state 落后墙钟超过此值 → 视为不可用（probe 挂了/读图中）
COOLDOWN = 1.2         # 单键最小间隔（<GCD，实际节奏由 nxt 变化驱动）
VERIFY_SEC = 3.0       # DoT 按键后账确认窗口（超时打 [?]）
MB_PENDING_SEC = 1.8   # 心爆无账可确认：只盖住 GCD(1.5s)+施法+读延迟，不拖慢节奏


def log(msg):
    line = f'{time.strftime("%H:%M:%S")} {msg}'
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def foreground_is_wow():
    """前台窗口的进程必须是 Wow（pid 判定比 hwnd 相等稳——
    游戏可能有多个窗口/子窗口，句柄比对在高负载跳窗时会误报）。"""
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
    """纯函数：→ (action 或 None, reason)。action = 技能ID（589/2944/15286/8092）。

    ★这是本文件唯一的判断逻辑；改判据只改这里。
    st      = buffprobe_state.json 内容（probe 输出）
    dotsecs = PBRDotSecs 账串（bp_tape.read_ledger 直读）
    nxt     = PBRNextSpellID（插件点名的下一个技能；0=GCD中/决策待定）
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

    if parse_dotsecs(dotsecs or '') is None:
        return None, '账编码异常（跳过，不猜）'

    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    if not nx:
        return None, '插件未点名（nxt=0，GCD 中/决策待定）→ 等'
    hit = SKILL_KEY.get(nx)
    if hit is None:
        return None, f'插件点名未知技能 {nx}（不按，不猜）'

    key, name, seg = hit
    trio = parse_dotsecs(dotsecs)
    if seg >= 0:
        left = trio[seg]
        tail = f'（账剩 {left}s）' if left else '（账无）'
    else:
        tail = ''
    return nx, f'插件点名 {name}({nx}) → 按 {key}{tail}'


def main():
    ap = argparse.ArgumentParser(
        description='战斗中自动施放：跟随 PBRotate nxt 决策（5痛/6瘟疫/7拥抱/8心爆）')
    ap.add_argument('-w', '--watch', type=float, default=0, help='运行秒数，0=常驻')
    ap.add_argument('--dry', action='store_true', help='只打印不按键')
    ap.add_argument('--poll', type=float, default=0.12, help='轮询间隔秒')
    a = ap.parse_args()

    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    try:
        wininput.ensure_input_size()
    except Exception as e:
        log(f'[FAIL] {e}')
        return 2

    log('start 跟随 nxt 决策：5=痛 6=瘟疫 7=拥抱 8=心爆 '
        f'dry={a.dry} poll={a.poll}s')
    t0 = time.time()
    last_press = {}               # 技能ID → ts
    presses = 0
    last_reason = None
    pending = {}                  # 技能ID → (press_ts, 账段)  DoT 上账核对
    gr_box = [None, 0]            # [GlobalReader, pid] 跨拍复用（见 bp_tape）

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        st = read_state()
        dotsecs, nxt, _harm = read_ledger(gr_box)
        skill, why = decide(st, dotsecs, nxt)
        if why != last_reason:
            log(('  ✓ ' if skill else '  · ') + why)
            last_reason = why

        # DoT 上账核对：按键后 VERIFY_SEC 内账应有值，否则打 [?]（可观测 miss）
        # ★seg<0 = 心爆（无账段）→ 跳过账核对，仅由 pending 做防重按卫
        trio = parse_dotsecs(dotsecs or '')
        for sid in list(pending):
            pts, seg = pending[sid]
            # ★超时窗口按 seg 区分：DoT = VERIFY_SEC（有 [OK] 早退路径，不受影响）；
            #   心爆 seg=-1 没有账可早退，若用 3.0s 会把 GCD 1.5s 的节奏压成 3s
            #   （插件每个 GCD 都点名 8092，白白浪费一半输出）。用 1.8s 刚好
            #   盖住 GCD+施法+读延迟。
            limit = VERIFY_SEC if seg >= 0 else MB_PENDING_SEC
            if seg >= 0 and trio and trio[seg] > 0:
                log(f'  [OK] {SKILL_KEY[sid][1]} 已上账 {trio[seg]}s')
                del pending[sid]
            elif time.time() - pts > limit:
                if seg >= 0:
                    log(f'  [?] {SKILL_KEY[sid][1]} 按后 {VERIFY_SEC:.0f}s 账仍缺'
                        '（miss/驱散/GCD？）')
                del pending[sid]

        if skill and time.time() - last_press.get(skill, -1e18) >= COOLDOWN \
                and skill not in pending:      # 上账确认中不重按
            key, name, seg = SKILL_KEY[skill]
            if a.dry:
                log(f'  [DRY] 应当按 {key}（{name}）')
                last_press[skill] = time.time()
            elif not foreground_is_wow():
                log('  ! 游戏不在前台，跳过（不抢焦点）')
                last_reason = None      # 下拍重评，避免刷屏
            elif wininput.press_vk(VK[key]):
                presses += 1
                last_press[skill] = time.time()
                log(f'  [PRESS] #{presses} 按 {key}（{name}）')
                # ★无条件登记 pending（含心爆 seg=-1）：nxt 不随按键即时变化，
                # 光靠 1.2s 冷却会在 nxt 仍指同一技能时重按（#24/#25 前车之鉴）。
                pending[skill] = (time.time(), seg)
            else:
                log('  [FAIL] SendInput 未投递（检查 INPUT 尺寸/权限）')
                last_reason = None
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次')
    return 0


if __name__ == '__main__':
    sys.exit(main())
