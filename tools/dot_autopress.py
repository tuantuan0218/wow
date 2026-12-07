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
import re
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
    "[": 0xDB,   # ★2026-12-08 灭新家：MAB6B9（用户拖定，原 R 页依赖已废）
}

# 技能 → 键（increment 92：完全跟 PBRotate 决策；键位与 bindings-cache.wtf 一致）
SKILL_KEY = {
    589:   ("5", "痛",      0),   # SW:P     → 账段 0
    2944:  ("6", "噬灵瘟疫", 1),   # DP       → 账段 1
    15286: ("7", "吸血鬼拥抱", 2),  # VE       → 账段 2
    8092:  ("8", "心灵震爆", -1),  # MB       → 无账段（直伤）；回执=PBRMBCAST 增量
}

# ★2026-12-08 键位实锤修正（cd_channel.log + rotator flip 同秒对齐）：
#   键 9（MAB6B5）= 星辰碎片——02:33:10 rotator 按 0x39 同秒 STAR 0→30、
#   02:34:36 dot_autopress「填充」按 9 同秒施放，CD 数学全吻合；
#   键 0（MAB6B6）≠ 星辰（02:33:11 键 0 按下 STAR 无跳变），按用户定案=鞭子。
#   原「填充按 9」= 把星辰当鞭子填充：星辰被乱放 + CD 中按出「还没有准备好」
#   报错刷屏（用户投诉「星辰碎片严重有问题」的直接根源）。
#   伪 action id：decide() 内部触发（PBRotate 永不提名星辰），不经 nxt 路径。
STAR_PRESS_ID = 9009   # 按 9 = 星辰碎片（就绪时优先于填充）
FILL_PRESS_ID = 9000   # 按 0 = 鞭子填充（键 0，用户定案）
SWD_PRESS_ID = 9001    # 按 [ = 暗言术：灭（MAB6B9；灭18 无血量门，用户定案）
SKILL_KEY[STAR_PRESS_ID] = ("9", "星辰碎片", -2)   # seg=-2：回执=PBSTARCD 跳涨
SKILL_KEY[FILL_PRESS_ID] = ("0", "填充技(键0)", -1)  # 通道无 CD 账，不做回执
SKILL_KEY[SWD_PRESS_ID] = ("[", "暗言术：灭", -3)   # seg=-3：回执=PBSWDCD 跳涨
STAR_READY_MAX = 2     # PBSTARCD ≤ 2s 视为就绪（整秒导出）
SWD_READY_MAX = 2      # PBSWDCD ≤ 2s 视为就绪；None=/reload 未建账 → 引导施法建账
MB_STALL_AFTER = 3     # 连续 N 次按 8 无 SUCCEEDED 回执 → 心爆暂停点名
MB_STALL_SEC = 10.0    # 暂停时长（降频，不是永久封禁——用户要的是能放出来）

# ★规则C v2（2026-12-08，键位实锤后重写）：
#   nxt==0 持续 ≥ NINE_MIN_IDLE（排除 GCD 闪现）后：
#   ①星辰就绪（PBSTARCD ≤ STAR_READY_MAX）→ 按 9（星辰碎片）
#   ②否则三 DoT 全在位 → 按 0（鞭子填充）
#   旧版按 9 的语义（星辰当填充）已废——那是把星辰 30s 大招当党丝用。
NINE_MIN_IDLE = 1.6    # nxt 连续为 0 的持续门（原值保留）

STALE_SEC = 3.0        # state 落后墙钟超过此值 → 视为不可用（probe 挂了/读图中）
COOLDOWN = 1.2         # 单键最小间隔（<GCD，实际节奏由 nxt 变化驱动）
VERIFY_SEC = 3.0       # DoT 按键后账确认窗口（超时打 [?]）
MB_PENDING_SEC = 1.8   # 心爆无账可确认：只盖住 GCD(1.5s)+施法+读延迟，不拖慢节奏
# ★失败退避（2026-12-04 增量94）：04:19 实测连按 9 次痛全部未上账，而法力
# 从 3268 涨到满 3520（痛若放出去必掉蓝）——按键根本没进游戏。根因候选：
# ①聊天框/输入框吃掉了按键（那 9 个 "5" 会变成聊天内容）②动作条槽位不对
# ③游戏未真正接受 SendInput。无论哪种，疯狂重按都是错的：既刷日志，
# 也可能把人话打进聊天框。连续 FAIL_BACKOFF_AFTER 次未生效 → 退避
# FAIL_BACKOFF_SEC 秒并醒目标记，让人能看见。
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


