# -*- coding: utf-8 -*-
"""dot_scheduler.py — 盲排施法：按 CD 由长到短排队（拥抱 → 瘟疫 → 痛 → 心爆）。

══ 用户口径（2026-12-04 增量97）══
  「身上没有痛你就排着打，打 CD 最长的技能就完事了」
  = 不抱着「先精确判定痛」不放，按固定优先级一路往下打，谁 CD 长谁上。

══ 痛的规则（为什么叫「盲排」）══
  痛(589) 在目标身上有没有，本服**无法判定**（四条路全实测封死，2026-12-04）：
    ① BPState tseen 逐索引 → 战斗中全 ERR；
    ② C_UnitAuras.GetUnitAuras 批量 → 战斗中同样抛错；
    ③ C_CooldownViewer(CdVProbe) → 无目标时仍返回 hasAura=1，不反映目标；
    ④ flash_runscript 注入 Lua → .rdata/.text 写保护硬拒（门１界槽不可写）。
  所以痛只能退回「回执账」这个弱判据：
    · 账痛段 == 00 → 打（账空是确定的「缺」，可以放心补）
    · 账痛段 > 0  → 跳过（账里已经有它；最坏情况：被驱散后账仍虚挂
      最长 24s，即最多 24s 不重补——这个代价可接受）
  ★「盲排」指的是**不追求痛的真值**，而不是「无脑每拍都按痛」。

══ 排队规则 ══
  队列按「CD 从长到短」固定排序（长 CD 先上，避免长 CD 技能被短 CD 抢占
  GCD 而一直排不上）：
    1. 拥抱   15286  cd=30s（CD 最长 → 最先）
    2. 瘟疫   2944   cd=24s
    3. 痛     589    cd=0，账空则补
    4. 心爆   8092   cd=0（填充，GCD 可用就打）
  ★注意：这个顺序与 PBRotate 内建的 prioritize（痛→瘟疫→拥抱）相反——
  用户口径是「CD 长的先」，不是「插件默认顺序」。
  「可放」判据：
    · 拥抱/瘟疫：账对应段 == 0（cd == 持续时间，账即 CD 真值）
    · 痛：账段 == 0（同上，账空=确定缺）
    · 心爆：只看 GCD（插件 nxt!=0 表示 GCD 已过）
  每打一发后天然进入 GCD，下一个 GCD 周期再排下一发 —— 一拍一法术。

══ 安全 ══
  · 公共门：probe fresh+src=BPState / 未死 / combat / has_target /
            **frd == '0'**（只认确定非友善；'?' 友善性未知时不自动打
            伤害 DoT，'-' 无目标也不动）
  · 前台 pid==Wow pid 才按。
  · 连续 2 次「按了但账没上」→ 退避 20s 并告警（04:19 连按 9 次全失败的教训）。
  · 只读内存 + 只发按键（CONTRACT.md 铁律五）。

══ 用法 ══
    python -u tools/dot_scheduler.py            # 常驻
    python -u tools/dot_scheduler.py --dry      # 演练
    python -u tools/dot_scheduler.py -w 60      # 跑 60 秒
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

import wininput
from dot_check import parse_dotsecs
from bp_tape import read_ledger, wow_pid

STATE = os.path.join(HERE, 'buffprobe_state.json')
LOG = os.path.join(HERE, 'dot_scheduler.log')

user32 = ctypes.windll.user32

VK = {
    "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39, "0": 0x30,
}

# 队列：按 CD 由长到短（长 CD 先上，防被短 CD 抢 GCD）
# tid: 技能ID  key: 按键  seg: 账段（-1=无账段）  cd: 名义 CD 秒
QUEUE = [
    (15286, "7", "吸血鬼拥抱", 2, 30),   # CD 最长 → 最先
    (2944,  "6", "噬灵瘟疫",  1, 24),
    (589,   "5", "痛",       0,  0),     # 无真 CD：账空则补
    (8092,  "8", "心灵震爆", -1,  0),     # 填充
]

STALE_SEC = 3.0
COOLDOWN = 1.2          # 单键最小间隔（< GCD，实际节奏由排队驱动）
VERIFY_SEC = 3.0        # DoT 上账确认窗口
MB_PENDING_SEC = 1.8    # 心爆无账可确认：只盖 GCD+施法
FAIL_BACKOFF_AFTER = 2
FAIL_BACKOFF_SEC = 20.0


def log(msg):
    line = f'{time.strftime("%H:%M:%S")} {msg}'
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def foreground_is_wow():
    fg = user32.GetForegroundWindow()
    if not fg:
        return False
    pid = ctypes.wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
    return pid.value == (wow_pid() or -1)


def read_state():
    for _ in range(2):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            time.sleep(0.03)
    return None


def decide(st, dotsecs=None, nxt=None, now=None):
    """→ (下一发技能ID 或 None, 原因)。按 QUEUE 顺序取第一个可放的。

    ★纯函数，不碰 IO，便于单测。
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
        return None, f"数据源 {st.get('src')}（非 BPState）"
    if st.get('dead'):
        return None, '玩家死亡'
    if not st.get('combat'):
        return None, '脱战'
    if not st.get('has_target'):
        return None, '无目标'
    frd = st.get('frd')
    if frd == '1':
        return None, '友善目标'
    if frd != '0':
        # ★2026-12-04 收紧：自动按键器对「友善性未知」的目标打伤害 DoT 有风险，
        # 只认 frd=='0'（确定非友善）。'?'（secret 读失败）/'-'（无目标）一律不动。
        return None, f'友善性未知 frd={frd!r}（自动施法只对确定非友善目标）'

    trio = parse_dotsecs(dotsecs or '')
    if trio is None:
        return None, '账编码异常（跳过，不猜）'

    # GCD：插件点名了具体技能 = GCD 已过；nxt==0 = GCD 中/决策待定
    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    gcd_busy = nx in (None, 0)

    for tid, key, name, seg, cd in QUEUE:
        if seg >= 0:
            if trio[seg] > 0:
                continue                      # 还在 CD / 账里已有
            if gcd_busy:
                continue                      # DoT 要等 GCD
            if tid == 589:
                return tid, f'{name} 账空 → 按 {key}（账空=确定缺）'
            return tid, f'{name} CD 好 → 按 {key}'
        else:
            if gcd_busy:
                continue
            return tid, f'{name} GCD 可用 → 按 {key}'

    return None, f'队列全在 CD/等 GCD（账 {trio[0]}/{trio[1]}/{trio[2]}）'


