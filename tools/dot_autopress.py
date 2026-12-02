# -*- coding: utf-8 -*-
"""dot_autopress.py — 自动补痛：战斗中 + 非友善目标 + 账里没痛 → 按 5。

══ 决策口径（2026-12-03 定案，见 .longtask/current.md）══
真值来源只用 **PBRDotSecs 回执账**（HANDOFF 里已验证：SUCCEEDED 记账 /
FAILED 清账 / oocVerify 脱战校正），**不读目标光环**：
  · 战斗中 GetAuraDataByIndex 全抛 ERR（2269+ 帧实测）；
  · 脱战对野怪 target 也读不到（harm=None 抛错 + tfilter=0）；
  · 更危险的是假阳性——打会施「痛/鞭笞」的怪时，收到你身上的同名 debuff
    会被置成 tgtdots[589]=True → 误报"痛已在身"从而跳过施痛。
    （gt 13315 实证，见 current.md「假阳性地雷」）

══ 触发条件（全部满足才按 5）══
  1. probe fresh 且 src='BPState'（数据源健康，不是兜底）
  2. combat == True
  3. has_target == True
  4. 目标门：frd == '0'（非友善）
     v12 语义：「除了友善都需要判断」。frd='1' 友善→跳过；'?' 保守→判断；
     '-' 无目标→跳过。
     ★enm 不能当门：活跃战斗中也见过 enm='0'（reaction 语义，中立怪被攻击
     未必翻敌对）。frd 直接问「是不是友方」，语义正交且实战已验（'0'/'1' 两态）。
  5. 账：PBRDotSecs 前两位（痛）== 00
     ★不用 tseen/tgtdots —— 假阳性会把"收到的痛"当成"你的痛"。
  6. PBRNextSpellID == 0
     PBRotate 决策层明确说"此刻不该打技能"时不插手（尊重插件自己的 GCD/
     蓝量/心爆窗口判断，它比外部脚本更懂优先级）。

══ 冷却与安全 ══
  · COOLDOWN 秒内不重复按（默认 1.5s ≈ GCD），防止掉帧时连发。
  · 只在**前台确实是游戏窗口**时按（复用 press_macro.foreground_is_wow 的思路），
    避免把 "5" 打进别的程序。
  · 只读内存 + 只发按键：无写内存、无注入（CONTRACT.md 铁律五）。
  · 账编码异常（非 6 位数字）→ 本拍跳过，不猜。

══ 用法 ══
    python -u tools/dot_autopress.py              # 常驻
    python -u tools/dot_autopress.py --dry        # 只打印不按键（演练）
    python -u tools/dot_autopress.py -w 60        # 跑 60 秒
    python -u tools/dot_autopress.py --key 5      # 换键（默认 5）
"""
from __future__ import annotations

import argparse
import ctypes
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
COOLDOWN = 1.5         # 两次按键最小间隔（≈GCD）
PAIN_INDEX = 0         # PBRDotSecs 前两位 = 暗言术：痛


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


def foreground_is_wow(hwnd):
    """只在游戏确实在前台时按键，避免把数字打进别的窗口。"""
    return bool(hwnd) and user32.GetForegroundWindow() == hwnd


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
    """纯函数：→ (是否按, 原因)。便于单测，不碰 IO。

    ★这是本文件唯一的判断逻辑；改判据只改这里。
    st      = buffprobe_state.json 内容（probe 输出）
    dotsecs = PBRDotSecs 账串（bp_tape.read_ledger 直读）
    nxt     = PBRNextSpellID
    """
    now = time.time() if now is None else now
    if not st:
        return False, '无 state'
    age = now - (st.get('wall_ts') or 0)
    if age > STALE_SEC:
        return False, f'state 陈旧 {age:.1f}s'
    if not st.get('fresh'):
        return False, 'fresh=False'
    if st.get('src') != 'BPState':
        return False, f"数据源是 {st.get('src')}（非 BPState，兜底源不可信）"
    if st.get('dead'):
        return False, '玩家死亡'
    if not st.get('combat'):
        return False, '脱战'
    if not st.get('has_target'):
        return False, '无目标'

    frd = st.get('frd')
    if frd == '1':
        return False, '友善目标（不上痛）'
    if frd not in ('0', '?'):
        return False, f'目标门不可用 frd={frd!r}（v12 未生效？）'

    trio = parse_dotsecs(dotsecs or '')
    if trio is None:
        return False, '账编码异常（跳过，不猜）'
    if trio[PAIN_INDEX] > 0:
        return False, f'账里有痛（剩 {trio[PAIN_INDEX]}s）'

    if nxt not in (None, 0):
        return False, f'插件要求先打 {nxt}（尊重决策层）'

    return True, '战斗中 + 非友善 + 账无痛 → 补痛'


def main():
    ap = argparse.ArgumentParser(description='自动补痛：战斗中非友善目标无痛时按 5')
    ap.add_argument('--key', default='5', help='要按的键（默认 5 = MULTIACTIONBAR6BUTTON1）')
    ap.add_argument('-w', '--watch', type=float, default=0, help='运行秒数，0=常驻')
    ap.add_argument('--dry', action='store_true', help='只打印不按键')
    ap.add_argument('--poll', type=float, default=0.25, help='轮询间隔秒')
    a = ap.parse_args()

    vk = VK.get(a.key)
    if vk is None:
        log(f'[FAIL] 未知按键 {a.key!r}')
        return 2
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    try:
        wininput.ensure_input_size()
    except Exception as e:
        log(f'[FAIL] {e}')
        return 2

    log(f'start key={a.key} vk=0x{vk:X} dry={a.dry} poll={a.poll}s')
    t0 = time.time()
    last_press = -1e18
    presses = 0
    last_reason = None
    gr_box = [None, 0]              # [GlobalReader, pid] 跨拍复用（见 bp_tape）

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        st = read_state()
        dotsecs, nxt, _harm = read_ledger(gr_box)
        ok, why = decide(st, dotsecs, nxt)
        if why != last_reason:
            log(('  ✓ ' if ok else '  · ') + why)
            last_reason = why
        if ok and time.time() - last_press >= COOLDOWN:
            hwnd = find_wow()
            if a.dry:
                log('  [DRY] 应当按 %s' % a.key)
                last_press = time.time()
            elif not foreground_is_wow(hwnd):
                log('  ! 游戏不在前台，跳过（不抢焦点）')
                last_reason = None      # 下拍重评，避免刷屏
            elif wininput.press_vk(vk):
                presses += 1
                last_press = time.time()
                log(f'  [PRESS] #{presses} 按 {a.key}')
            else:
                log('  [FAIL] SendInput 未投递（检查 INPUT 尺寸/权限）')
                last_reason = None
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次')
    return 0


if __name__ == '__main__':
    sys.exit(main())