def read_cd_globals(gr_box):
    """复用 read_ledger 已建的 GlobalReader 顺带读 PBSTARCD/PBRMBCAST/PBGCD/PBSWDCD。
    gr 未建（read_ledger 失败/游戏未找到）→ 全 None，不自行建句柄
    （避免双读者竞争）；读异常同样全 None，消费方按不可判处理。
    返回 (star_left 秒 or None, PBRMBCAST 计数 or None, PBGCD 秒 or None,
          swd_left 秒 or None)。
    ★PBSTARCD 复用 cd_channel.parse_cd3 语义：998/999/--/非 3 位 → None；
      PBRMBCAST：v16 插件 /reload 前恒 None，绝不当 0 计失败；
      PBGCD：GCD 剩余整秒（星9/填0 按压门——03:11:45 三连「还没有准备好」
      实锤：星辰就绪但按压落进 GCD 被吞，30s 大招白丢）。"""
    gr = gr_box[0]
    if gr is None:
        return None, None, None, None
    try:
        sc = gr.read_string('PBSTARCD')
        star = None
        if sc and str(sc).isdigit() and len(str(sc)) == 3 \
                and str(sc) not in ('998', '999'):
            star = int(sc)
        n = gr.read_number('PBRMBCAST')
        g = gr.read_string('PBGCD')
        gcd = int(g) if g and str(g).isdigit() and len(str(g)) == 3 else None
        wd = gr.read_string('PBSWDCD')
        swd = None
        if wd and str(wd).isdigit() and len(str(wd)) == 3 \
                and str(wd) not in ('998', '999'):
            swd = int(wd)
        return star, (int(n) if isinstance(n, (int, float)) else None), gcd, swd
    except Exception:
        return None, None, None, None