def main():
    ap = argparse.ArgumentParser(description='盲排施法：按 CD 由长到短（拥抱→瘟疫→痛→心爆）')
    ap.add_argument('-w', '--watch', type=float, default=0)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--poll', type=float, default=0.12)
    a = ap.parse_args()

    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    try:
        wininput.ensure_input_size()
    except Exception as e:
        log(f'[FAIL] {e}')
        return 2

    log('start 队列: ' + ' → '.join(f"{q[2]}({q[1]})" for q in QUEUE)
        + f'  dry={a.dry} poll={a.poll}s')
    t0 = time.time()
    last_press = {}
    presses = 0
    last_reason = None
    pending = {}          # tid → (ts, seg)
    fail_streak = [0]
    backoff_until = [0.0]
    gr_box = [None, 0]
    stats = {q[0]: 0 for q in QUEUE}

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        st = read_state()
        dotsecs, nxt, _harm = read_ledger(gr_box)
        tid, why = decide(st, dotsecs, nxt)
        if why != last_reason:
            log(('  ✓ ' if tid else '  · ') + why)
            last_reason = why

        trio = parse_dotsecs(dotsecs or '')
        for sid in list(pending):
            pts, seg = pending[sid]
            limit = VERIFY_SEC if seg >= 0 else MB_PENDING_SEC
            if seg >= 0 and trio and trio[seg] > 0:
                log(f'  [OK] {_name(sid)} 已上账 {trio[seg]}s')
                fail_streak[0] = 0
                del pending[sid]
            elif time.time() - pts > limit:
                if seg >= 0:
                    fail_streak[0] += 1
                    log(f'  [?] {_name(sid)} 按后账仍缺（连续 {fail_streak[0]}）')
                    if fail_streak[0] >= FAIL_BACKOFF_AFTER:
                        backoff_until[0] = time.time() + FAIL_BACKOFF_SEC
                        fail_streak[0] = 0
                        log(f'  [!!] 连续未生效 → 退避 {FAIL_BACKOFF_SEC:.0f}s：'
                            '查聊天框是否打开/动作条槽位/窗口焦点')
                del pending[sid]

        if tid and time.time() - last_press.get(tid, -1e18) >= COOLDOWN \
                and tid not in pending:
            if time.time() < backoff_until[0]:
                if last_reason != 'backoff':
                    log(f'  [!!] 退避中（剩 {backoff_until[0]-time.time():.0f}s）')
                    last_reason = 'backoff'
                time.sleep(a.poll)
                continue
            key, name, seg = _meta(tid)
            if a.dry:
                log(f'  [DRY] 应当按 {key}（{name}）')
                last_press[tid] = time.time()
            elif not foreground_is_wow():
                log('  ! 游戏不在前台，跳过')
                last_reason = None
            elif wininput.press_vk(VK[key]):
                presses += 1
                stats[tid] = stats.get(tid, 0) + 1
                last_press[tid] = time.time()
                log(f'  [PRESS] #{presses} 按 {key}（{name}）')
                pending[tid] = (time.time(), seg)
            else:
                log('  [FAIL] SendInput 未投递')
                last_reason = None
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次 | ' +
        ' '.join(f'{_name(k)}×{v}' for k, v in stats.items()))
    return 0


def _meta(tid):
    for q in QUEUE:
        if q[0] == tid:
            return q[1], q[2], q[3]
    raise KeyError(tid)


def _name(tid):
    for q in QUEUE:
        if q[0] == tid:
            return q[2]
    return str(tid)


if __name__ == '__main__':
    sys.exit(main())