def decide(st, dotsecs=None, nxt=None, now=None, nxt_zero_for=0.0,
           star_left=None, swd_left=None, swd_ok=True):
    """纯函数：→ (action 或 None, reason)。action = 技能ID（589/2944/15286/8092）
    或伪 id（9009=按9星辰 / 9000=按0填充）。

    ★这是本文件唯一的判断逻辑；改判据只改这里。
    st           = buffprobe_state.json 内容（probe 输出）
    dotsecs      = PBRDotSecs 账串（bp_tape.read_ledger 直读）
    nxt          = PBRNextSpellID（插件点名的下一个技能；0=GCD中/决策待定）
    nxt_zero_for = nxt 已连续为 0 的秒数（规则C 用来区分 GCD 与真的无技能可打）
    star_left    = PBSTARCD 剩余秒（None=不可判；星辰就绪时优先于填充）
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

    trio = parse_dotsecs(dotsecs)
    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    if not nx:
        # ★规则C v2（2026-12-08）：星辰（键9）优先于填充（键0）。
        #   持续门不变：nxt==0 ≥ NINE_MIN_IDLE 排除 GCD 闪现。
        if nxt_zero_for >= NINE_MIN_IDLE:
            # ★2026-12-08 v4：可读信号优先于盲按引导（06:18 实战卡点：
            #   灭 None-bootstrap 死占名额，星辰可读就绪整场轮不到）。
            #   顺序：灭可读就绪 → 星辰可读就绪 → 灭盲按引导(带闸) → 填充。
            #   灭18 无血量门（用户定案）。
            if swd_left is not None and swd_left <= SWD_READY_MAX:
                return (SWD_PRESS_ID,
                        f'灭就绪（剩 {swd_left:.0f}s）'
                        f'+ 插件无技能可打 {nxt_zero_for:.1f}s → 按 [')
            if star_left is not None and star_left <= STAR_READY_MAX:
                return (STAR_PRESS_ID,
                        f'星辰就绪（剩 {star_left:.0f}s）+ 插件无技能可打'
                        f' {nxt_zero_for:.1f}s → 按 9')
            if swd_left is None and swd_ok:
                return (SWD_PRESS_ID,
                        f'灭未建账（/reload 后首按建账）'
                        f'+ 插件无技能可打 {nxt_zero_for:.1f}s → 按 [')
            if star_left is None:
                # ★星辰建账层（病根：PBSTARCD 被 998 遮罩时 star_left=None →
                #   星辰分支永假 → 从未施放→账永不建立→死锁，06:14 后零提名实锤。
                #   盲按一次，落点/落空都由建账确认与引导节流兜住。
                return (STAR_PRESS_ID,
                        f'星辰未建账（首按建账）'
                        f'+ 插件无技能可打 {nxt_zero_for:.1f}s → 按 9')
            if (trio[0] > 0 and trio[1] > 0 and trio[2] > 0):
                return (FILL_PRESS_ID,
                        f'痛 {trio[0]}s / 瘟 {trio[1]}s / 拥 {trio[2]}s 都在位'
                        f' + 插件无技能可打 {nxt_zero_for:.1f}s → 按 0 填充')
        return None, '插件未点名（nxt=0，GCD 中/决策待定）→ 等'
    hit = SKILL_KEY.get(nx)
    if hit is None:
        return None, f'插件点名未知技能 {nx}（不按，不猜）'

    key, name, seg = hit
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

    log('start 跟随 nxt 决策：5=痛 6=瘟疫 7=拥抱 8=心爆 9=星辰 0=填充 '
        f'dry={a.dry} poll={a.poll}s')
    t0 = time.time()
    last_press = {}               # 技能ID → ts
    presses = 0
    last_reason = None
    pending = {}                  # 技能ID → (press_ts, 账段, 回执快照|None)
    gr_box = [None, 0]            # [GlobalReader, pid] 跨拍复用（见 bp_tape）
    zero_since = [None]           # nxt 连续为 0 的起点（规则C 持续门）
    fail_streak = [0]             # 连续「按了但账没上」次数
    backoff_until = [0.0]         # 退避截止墙钟
    last_backoff_sec = [None]     # 退避提示整秒去抖（独立于决策行 reason 去抖，
                                  #   谁也不覆盖谁；backoff 提示不再蹭 last_reason）
    mb_stall_until = [0.0]        # ★心爆降频截止：连续无回执 ≥ MB_STALL_AFTER 后暂停点名
    mb_fail_streak = [0]          # 连续按 8 无 SUCCEEDED 回执次数
    swd_stall_until = [0.0]       # ★灭降频：连续无回执 → 暂停盲按引导
    swd_fail_streak = [0]         # 连续按 [ 无回执次数
    # ★盲按动态退避（用户令「那你就换呀」）：建账盲按被拒一次 → 间隔翻倍，
    #   封顶=该技能 CD 常数（星辰30/灭18，用户定案）；建账成功复位 5s。
    #   依据=「法术还没有准备好」拒绝事实（UIERR 1600 次的教训：5s 硬刷
    #   在 30s CD 面前就是 6 连空按）。
    blind_wait = {STAR_PRESS_ID: 5.0, SWD_PRESS_ID: 5.0}
    blind_cap = {STAR_PRESS_ID: 30.0, SWD_PRESS_ID: 18.0}
    fg_logged = [False]           # 前台跳过提示去重（02:34:15-22 刷屏修复）

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        st = read_state()
        dotsecs, nxt, _harm = read_ledger(gr_box)
        star_left, mbcast, gcd_left, swd_left = read_cd_globals(gr_box)
        now = time.time()
        # nxt 连续为 0 的时长（用于区分「GCD 中」与「真的无技能可打」）
        nx_now = int(nxt) if isinstance(nxt, (int, float)) else 0
        if nx_now:
            zero_since[0] = None
        elif zero_since[0] is None:
            zero_since[0] = now
        zero_for = (now - zero_since[0]) if zero_since[0] else 0.0

        skill, why = decide(st, dotsecs, nxt, now=now, nxt_zero_for=zero_for,
                            star_left=star_left, swd_left=swd_left,
                            swd_ok=now >= swd_stall_until[0])
        # ★星辰/填充 GCD 门：按压落进 GCD = 被客户端吞（03:11:45/03:14:35
        #   「还没有准备好」实锤，星辰 30s 大招白丢）。PBGCD>0 → 等下一拍。
        #   gcd_left=None（读不到）→ fail-open 照按（与 keeper 蓝门同语义）。
        if skill in (STAR_PRESS_ID, FILL_PRESS_ID, SWD_PRESS_ID) \
                and isinstance(gcd_left, int) and gcd_left > 0:
            skill, why = None, f'GCD 剩 {gcd_left}s，星辰/填充/灭按压推迟→ 等'
        # ★心爆降频：连续按 8 无回执 ≥ MB_STALL_AFTER → 暂停点名（可观测）
        if skill == 8092 and now < mb_stall_until[0]:
            why = f'心爆降频中（剩 {mb_stall_until[0]-now:.0f}s，连续无回执）→ 跳过'
            skill = None
        # ★2026-12-07 防刷屏：reason 里的秒数（痛 Xs / 持续 N.N s）每拍都变，
        #   直接比对会让「按 9」以 0.12s 一行的速度刷爆日志（23:52 实测
        #   11s 内 90 行）。抹平数字后再比——正文（含数字）照常打印。
        sig = re.sub(r'[0-9.]+', 'N', why or '')
        if sig != last_reason:
            log(('  ✓ ' if skill else '  · ') + why)
            last_reason = sig

        # 上账/回执核对：按键后窗口内应有「账上账 / PBSTARCD 跳涨 / PBRMBCAST 增量」
        trio = parse_dotsecs(dotsecs or '')
        for sid in list(pending):
            pts, seg, rcpt = pending[sid]
            # ★超时窗口按 seg 区分：DoT = VERIFY_SEC（有 [OK] 早退路径，不受影响）；
            #   心爆 seg=-1 没有账可早退，若用 3.0s 会把 GCD 1.5s 的节奏压成 3s
            #   （插件每个 GCD 都点名 8092，白白浪费一半输出）。用 1.8s 刚好
            #   盖住 GCD+施法+读延迟。星辰 seg=-2 同理用 2.5s（30s 整秒导出，
            #   施法后跳 030，读延迟 + 1s 整秒粒度留余量）。
            if seg >= 0:
                limit = VERIFY_SEC
            elif sid == STAR_PRESS_ID:
                limit = 2.5
            elif sid == SWD_PRESS_ID:
                limit = 2.5
            else:
                limit = MB_PENDING_SEC
            if seg >= 0 and trio and trio[seg] > 0:
                log(f'  [OK] {SKILL_KEY[sid][1]} 已上账 {trio[seg]}s')
                fail_streak[0] = 0        # 能上账 = 按键链路正常
                del pending[sid]
            elif (sid == STAR_PRESS_ID and star_left is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 's'
                  and star_left >= rcpt[1] + 5):
                # ★星辰回执：PBSTARCD 跳涨（施法前 ≤2s → 施法后 ≈30）
                log(f'  [OK] 星辰碎片 回执（剩 {star_left:.0f}s）')
                del pending[sid]
            elif (sid == SWD_PRESS_ID and swd_left is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 'w'
                  and swd_left >= rcpt[1] + 5):
                # ★灭回执：PBSWDCD 跳涨（施法前 ≤2s → 施法后 ≈18）
                log(f'  [OK] 暗言术：灭 回执（剩 {swd_left:.0f}s）')
                fail_streak[0] = 0
                del pending[sid]
            elif (sid == SWD_PRESS_ID and swd_left is not None
                  and rcpt is None):
                # ★建账型按压确认（06:18 实战卡点）：按压时 998/None 无从
                #   记快照，账一旦出现（无论数值）= 施法落地 + 账已建，
                #   不再重按刷屏、不再挡星辰的名额。
                log(f'  [OK] 暗言术：灭 账已建立（剩 {swd_left:.0f}s）')
                fail_streak[0] = 0
                blind_wait[SWD_PRESS_ID] = 5.0   # 建账成功 → 退避复位
                del pending[sid]
            elif (sid == STAR_PRESS_ID and star_left is not None
                  and rcpt is None):
                # ★星辰建账确认（镜像灭）：按压时 998/None，账出现=落地+建账
                log(f'  [OK] 星辰碎片 账已建立（剩 {star_left:.0f}s）')
                blind_wait[STAR_PRESS_ID] = 5.0   # 建账成功 → 退避复位
                del pending[sid]

            elif (sid == 8092 and mbcast is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 'm'
                  and mbcast > rcpt[1]):
                # ★心爆回执（PBRotate v16-mbreceipt 的 _G.PBRMBCAST 计数增量）：
                #   02:0x 三场实锤按 8 零回执零反馈 → 2s 盲重试；有回执才算落地。
                log('  [OK] 心灵震爆 回执（PBRMBCAST 增量）')
                fail_streak[0] = 0
                mb_fail_streak[0] = 0
                del pending[sid]
            elif time.time() - pts > limit:
                # ★2026-12-07 战斗结束假阳性排除：击杀/脱战瞬间 oocVerify 清账，
                #   按键后 3s 核对窗撞上清账 → 账恒缺 → [?] 计入 fail_streak →
                #   每场战斗结束都白退避 20s（00:00:54 实测）。combat 已 False
                #   或 state 不是 BPState（脱战/换场景）→ 只清 pending 不计账。
                _stc = st or {}
                _ooc = (not _stc.get('combat')) or _stc.get('src') != 'BPState'
                if seg >= 0 and not _ooc:
                    fail_streak[0] += 1
                    log(f'  [?] {SKILL_KEY[sid][1]} 按后 {VERIFY_SEC:.0f}s 账仍缺'
                        f'（连续 {fail_streak[0]} 次）')
                elif seg >= 0 and _ooc:
                    log(f'  [·] {SKILL_KEY[sid][1]} 核对窗撞上脱战清账 → 不计失败')
                    if fail_streak[0] >= FAIL_BACKOFF_AFTER:
                        backoff_until[0] = time.time() + FAIL_BACKOFF_SEC
                        fail_streak[0] = 0
                        log(f'  [!!] 连续按键未能生效 → 退避 {FAIL_BACKOFF_SEC:.0f}s。'
                            '请检查：①游戏内是否开着聊天框/输入框 '
                            '②动作条第 7 条第 1 格是否真的是痛 '
                            '③游戏窗口是否有焦点')
                elif sid == 8092:
                    # ★心爆无回执分级：读通道不可用（mbcast None，/reload 后
                    #   GlobalReader 未重建）→ 静默丢弃；近 1.6s 内按过其它键
                    #   （GCD 吞键）→ 静默丢弃；真无回执 → 计数 → 降频。
                    _other = [time.time() - t2 for s2, t2 in last_press.items()
                              if s2 != 8092 and t2]
                    _gcd_swallow = bool(_other) and min(_other) < 1.6
                    if mbcast is None:
                        log('  [·] 心爆回执通道不可读（PBRMBCAST None）→ 不计失败')
                    elif _gcd_swallow:
                        log('  [·] 心爆核对窗撞上其它技能 GCD → 不计失败')
                    else:
                        mb_fail_streak[0] += 1
                        log(f'  [?] 心灵震爆 按 8 后无 SUCCEEDED 回执'
                            f'（连续 {mb_fail_streak[0]} 次）——'
                            '按键可能没变成施法（蓝/距离/被打断/还没准备好），'
                            '详见 PBUIERR/PBMBFAIL 诊断')
                        if mb_fail_streak[0] >= MB_STALL_AFTER:
                            mb_stall_until[0] = time.time() + MB_STALL_SEC
                            mb_fail_streak[0] = 0
                            log(f'  [!!] 心爆连续 {MB_STALL_AFTER} 次无回执 → '
                                f'暂停点名 {MB_STALL_SEC:.0f}s（降频防盲重试刷屏）')
                elif sid == STAR_PRESS_ID:
                    # ★星辰无回执处理（原静默 del）：GCD 豁免 → 盲按翻倍
                    #   （封顶30）→ 可读失败打 [?]。
                    _other3 = [time.time() - t4 for s4, t4 in last_press.items()
                               if s4 != STAR_PRESS_ID and t4]
                    _gcd3 = bool(_other3) and min(_other3) < 1.6
                    if _gcd3:
                        log('  [·] 星辰核对窗撞上其它技能 GCD → 不计失败')
                    elif rcpt is None and star_left is None:
                        blind_wait[STAR_PRESS_ID] = min(
                            blind_cap[STAR_PRESS_ID],
                            blind_wait[STAR_PRESS_ID] * 2)
                        log(f'  [·] 星辰盲按被拒 → 退避 '
                            f'{blind_wait[STAR_PRESS_ID]:.0f}s')
                    else:
                        log('  [?] 星辰碎片 按 9 后无回执（星辰可能真在 CD）')
                elif sid == SWD_PRESS_ID:
                    # ★灭无回执（镜像 mb_stall）：读通道不可用/GCD 吞键豁免，
                    #   真无回执计数，2 次 → 停盲按引导 8s（06:18 卡点根治）。
                    _other2 = [time.time() - t3 for s3, t3 in last_press.items()
                               if s3 != SWD_PRESS_ID and t3]
                    _gcd2 = bool(_other2) and min(_other2) < 1.6
                    if swd_left is not None and rcpt is not None \
                            and isinstance(rcpt, tuple) and rcpt[0] == 'w' \
                            and swd_left >= rcpt[1] + 5:
                        log(f'  [OK] 暗言术：灭 回执（剩 {swd_left:.0f}s）')
                    elif _gcd2:
                        log('  [·] 灭核对窗撞上其它技能 GCD → 不计失败')
                    elif rcpt is None:
                        # ★盲按被拒（「还没有准备好」，swd_left 必为 None）：
                        #   退避翻倍，封顶灭18
                        blind_wait[SWD_PRESS_ID] = min(
                            blind_cap[SWD_PRESS_ID],
                            blind_wait[SWD_PRESS_ID] * 2)
                        log(f'  [·] 灭盲按被拒 → 退避 '
                            f'{blind_wait[SWD_PRESS_ID]:.0f}s')
                    else:
                        swd_fail_streak[0] += 1
                        log(f'  [?] 暗言术：灭 按 [ 后无回执'
                            f'（连续 {swd_fail_streak[0]} 次）——'
                            '详见 PBUIERR 诊断')
                        if swd_fail_streak[0] >= MB_STALL_AFTER:
                            swd_stall_until[0] = time.time() + MB_STALL_SEC
                            swd_fail_streak[0] = 0
                            log(f'  [!!] 灭连续 {MB_STALL_AFTER} 次无回执 → '
                                f'暂停盲按引导 {MB_STALL_SEC:.0f}s（让位星辰/填充）')
                del pending[sid]

        _blind = (skill in (STAR_PRESS_ID, SWD_PRESS_ID)
                  and (star_left if skill == STAR_PRESS_ID else swd_left) is None)
        _cd_needed = blind_wait.get(skill, 5.0) if _blind else COOLDOWN
        if skill and time.time() - last_press.get(skill, -1e18) >= _cd_needed \
                and skill not in pending:      # 上账确认中不重按
            if time.time() < backoff_until[0]:
                bs = int(backoff_until[0] - time.time())
                if bs != last_backoff_sec[0]:
                    log(f'  [!!] 退避中（剩 {bs}s）→ 不按键')
                    last_backoff_sec[0] = bs
                time.sleep(a.poll)
                continue
            key, name, seg = SKILL_KEY[skill]
            # 回执快照：心爆记 PBRMBCAST、星辰记 PBSTARCD（施法前值）
            rcpt = None
            if skill == 8092:
                rcpt = ('m', mbcast) if mbcast is not None else None
            elif skill == STAR_PRESS_ID:
                rcpt = ('s', star_left) if star_left is not None else None
            elif skill == SWD_PRESS_ID:
                rcpt = ('w', swd_left) if swd_left is not None else None
            if a.dry:
                log(f'  [DRY] 应当按 {key}（{name}）')
                last_press[skill] = time.time()
            elif not foreground_is_wow():
                # ★2026-12-08 刷屏修复：原 reset last_reason 让 ✓ 点名行以
                #   0.12s 频率刷屏（02:34:15-22 实锤 8 行/秒）。改为前台标志去重。
                if not fg_logged[0]:
                    log('  ! 游戏不在前台，跳过（不抢焦点，恢复前不再刷）')
                    fg_logged[0] = True
            elif wininput.press_vk(VK[key]):
                presses += 1
                last_press[skill] = time.time()
                fg_logged[0] = False
                log(f'  [PRESS] #{presses} 按 {key}（{name}）')
                # ★无条件登记 pending（含心爆/星辰）：nxt 不随按键即时变化，
                # 光靠 1.2s 冷却会在 nxt 仍指同一技能时重按（#24/#25 前车之鉴）。
                pending[skill] = (time.time(), seg, rcpt)
            else:
                log('  [FAIL] SendInput 未投递（检查 INPUT 尺寸/权限）')
                last_reason = None
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次')
    return 0


if __name__ == '__main__':
    sys.exit(main())
