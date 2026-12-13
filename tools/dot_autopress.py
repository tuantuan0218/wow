# -*- coding: utf-8 -*-
"""dot_autopress.py — 战斗中自动施放 DoT/心爆：完全跟随 PBRotate 的 nxt 决策。

══ 口径（2026-12-04 增量92，用户定案；2026-12-10 追加优先级例外）══
  「5 没有痛就补痛；6 噬灵瘟疫没有冷却就打；7 吸血鬼拥抱同理；8 心灵震爆同理」

  = PBRotate.decide() 点名哪个技能，就按对应键。插件本身就是优先级引擎：
    痛(589, 用户手动) → 噬灵瘟疫(2944) → 吸血鬼拥抱(15286) → 心灵震爆(8092)
  且它已内置 GCD 冻结（GCD 中导出 0）、CD 判定、DoT 在位判定（回执账）。
  ★2026-12-10 用户实锤例外：nxt=0 但 PBMBCD=000（震爆就绪）时，
    直接按 8，禁止星辰/鞭子插队；插件幽灵 CD/未点名由本地成品 CD 账补齐。
  ★CD 到期后的 998/None 不再视为「未建账」：infer_cd_left 用最后真实导出+
    本地时钟推算，星辰/灭只在真正无历史时 bootstrap。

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

if os.name == 'nt':
    import msvcrt

HERE = os.path.dirname(os.path.abspath(__file__))
CD_MEM_PATH = os.path.join(HERE, 'cd_mem.json')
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
# ★2026-12-08 延迟实测（用户报「判断速度太慢」）：PRESS 行日志只有 HH:MM:SS
#   1s 粒度，任何延迟测量都被量化成 1000ms 台阶。此处额外追加一行毫秒精度
#   JSONL（纯增量、不改任何行为），供 tools/latency_probe.py 配对 nxt 变化。
LATENCY_JSONL = os.path.join(HERE, 'latency_press.jsonl')
SINGLE_LOCK = os.path.join(HERE, 'dot_autopress.lock')


def acquire_single_instance():
    """★2026-12-10 双开互踩实证后的硬锁：同机只允许一个按键器。
    返回持有的 fd（进程退出自动释放）；已有实例返回 None。
    防的是 deploy/keeper/手工启动任一路径重复拉起，不依赖外部 stop 是否可靠。"""
    if os.name != 'nt':
        return None
    fd = os.open(SINGLE_LOCK, os.O_RDWR | os.O_CREAT)
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError:
        os.close(fd)
        return None
    return fd

user32 = ctypes.windll.user32
WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")

VK = {
    "1": 0x31, "2": 0x32, "3": 0x33, "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37, "8": 0x38, "9": 0x39, "0": 0x30,
    "[": 0xDB,   # ★2026-12-08 灭新家：MAB6B9（用户拖定，原 R 页依赖已废）
}

# 技能 → 键（increment 92：完全跟 PBRotate 决策；键位与 bindings-cache.wtf 一致）
SKILL_KEY = {
    # ★589（痛）已移除——用户 12-10 定案：键 5 现为灭的翻页宏（按了只翻页不施法，
    #   今晚 5 连按无回执无拒绝实锤），且痛改用户手动，不进一键宏自动循环。
    #   nxt=589 时 decide() 特判跳过（不按/不喂退避），痛补上后插件自动续走。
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
STAR_FLOOR_SEC = 1.2  # star: PBSTARCD=000 首见后缓冲（整秒截断 ~1s 误差，02:5x 实弹 244ms 拒）
STAR_READY_MAX = 0     # ★2026-12-12 02:5x 用户实弹：剩 2s 提前按 → 服务器拒
                       #   「技能还没有准备好」→ 退避浪费 4s+。真就绪（000）才按。
SWD_READY_MAX = 0      # ★同上：灭剩 2s 提前按同样被拒（02:5x 实弹）。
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
# ★本地证据 GCD 闸（2026-12-09 latency_audit 实测：战斗中 PBGCD 不可靠——
#   CLEU 自施法事件撞机密值 → gcdUntil 不更新 → PBGCD 恒 0 → fail-open
#   盲按率 64.7%。改用本地事实：①任意成功回执（账上账/MB/星/灭回执）
#   = 该次施法开启了一个 GCD → 其后 LOCAL_GCD_AFTER_OK 内不按任何键；
#   ②CD 类拒绝 = GCD/CD 活跃的直接证据 → 该技能 REJECT_RETRY_FLOOR 内
#   不重按（痛无个人 CD，其拒绝即全局 GCD 证据）。全部来源=本地日志
#   事实，零游戏 API，战斗中可靠（SUCCEEDED 回执账已实证可用）。
LOCAL_GCD_AFTER_OK = 1.75   # 成功回执（按压时刻 pts）→ 全局闸到 pts+此值
# ★2026-12-11 GCD 尾巴预按（用户定案：GCD 结束前就应按键，翻页延迟藏进 GCD）。
#   本地 GCD 闸到最后 PREQUEUE_WINDOW 内放行一次（prequeue_open 守门，
#   同一 GCD 只预按一次）；被拒则不再吃 1.3/1.45s 惩罚，重按钉在
#   原 GCD 到期点（prequeue_reject_floor）——「预按一次 + 到期一次」。
#   提前量控制在几百 ms：实测按→回执 128-396ms，早过这个窗口只会白拒
#   （00:58:47 星辰提前 2s 按被拒实锤）。
PREQUEUE_WINDOW = 0.30      # 本地 GCD 截止前 N 秒进入预按窗口
# ★鞭笞特殊路径：不做 GCD 尾预按（用户验收=GCD 结束即发，≤0.3s）；
#   真撞 GCD 被拒后只短等 0.25s 重试，不吃通用 1.3s 拒绝底/1.45s 全局闸。
FILL_GCD_RETRY = 0.25
# ★传感器坏点降级：战斗中 CD 值连续 None 超 60s → 按「传感器不可用」放行
#   星辰/鞭笞（不谎称在 CD），防止灭/心爆建账失败把整场填充永久锁死。
CD_SENSOR_DEGRADE_AFTER = 60.0
# ★鞭笞免 idle_gate 只限「近窗安全」：DoT 剩余 >1s（整秒桶，1s 内到期
#   仍走原 0.4s 门，避免鞭笞抢在插件过期点名前按出）；心爆剩余 >1s。
FILL_DOT_GUARD = 1
REJECT_RETRY_FLOOR = 1.3    # CD 类拒绝 → 该技能重按下限（后移 1.3s）
# ★2026-12-11 拒绝回写退避：插件 CD 读数（PBMBCD=000 等）与客户端「还没有准备好」
#   拒绝矛盾时（03:48 实锤：46 按 8 仅 1 次回执），固定 1.3s 底永不收敛。
#   连续 CD 类拒绝 → 退避 2s 起步、逐次翻倍、封顶 10s；收到 [OK] 回执立即清零。
REJECT_BACKOFF_START = 2.0   # 首次 CD 类拒绝后的退避起点
REJECT_BACKOFF_CAP = 10.0    # 退避封顶
REJECT_STREAK_RESET = 30.0   # 距上次同技能 CD 拒绝超过此秒数 → 重新计连续次数
REJECT_GLOBAL_FLOOR = 1.45  # GCD 证据类拒绝 → 全局闸后移（见下）
# ★GCD 证据类技能（2026-12-09 修后二战实测：盲按率仍 63.7%，痛 88%——
#   GCD 起点多为观测不到的施法（鞭子/keeper/手动），各技能各自 1.3s 循环
#   撞同一个 GCD。这些技能无个人 CD（或个人 CD 由插件回执账管着，点名
#   时必已就绪）→ 它们的 CD 类拒绝 = GCD/引导活跃的全局证据：
#   任何一次被拒后 1.45s 内所有技能都不按（跨技能串行化，每 GCD 至多
#   1 次盲按，不再重复撞）。
REJECT_GCD_EVIDENCE_IDS = (2944, 15286, FILL_PRESS_ID)  # ★589 移除：痛已改手动，不再进我方按压路径
CHANNEL_BUSY_FLOOR = 2.6    # 「另外一个动作正在进行中」（引导/读条）→ 更长全局闸
# ★心爆个人 CD 闸（2026-12-09 latency_audit 修后二战实测：34:15-23 连续
#   6 按全被拒——插件 mb 账没跟上时每 1.5s 重试一次，5.5s CD 面前白按 4 次。
#   成功回执（PBRMBCAST 增量）已知施法时刻 → 直接压满整个 CD：
#   floor = pts + clamp(PBRMBCD_LEARN,3,8) + MB_CD_EPS（与插件 cdEps 同源）。
MB_CD_FALLBACK = 5.5        # 学习值不可读时的先验（用户二次确认实值）
MB_CD_EPS = 0.4             # 释放余量（与 PBRotate v16 cdEps 同值）
VERIFY_SEC = 3.0       # DoT 按键后账确认窗口（超时打 [?]）
MB_PENDING_SEC = 1.8   # 心爆无账可确认：只盖住 GCD(1.5s)+施法+读延迟，不拖慢节奏
FILL_PENDING_SEC = 3.0 # 精神鞭笞是通道：无回执时至少盖住通道时长，防 1.8s 自打断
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


def log_press(key, skill, nxt, why):
    """毫秒精度按压记录（延迟实测用）。写失败一律吞掉——绝不影响按键主链。"""
    try:
        rec = {'wall': time.time(), 'key': key, 'skill': skill,
               'nxt': nxt, 'why': (why or '')[:120]}
        with open(LATENCY_JSONL, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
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


_SLOW_KEY_CACHE = {}          # key -> (ts, value)
_SLOW_KEY_TTL = 2.0           # 慢键节流窗口


def _slow_key_read(gr, key, read_number=False):
    """★2026-12-12 SLOW 修复：战斗中单读 2.2s+ 的键节流 2s（跨拍缓存）。
    慢因：这些 _G 值每拍重建（string 拼接），Lua 节点地址漂移 → pbread
    缓存每拍 miss → 全表走查。三键合计 ~6.7s/拍，节流后归零。"""
    now = time.time()
    hit = _SLOW_KEY_CACHE.get(key)
    if hit and now - hit[0] < _SLOW_KEY_TTL:
        return hit[1]
    try:
        v = gr.read_number(key) if read_number else gr.read_string(key)
    except Exception:
        v = None
    _SLOW_KEY_CACHE[key] = (now, v)
    return v


def read_cd_globals(gr_box):
    """复用 read_ledger 已建的 GlobalReader 顺带读 PBSTARCD/PBRMBCAST/PBGCD/PBSWDCD。
    gr 未建（read_ledger 失败/游戏未找到）→ 全 None，不自行建句柄
    （避免双读者竞争）；读异常同样全 None，消费方按不可判处理。
    返回 (star_left 秒 or None, PBRMBCAST 计数 or None, PBGCD 秒 or None,
          swd_left 秒 or None, diag dict, mb_learn 秒 or None)。
    ★PBSTARCD 复用 cd_channel.parse_cd3 语义：998/999/--/非 3 位 → None；
      PBRMBCAST：v16 插件 /reload 前恒 None，绝不当 0 计失败；
      PBGCD：GCD 剩余整秒（星9/填0 按压门——03:11:45 三连「还没有准备好」
      实锤：星辰就绪但按压落进 GCD 被吞，30s 大招白丢）。"""
    gr = gr_box[0]
    if gr is None:
        return None, None, None, None, {}, None, None
    # ★2026-12-12 00:5x SLOW 架构修复：CD 读数主路改读 cd_mem.json
    #   （cd_channel 已在产出，文件读 ~0ms；pbread 战斗中每键 0.6s 全表走查
    #   —— PixelBridge 每 0.2s 重写字符串 → 节点地址漂移 → 缓存必然 miss）。
    #   pbread 只保留 cd_mem 没有的：PBRMBCAST/mb_learn/diag（节流）。
    try:
        _cm = json.load(open(CD_MEM_PATH, encoding='utf-8'))
        if time.time() - _cm.get('ts', 0) < 15.0:  # cd_channel 一拍 ~8s（实测锯齿 0-8s），门槛随实际拍速放宽
            _sp = _cm.get('spells', {})
            def _left(name):
                _e = _sp.get(name) or {}
                _l = _e.get('left')
                return int(_l) if isinstance(_l, (int, float)) else None
            # ★2026-12-12 01:3x：mbcast/mblearn/diag 也从 cd_mem 拿
            #   （cd_channel 0.25s 一拍产出；dot_autopress 自读这些键战斗中
            #   单键 2s+ → 节流后仍周期性阻塞主循环 6-9s = 「没按 8」根因）。
            #   快速路径现在零 pbread 调用。
            _n = _cm.get('mbcast')
            _learn = _cm.get('mblearn')
            _dg = _cm.get('diag') or {}
            _diag = {'PBUIERR': _dg.get('PBUIERR'), 'PBMBFAIL': _dg.get('PBMBFAIL')}
            return (_left('星辰碎片'), (int(_n) if isinstance(_n, (int, float)) else None),
                    _cm.get('gcd'), _left('灭'), _diag, _learn, _left('震爆'))
    except Exception:
        pass  # cd_mem 不可用 → 回退 pbread 全路径
    try:
        _t_all = time.time()
        _slow_keys = []

        def _tk(key, fn):
            _t = time.time()
            _v = fn()
            _dt = time.time() - _t
            if _dt > 0.8:
                _slow_keys.append(f'{key}={_dt:.2f}s')
            return _v

        sc = _tk('PBSTARCD', lambda: gr.read_string('PBSTARCD'))
        star = None
        if sc and str(sc).isdigit() and len(str(sc)) == 3 \
                and str(sc) not in ('998', '999'):
            star = int(sc)
        # ★2026-12-10 用户实锤「震爆就绪却星辰/鞭子插队」：读取震爆成品 CD 账
        #   PBMBCD（PixelBridge 法术层，cd_channel 同源；000=就绪，998/999=不可判）。
        mbc = _tk('PBMBCD', lambda: gr.read_string('PBMBCD'))
        mbcd = None
        if mbc and str(mbc).isdigit() and len(str(mbc)) == 3 \
                and str(mbc) not in ('998', '999'):
            mbcd = int(mbc)
        # ★2026-12-12 00:4x SLOW 根因修复：PBRMBCAST/PBRMBCD_LEARN/PBMBFAIL 三键
        #   战斗中单次读 2.2-2.3s（string 节点每拍重建 → pbread 缓存每拍 miss →
        #   全表走查），三键合计 ~6.7s = 主循环 SLOW 6-8s 的全部来源。
        #   三值均为低频消费（回执计数/学习值/诊断），2s 节流无感。
        n = _slow_key_read(gr, 'PBRMBCAST', read_number=True)
        g = _tk('PBGCD', lambda: gr.read_string('PBGCD'))
        gcd = int(g) if g and str(g).isdigit() and len(str(g)) == 3 else None
        wd = _tk('PBSWDCD', lambda: gr.read_string('PBSWDCD'))
        swd = None
        if wd and str(wd).isdigit() and len(str(wd)) == 3 \
                and str(wd) not in ('998', '999'):
            swd = int(wd)
        # ★2026-12-09 心爆个人 CD 闸：v17-mblearn 学习值（castts-33 导出，
        #   string "%.1f" 格式——read_number 只认 tt=3 必须走 read_string），
        #   成功回执后压满整个 CD 用（见 mb_cd_floor）。
        _mls = _slow_key_read(gr, 'PBRMBCD_LEARN')
        try:
            mb_learn = float(_mls) if _mls else None
        except (TypeError, ValueError):
            mb_learn = None
        diag = {'PBUIERR': _slow_key_read(gr, 'PBUIERR'),
                'PBMBFAIL': _slow_key_read(gr, 'PBMBFAIL')}
        _dt_all = time.time() - _t_all
        if _dt_all > 2.0:
            log(f'  [SLOW-decomp] 总 {_dt_all:.2f}s 慢键: '
                f'{", ".join(_slow_keys) or "无单键>0.8s（合计慢）"}')
        return (star, (int(n) if isinstance(n, (int, float)) else None),
                gcd, swd, diag, mb_learn, mbcd)
    except Exception:
        return None, None, None, None, {}, None, None


# ══════════════════════════════════════════════════════════════════
# 拒绝原因分流（2026-12-08 用户报「判断速度太慢」的直接修复）
#
# 旧行为：按 8 → 1.8s 无 PBRMBCAST 增量 → 计 1 次失败 → 3 次降频 10s。
#   只知道「失败」，不知道「为何失败」→ 每场 2-4 次盲重试 + 降频周期
#   （历史 [?] 共 524 次，其中 MB 359 次）。
#
# 现行为：同一窗口内读 _G.PBUIERR / _G.PBMBFAIL 的 n= 计数增量。
#   计数变了 = 本次按压确实被游戏拒了，且拒绝原因就在 msg 里：
#     「法术还没有准备好。」/「技能还没有准备好。」  → CD 未到 / GCD（真实约束）
#     「法力不足。」→ 蓝不够（不是 CD，不该降频）
#     「你必须更加靠近…」→ 距离（不是 CD，也不该降频）
#     「无效的目标」/「你没有目标」→ 目标掉了
#     「你死了」→ 玩家死亡
#   计数没变 = 游戏根本没看到这次按压（GCD 吞键/聊天框/前台丢键）
#
# 关键纪律（不弱化安全门）：
#   · 只影响「输出安抚」（降频/退避），不影响是否能按。
#   · 所有 CD/上账/回执核对逻辑原封不动（安全门保留）。
#   · 读不到 diag（None）→ 返回 None → 走原逻辑（fail-open）。
REJECT_CD = ('还没有准备好', '冷却中', '另外一个动作正在进行中')
REJECT_RESOURCE = ('法力', 'mana', '能量', '怒气')
REJECT_RANGE = ('靠近', '距离', 'range', 'far')
REJECT_TARGET = ('无效的目标', '你没有目标', 'target', '目标已经死亡')
# ★2026-12-08：DEAD 必须精确匹配玩家死亡，不能用裸「死亡」——
#   「目标已经死亡」含「死亡」二字会被误归到玩家死亡（单测实锤）。
REJECT_DEAD = ('你死了', '你已经死亡', '你已死亡')
REJECT_MOVING = ('移动', 'moving')
REJECT_INTERRUPT = ('被打断', 'interrupt')


def gcd_blocked(skill, gcd_left):
    """★全技能 GCD 门（2026-12-09，原门只盖星/填/灭）：latency_audit 基线
    盲按率 38.5%（心爆 50%/瘟疫 60%/拥抱 57%/痛 39%）——插件侧 gcdActive()
    战斗中撞机密值被 pcall 吞 → 误判非 GCD 照样点名 → 127ms 被拒连按。
    PBGCD 是事件驱动真值（PixelBridge 自施法 gcdUntil=now+1.5 逐拍导出，
    floor(g+0.999) 保证 >0 直到真结束）→ 门扩到所有按键。
    gcd_left=None（读不到）→ fail-open 放行（与 keeper 蓝门同语义）。
    ★2026-12-09 修后实测定正：战斗中 CLEU 参数机密 → gcdUntil 不更新 →
    PBGCD 恒 0 → 本门战斗中形同虚设（修后首战盲按率 64.7%）。真闸在
    press_gated（本地证据闸）。本门保留：脱战/事件可达时仍先拦一拍。"""
    return bool(skill) and isinstance(gcd_left, int) and gcd_left > 0


def prequeue_open(now, local_gcd_until, prequeued_gcd_until):
    """★GCD 尾巴预按窗（纯函数）：
    local_gcd_until 在未来且进入最后 PREQUEUE_WINDOW，且本 GCD 尚未预按过
    → 放行一次（把按键/翻页延迟藏进 GCD 尾巴）。返回 bool。"""
    return (isinstance(local_gcd_until, (int, float))
            and local_gcd_until > now
            and now >= local_gcd_until - PREQUEUE_WINDOW
            and prequeued_gcd_until < local_gcd_until)


def press_gated(skill, now, cd_floor, local_gcd_until, prequeued_gcd_until=0.0,
                allow_prequeue=False):
    """★本地证据闸（纯函数，可单测）：
    · 任意成功施法回执后 LOCAL_GCD_AFTER_OK 内不按任何键（该施法开了 GCD）；
      ★例外：GCD 尾巴 PREQUEUE_WINDOW 内允许一次预按（allow_prequeue=True
      且 prequeue_open）；个人 CD 闸（cd_floor）永远先于预按窗，防止把
      心爆/星辰/灭的个人 CD 当成 GCD 尾巴提前放行。
    · CD 类拒绝后 REJECT_RETRY_FLOOR 内不按该技能（服务器明确说了没准备好）。
    证据全部来自本地日志事实（账上账/回执增量/UIERR 文本），零战斗中被
    封锁的 API。无证据时（cd_floor 空、local_gcd_until 过去）恒放行。"""
    if now < cd_floor.get(skill, 0.0):
        return True
    if now < local_gcd_until:
        return not (allow_prequeue and prequeue_open(
            now, local_gcd_until, prequeued_gcd_until))
    return False


def prequeue_eligible(skill, star_left=None, swd_left=None, mb_left=None):
    """★预按资格（纯函数）：只有「无个人 CD」或「个人 CD 已归零」的技能
    才允许进 GCD 尾巴预按窗；其余技能等闸到期后正常按。
    · DoT（2944/15286）：无个人 CD，恒可预按；
    · 心爆 8092：仅 mb_left==0；星辰/灭：仅 left==0（≤2 的就绪阈值太粗）；
    · 鞭笞：不预按，严格等本地 GCD 到期后立即按（避免吞键补按拖延）。"""
    if skill == FILL_PRESS_ID:
        return False       # 鞭笞只在 GCD 到期后按，杜绝「预按吞键→晚补按」
    if skill in (2944, 15286):
        return True
    if skill == 8092:
        return mb_left == 0
    if skill == STAR_PRESS_ID:
        return star_left == 0
    if skill == SWD_PRESS_ID:
        return swd_left == 0
    return False


def prequeue_reject_floor(gcd_due, now):
    """★预按被拒后的重按下限（纯函数）：钉回原 GCD 到期点，不追加 1.3/1.45s。
    gcd_due 无效/已在过去 → now（立即到期重试，由下一拍决定）。"""
    if not isinstance(gcd_due, (int, float)) or gcd_due <= now:
        return now
    return float(gcd_due)


def prequeue_pin_applies(preq_info, why):
    """★预按拒是否走「钉回 GCD 到期点」例外（纯函数）。
    通道类拒绝（另外一个动作=鞭子引导 ~3s）不吃例外，保持原推闸逻辑。"""
    return bool(preq_info) and '另外一个动作' not in (why or '')


def mb_cd_floor(pts, mb_learn):
    """★心爆个人 CD 闸（纯函数）：成功回执按压时刻 pts → 重按下限。
    clamp(PBRMBCD_LEARN, 3, 8) + MB_CD_EPS；学习值不可读 → 先验 5.5。"""
    if isinstance(mb_learn, (int, float)) and mb_learn > 0:
        cd = min(8.0, max(3.0, float(mb_learn)))
    else:
        cd = MB_CD_FALLBACK
    return pts + cd + MB_CD_EPS


def classify_reject(msg):
    """拒绝文本 → 人类可读分类。未识别返回原文。

    分类顺序有意为之：先判定「非技能问题」的类别（死亡/打断/移动/距离/目标），
    优先级高于 CD——例如「你死了」不应被当成 CD 退避。
    """
    if not msg:
        return None
    for pat in REJECT_DEAD:
        if pat in msg:
            return f'玩家死亡（{msg}）'
    for pat in REJECT_INTERRUPT:
        if pat in msg:
            return f'受击打断（{msg}）'
    for pat in REJECT_MOVING:
        if pat in msg:
            return f'移动中（{msg}）'
    for pat in REJECT_RANGE:
        if pat in msg:
            return f'距离太远（{msg}）'
    for pat in REJECT_TARGET:
        if pat in msg:
            return f'目标无效（{msg}）'
    for pat in REJECT_RESOURCE:
        if pat in msg:
            return f'资源不足（{msg}）'
    for pat in REJECT_CD:
        if pat in msg:
            return f'冷却未到 / GCD（{msg}）'
    return f'其它（{msg}）'


def is_cd_rejection(why):
    """这个拒绝是否真是「CD 未到 / GCD」类（需退避/供 CD 常数校准）？"""
    return bool(why) and ('冷却未到' in why)


def is_transient_rejection(why):
    """瞬态拒绝 = 等下一拍就会好，**绝不该降频**。
    受击打断 / 移动中 / GCD / 目标正在死亡——都是瞬态。
    """
    if not why:
        return False
    return any(k in why for k in ('被打断', '移动中', '冷却未到'))


def reject_reason(name, rcpt, uierr_n, uierr_msg, mbfail_n, mbfail_sid):
    """→ 拒绝原因字符串 或 None（= 没有新拒绝事件 = 游戏没收到这次按压）。

    rcpt    = 按压时记的回执快照 ('m'|'s'|'w', 值, diag_snapshot)
    uierr_n = 当前 UIERR 计数（与 snapshot 比增量）
    只有「计数比快照大了」才说明本次按压有新的拒绝事件；
    计数没变 = 游戏没收到这次按压（调用方自己判断 GCD/链路）。
    """
    if not isinstance(rcpt, tuple) or len(rcpt) < 3:
        return None
    snap = rcpt[2]
    if not isinstance(snap, dict):
        return None
    snap_uierr = snap.get('uierr_n')
    snap_mbfail = snap.get('mbfail_n')
    if isinstance(uierr_n, int) and isinstance(snap_uierr, int) \
            and uierr_n > snap_uierr and uierr_msg:
        return classify_reject(uierr_msg)
    if isinstance(mbfail_n, int) and isinstance(snap_mbfail, int) \
            and mbfail_n > snap_mbfail:
        return f'施法失败事件（sid={mbfail_sid}）'
    return None


def parse_diag(diag):
    """→ (uierr_n, uierr_msg, mbfail_n, mbfail_sid)
    'n=1404;t=136776.3;msg=法术还没有准备好。' → (1404, '法术还没有准备好。', …)
    解析失败一律 None（不可判，绝不当作「无拒绝」）。

    ★2026-12-08 用途：这是「判断慢」的直接答案来源。PixelBridge castts-31
      已把 UI_ERROR_MESSAGE / UNIT_SPELLCAST_FAILED 导出成 _G.PBUIERR /
      _G.PBMBFAIL（带 n= 递增计数），但 cd_channel 只「变化即打印」，
      消费方（本文件）从未读取 → 落空原因对决策不可见。
      读两键实测 ~0.01ms（同 pbread 缓存命中价），可每拍读。"""
    def _kv(s):
        out = {}
        if not isinstance(s, str):
            return out
        for part in s.split(';'):
            if '=' in part:
                k, v = part.split('=', 1)
                out[k.strip()] = v.strip()
        return out

    def _int(x):
        try:
            return int(x)
        except (TypeError, ValueError):
            return None

    u = _kv((diag or {}).get('PBUIERR'))
    m = _kv((diag or {}).get('PBMBFAIL'))
    return (_int(u.get('n')), u.get('msg'), _int(m.get('n')), _int(m.get('sid')))


def decide(st, dotsecs=None, nxt=None, now=None, nxt_zero_for=0.0,
           star_left=None, swd_left=None, swd_ok=True, idle_gate=None,
           mb_left=None, mb_sensor_failed=False, swd_sensor_failed=False,
           star_sensor_failed=False, mb_synth=None, swd_synth=None,
           star_synth=None):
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
        # ★2026-12-11 用户定案：严格优先级，不允许填充技插队。
        #   星辰：心爆 + 拥抱 + 瘟疫 + 灭都冷却/不可用才可打；
        #   精神鞭笞：上述技能 + 星辰也都冷却才可打。
        #   瘟疫/拥抱的「冷却」= 已在目标账上（trio>0，插件无可刷新对象）；
        #   灭/星辰的「未建账」(None) ≠ 已冷却，必须先 bootstrap 确认真值。
        # ★合成 CD 优先于插件读数：客户端连续拒绝 = 插件 CD 是假值，
        #   用拒推定 CD 顶掉（mb/swd/star 各自），priority/填充分支才不假就绪。
        mb_eff = mb_synth if mb_synth is not None else mb_left
        swd_eff = swd_synth if swd_synth is not None else swd_left
        star_eff = star_synth if star_synth is not None else star_left
        mb_cd = mb_eff is not None and mb_eff > 0
        swd_cd = swd_eff is not None and swd_eff > SWD_READY_MAX
        star_cd = star_eff is not None and star_eff > STAR_READY_MAX
        # 时间基降级只表示「传感器不可用」，不伪称 CD；正常路径仍凭真值。
        mb_unavailable = mb_cd or mb_sensor_failed
        swd_unavailable = swd_cd or swd_sensor_failed
        star_unavailable = star_cd or star_sensor_failed
        # 鞭笞的 GCD 视界约 1.5s：心爆整秒 CD=1 时不能填，否则心爆到点撞鞭笞 GCD。
        mb_fill_unavailable = (mb_eff is not None and mb_eff > 1) or mb_sensor_failed
        dp_ve_up = trio[1] > 0 and trio[2] > 0
        all_dots_up = trio[0] > 0 and dp_ve_up
        _gate = idle_gate if idle_gate is not None else NINE_MIN_IDLE
        _mb_txt = f'{mb_eff:.0f}s' if mb_eff is not None else '未建账'
        _swd_txt = f'{swd_eff:.0f}s' if swd_eff is not None else '未建账'
        # ★鞭笞回切不等额外 idle_gate：所有高优先级技能都已证明不可用，
        #   立即进入本地 GCD 闸/到期按压；DoT/心爆 ≤1s 内到期的近窗不填，
        #   等插件过期点名或下一拍自然接管。
        _fill_gate_ok = min(trio[1], trio[2]) > FILL_DOT_GUARD and mb_fill_unavailable
        if all_dots_up and mb_fill_unavailable and swd_unavailable and star_unavailable and _fill_gate_ok:
            _star_txt = f'{star_eff:.0f}s' if star_eff is not None else '未建账'
            return (FILL_PRESS_ID,
                    f'心爆{_mb_txt}/灭{_swd_txt}/星辰{_star_txt} 全冷却'
                    f'（传感器降级 mb={mb_sensor_failed}/swd={swd_sensor_failed}'
                    f'/star={star_sensor_failed}）'
                    f' + 痛{trio[0]}s/瘟{trio[1]}s/拥{trio[2]}s → 按 0 精神鞭笞')
        # ★2026-12-11 用户实锤：就绪技能不吃 nxt_zero 持续门。
        #   插件 nxt=0 可能只是 GCD/待定；是否可按由本地 GCD 闸/预按闸决定，
        #   是否该按由优先级真值决定。继续让就绪分支等 0.4-1.6s = 「CD好了不打」。
        # 心爆就绪永远第一（即使插件 nxt=0 未点名）。
        # ★合成 CD 非 None 时，拒推定 CD 顶掉插件 000 → 不假就绪，防空按循环。
        if mb_eff == 0:
            return (8092,
                    f'震爆成品 CD=0 + 插件无技能可打 {nxt_zero_for:.1f}s'
                    f' → 按 8（优先于星辰/鞭子）')
        # 灭就绪优先于星辰；mb 不可判(None) 保持旧回退。
        if swd_eff is not None and swd_eff <= SWD_READY_MAX and mb_eff != 0:
            return (SWD_PRESS_ID,
                    f'灭就绪（剩 {swd_eff:.0f}s）'
                    f'+ 插件无技能可打 {nxt_zero_for:.1f}s → 按 [')
        # 星辰就绪也属于「已知真值」：strict 条件成立时不再等 nxt_zero 门。
        if mb_unavailable and dp_ve_up and swd_unavailable \
                and star_eff is not None and star_eff <= STAR_READY_MAX:
            return (STAR_PRESS_ID,
                    f'心爆{_mb_txt}/灭{_swd_txt} + 瘟疫/拥抱在账 + 星辰就绪'
                    f'（剩 {star_eff:.0f}s，传感器降级 mb={mb_sensor_failed}'
                    f'/swd={swd_sensor_failed}/star={star_sensor_failed}）→ 按 9')
        # ★bootstrap 必须保留 idle_gate：None 不等于就绪，nxt=0 刚开始时
        #   可能只是 GCD/待定，不能把「灭/星辰未建账」当成可按信号盲打。
        if nxt_zero_for < _gate:
            return None, '插件未点名（nxt=0，GCD 中/决策待定）→ 等'
        # 灭未建账先建账：不知道灭是否冷却，就绝不能越级打星辰/鞭笞。
        if swd_eff is None and swd_ok and not swd_sensor_failed:
            return (SWD_PRESS_ID,
                    f'灭未建账（/reload 后首按建账）'
                    f'+ 插件无技能可打 {nxt_zero_for:.1f}s → 按 [')
        # 星辰必须同时满足：心爆冷却 + 瘟疫/拥抱在账 + 灭已冷却。
        if mb_unavailable and dp_ve_up and swd_unavailable:
            if star_eff is None:
                # 星辰未建账也要先 bootstrap；只有确认星辰在 CD 后才轮到鞭笞。
                return (STAR_PRESS_ID,
                        '心爆/拥抱/瘟疫/灭全不可用 + 星辰未建账（首按建账）→ 按 9')
        return None, '高优先级技能未全部冷却/真值未建账 → 等（星辰/鞭笞不插队）'
    hit = SKILL_KEY.get(nx)
    if hit is None:
        if nx == 589:
            # ★用户 12-10 定案：痛=手动。跳过不按、不喂 fail_streak/退避；
            #   文案固定（主循环 reason 去抖按 sig 比对，不会刷屏）。
            return None, '痛=手动（用户 12-10 定案），跳过不按——痛补上后插件自动续走'
        return None, f'插件点名未知技能 {nx}（不按，不猜）'

    key, name, seg = hit
    if seg >= 0:
        left = trio[seg]
        tail = f'（账剩 {left}s）' if left else '（账无）'
    else:
        tail = ''
    return nx, f'插件点名 {name}({nx}) → 按 {key}{tail}'


def next_reject_backoff(streak, last, sid, now):
    """★连续 CD 拒绝的下一档退避（纯函数）：2s 起步翻倍封顶 10s。
    距上次同技能拒绝 >30s 重新计连续，避免跨 GCD/跨场次累计。"""
    prev = last.get(sid)
    n = 1 if prev is None or now - prev > REJECT_STREAK_RESET \
        else streak.get(sid, 0) + 1
    streak[sid] = n
    last[sid] = now
    return n, min(REJECT_BACKOFF_CAP,
                  REJECT_BACKOFF_START * (2 ** (n - 1)))


MB_FALLBACK_CD = 8.0    # 心爆学习值缺失时的兜底 CD（PixelBridge PB_MB_CD，11-19 实测）


def learn_floor_sec(sid, mb_learn_val):
    """★2026-12-11 修复③：CD 拒绝路径的个人 CD 地板时长（纯函数）。

    服务器拒绝「还没有准备好」= 真 CD 没走完 → 此刻起整个 CD 时长内必然仍不可用。
    心爆用运行时学习值（PBRMBCD_LEARN，PBRotate 在线更新）；缺失兜底 8.0。
    其它技能暂无学习值通道 → None（只走退避，不上地板）。
    """
    if sid == 8092:
        try:
            return float(mb_learn_val) if mb_learn_val else MB_FALLBACK_CD
        except (TypeError, ValueError):
            return MB_FALLBACK_CD
    return None


def clear_reject_backoff(streak, backoff, sid):
    """★[OK] 回执后清零拒绝退避：退避只防矛盾时空按，成功即退回插件真值。"""
    streak.pop(sid, None)
    backoff.pop(sid, None)


def infer_cd_left(cur, prev, prev_ts, now):
    """★2026-12-10 用户两问「判断慢/真值」的补齐层：
    PixelBridge 的 CD 导出在战斗中会从 NNN 退到 998/None（CD 到期/机密态）。
    旧逻辑把 None 当「未建账」→ 星辰每个 CD 周期都重新盲按，插队震爆。
    这里用「最后一次真实导出值 + 本地时间戳」推算剩余：
      cur != None → 直接采信（真值导出）
      cur == None 且 prev 已知 → max(0, prev - elapsed)
      无历史 → None（不猜）
    仍要和 SUCCEEDED/PBMBCAST 回执交叉；返回 float or None。"""
    if cur is not None:
        return float(cur)
    if not isinstance(prev, (int, float)) or not isinstance(prev_ts, (int, float)):
        return None
    elapsed = now - prev_ts
    if elapsed < -1.0:          # 时钟异常/倒退，不猜
        return float(prev)
    return max(0.0, float(prev) - elapsed)


def no_switch_hint(dotsecs, nxt, star_left=None, swd_left=None):
    """★2026-12-10 用户报「已经冷却了还不切」的量化仪器（纯函数）。
    插件点名 nx 而本地账证明有更早优先级技能 ready 时打一行；不改变按压，
    只为了前后对比（插件 gcdActive 修好前后这条的频率/持续时间）。
    自匹配豁免：点名 nx 即某 DoT 段位本尊而该段位恰缺（trio[i]<=0）→ 这是
    「DoT 缺失、插件点名补挂」的正确行为，不是不切，不报——
      nx=589 不报（痛已定手动，非故障）；nx=2944（瘟疫 seg1）trio[1]<=0 不报；
      nx=15286（拥抱 seg2）trio[2]<=0 不报。★2026-12-13 第四刀。
    返回 str 或 None。"""
    nx = int(nxt) if isinstance(nxt, (int, float)) else None
    if not nx or nx == 589:
        return None
    trio = parse_dotsecs(dotsecs or '')
    if trio is None:
        return None
    if (nx == 2944 and trio[1] <= 0) or (nx == 15286 and trio[2] <= 0):
        return None
    ready = []
    if trio[0] <= 0:
        ready.append('痛缺')
    if trio[1] <= 0:
        ready.append('瘟缺')
    if trio[2] <= 0:
        ready.append('拥缺')
    if star_left is not None and star_left <= STAR_READY_MAX:
        ready.append(f'星辰{star_left:.0f}s')
    if swd_left is not None and swd_left <= SWD_READY_MAX:
        ready.append(f'灭{swd_left:.0f}s')
    if not ready:
        return None
    name = SKILL_KEY.get(nx, (None, str(nx), None))[1]
    return (f'[不切] 本地 ready={"+".join(ready)} 但插件点名 '
            f'{name}({nx})（观察）')


def main():
    ap = argparse.ArgumentParser(
        description='战斗中自动施放：跟随 PBRotate nxt 决策（6瘟疫/7拥抱/8心爆；痛=手动）')
    ap.add_argument('-w', '--watch', type=float, default=0, help='运行秒数，0=常驻')
    ap.add_argument('--dry', action='store_true', help='只打印不按键')
    ap.add_argument('--poll', type=float, default=0.12, help='轮询间隔秒')
    a = ap.parse_args()

    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    # ★双开互踩实证（02:19-02:25：pid 23964/44152 两套按压序号交错）。
    # 部署新代码前旧实例必须先停；这里的锁再兜住所有后续重复拉起路径。
    lock_fd = acquire_single_instance()
    if lock_fd is None:
        log('[FATAL] 已有 dot_autopress 实例持有锁，拒绝双开（互踩 GCD 曾致优先级错乱）')
        return 3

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
    _HB_PATH = os.path.join(HERE, 'dot_autopress.hb')
    _last_hb = [time.time()]
    HEARTBEAT_STALE_S = 45.0      # 超过此秒数无心跳进展 → 判卡死自杀
    zero_since = [None]           # nxt 连续为 0 的起点（规则C 持续门）
    fail_streak = [0]             # 连续「按了但账没上」次数
    backoff_until = [0.0]         # 退避截止墙钟
    last_backoff_sec = [None]     # 退避提示整秒去抖（独立于决策行 reason 去抖，
                                  #   谁也不覆盖谁；backoff 提示不再蹭 last_reason）
    mb_stall_until = [0.0]        # ★心爆降频截止：连续无回执 ≥ MB_STALL_AFTER 后暂停点名
    mb_fail_streak = [0]          # 连续按 8 无 SUCCEEDED 回执次数
    mb_rejected_at = [0.0]        # ★2026-12-08：「冷却未到」拒绝时刻（CD 下界证据，供常数校准）
    # ★2026-12-11 拒绝回写退避：每技能连续 CD 类拒绝计数 + 退避截止墙钟。
    #   收到 [OK] 回执立即清零（退避只防矛盾时空按，不吞正常节奏）。
    reject_streak = {}            # sid → 连续 CD 类拒绝次数
    reject_last = {}              # sid → 上次 CD 类拒绝墙钟（30s 连续窗）
    reject_backoff = {}           # sid → 退避截止墙钟（拒推定 CD 的依据）
    swd_stall_until = [0.0]       # ★灭降频：连续无回执 → 暂停盲按引导
    swd_fail_streak = [0]         # 连续按 [ 无回执次数
    # ★盲按动态退避（用户令「那你就换呀」）：建账盲按被拒一次 → 间隔翻倍，
    #   封顶=该技能 CD 常数（星辰30/灭18，用户定案）；建账成功复位 5s。
    #   依据=「法术还没有准备好」拒绝事实（UIERR 1600 次的教训：5s 硬刷
    #   在 30s CD 面前就是 6 连空按）。
    blind_wait = {STAR_PRESS_ID: 5.0, SWD_PRESS_ID: 5.0}
    blind_cap = {STAR_PRESS_ID: 30.0, SWD_PRESS_ID: 18.0}
    fg_logged = [False]           # 前台跳过提示去重（02:34:15-22 刷屏修复）
    # ★本地证据 GCD 闸（2026-12-09）：全局闸截止墙钟 + 各技能重按下限。
    local_gcd_until = [0.0]       # 任意成功回执后 pts+LOCAL_GCD_AFTER_OK
    prequeued_gcd_until = [0.0]   # ★GCD 尾巴预按：已预按过的那轮 GCD 截止（防多次）
    cd_floor = {}                 # sid → CD 类拒绝后的重按下限墙钟
    last_noswitch = None          # [不切] 仪器行去抖（同态不刷，变化再打）
    # ★CD 真值推断层：最近一次真实导出 + 时间戳（infer_cd_left 用）。
    cd_track = {'star': [None, 0.0], 'swd': [None, 0.0], 'mb': [None, 0.0]}
    # ★CD 传感器时间基降级：战斗中连续 None >60s 才启用，恢复可读立即撤销。
    cd_none_since = {'mb': [None], 'swd': [None], 'star': [None]}
    cd_sensor_logged = {'mb': [False], 'swd': [False], 'star': [False]}

    # ★2026-12-08 死亡可观测（本次实战 dot_autopress 静默消失、err.log 空的教训）：
    #   ①未捕获异常不再只进 stderr（GBK 环境可能吞掉），同步落 LOG+时间戳
    #   ②空闲心跳：每 5 分钟一行，把「健康但空闲」与「静默死亡」分开——
    #     死亡窗口从此可定位到 5 分钟内，而不是 35 分钟后靠 prod_status 才发现
    def _excepthook(et, ev, tb):
        import traceback
        try:
            log('[CRASH] 未捕获异常 → ' + ''.join(
                traceback.format_exception(et, ev, tb))[-2000:])
        except Exception:
            pass
        sys.__excepthook__(et, ev, tb)
    sys.excepthook = _excepthook
    hb_last = [time.time()]
    HEARTBEAT_SEC = 300.0

    while True:
        if a.watch > 0 and time.time() - t0 > a.watch:
            break
        # ★2026-12-12 01:1x 心跳自愈：pbread RPM 战斗中偶发挂起（实测单调用
        #   >100s 无返回，进程活着但循环停摆）→ 每拍写心跳时间戳；
        #   上拍心跳距今 >HEARTBEAT_STALE_S → 自杀退出（prod_status 红 +
        #   用户/看护重拉）。卡死从「永久停摆」降级为「30s 自愈」。
        try:
            with open(_HB_PATH, 'w') as _f:
                _f.write(str(time.time()))
        except Exception:
            pass
        if _last_hb[0] and time.time() - _last_hb[0] > HEARTBEAT_STALE_S:
            log(f'[!] 主循环卡死 {time.time()-_last_hb[0]:.0f}s → 自杀退出（看护重拉）')
            break
        _last_hb[0] = time.time()
        _t = time.monotonic()
        st = read_state()
        _dt = time.monotonic() - _t
        if _dt > 0.5:
            log(f'  [SLOW] read_state {_dt:.2f}s（>0.5s，可能错过 nxt 窗口）')
        # ★2026-12-12 01:2x 终极读路：一次 cd_mem.json 文件读拿全部决策输入
        #   （nxt/dotsecs/CD 全套 + mbcast/mblearn/diag，cd_channel 0.25s 级产出）。
        #   pbread 战斗中全表走查 0.6-2.7s/键 × 10 键 = 6-9s/拍 的根源整段绕开。
        #   cd_mem 不新鲜（>8s）才回退 pbread 老路（保底不瞎）。
        _t = time.monotonic()
        _cm_ok = False
        _cm = None
        for _try in range(3):        # ★replace 窗口 <10ms，重试基本必中
            try:
                _cm = json.load(open(CD_MEM_PATH, encoding='utf-8'))
                break
            except PermissionError:
                time.sleep(0.01)
            except Exception:
                break
        try:
            if _cm is not None:
                _cm_ok = time.time() - _cm.get('ts', 0) < 8.0
        except Exception:
            _cm_ok = False
        if _cm_ok:
            _sp = _cm.get('spells', {})
            def _cl(name):
                _e = _sp.get(name) or {}
                _l = _e.get('left')
                return int(_l) if isinstance(_l, (int, float)) else None
            def _dot2(pos):
                _ds = _cm.get('raw_dotsecs') or ''
                if isinstance(_ds, str) and len(_ds) >= pos + 2 and _ds[pos:pos+2].isdigit():
                    return int(_ds[pos:pos+2])
                return None
            nxt = _cm.get('nxt')
            nxt = int(nxt) if isinstance(nxt, (int, float)) else 0
            _harm = None
            dotsecs = _cm.get('raw_dotsecs')
            mbcast = _cm.get('mbcast')
            mb_learn = _cm.get('mblearn')
            _dg = _cm.get('diag') or {}
            diag = {'PBUIERR': _dg.get('PBUIERR'), 'PBMBFAIL': _dg.get('PBMBFAIL')}
            gcd_left = _cm.get('gcd')
            star_left = _cl('星辰碎片')
            swd_left = _cl('灭')
            mbcd_left = _cl('震爆')
            _dt = time.monotonic() - _t
        else:
            dotsecs, nxt, _harm = read_ledger(gr_box)
            _dt = time.monotonic() - _t
            if _dt > 0.5:
                log(f'  [SLOW] read_ledger {_dt:.2f}s（>0.5s，可能错过 nxt 窗口）')
            _t = time.monotonic()
            star_left, mbcast, gcd_left, swd_left, diag, mb_learn, mbcd_left = read_cd_globals(gr_box)
            _dt = time.monotonic() - _t
            if _dt > 0.5:
                log(f'  [SLOW] read_cd_globals {_dt:.2f}s（>0.5s，可能错过 nxt 窗口）')
        uierr_n, uierr_msg, mbfail_n, mbfail_sid = parse_diag(diag)
        now = time.time()
        # nxt 连续为 0 的时长（用于区分「GCD 中」与「真的无技能可打」）
        nx_now = int(nxt) if isinstance(nxt, (int, float)) else 0
        if nx_now:
            zero_since[0] = None
        elif zero_since[0] is None:
            zero_since[0] = now
        zero_for = (now - zero_since[0]) if zero_since[0] else 0.0

        # ★合成 CD：每拍从拒绝退避算拒推定 CD（退避剩余），优先于插件 CD 读数。
        #   收到 [OK] 回执后清零，退回插件真值。
        synth = {}
        for _sk, _id in (('mb', 8092), ('swd', SWD_PRESS_ID),
                         ('star', STAR_PRESS_ID)):
            _until = reject_backoff.get(_id, 0.0)
            if _until > now:
                synth[_sk] = max(0.0, min(_until - now, REJECT_BACKOFF_CAP))
            else:
                synth[_sk] = None
        # ★CD 真值推断：PBMBCD/PBSTARCD/PBSWDCD 在 CD 到期/机密态会回 None。
        #   用最近一次真实导出 + 本地时钟推算；None 无历史不猜。
        _star_raw = infer_cd_left(star_left, cd_track['star'][0],
                                  cd_track['star'][1], now)
        _swd_raw = infer_cd_left(swd_left, cd_track['swd'][0],
                                 cd_track['swd'][1], now)
        _mb_raw = infer_cd_left(mbcd_left, cd_track['mb'][0],
                                cd_track['mb'][1], now)
        # ★合成 CD 顶掉插件假就绪读数：退避剩余优先，无退避用插件/推算真值。
        star_dec = synth.get('star') if synth.get('star') is not None else _star_raw
        swd_dec = synth.get('swd') if synth.get('swd') is not None else _swd_raw
        mbcd_dec = synth.get('mb') if synth.get('mb') is not None else _mb_raw
        if star_left is not None:
            cd_track['star'][0], cd_track['star'][1] = float(star_left), now
        if swd_left is not None:
            cd_track['swd'][0], cd_track['swd'][1] = float(swd_left), now
        if mbcd_left is not None:
            cd_track['mb'][0], cd_track['mb'][1] = float(mbcd_left), now
        # 战斗中连续不可读才计降级时钟；脱战/恢复可读立即复位，防周期性闪烁。
        sensor_failed = {}
        for _key, _val, _label in (('mb', mbcd_dec, 'PBMBCD'),
                                   ('swd', swd_dec, 'PBSWDCD'),
                                   ('star', star_dec, 'PBSTARCD')):
            if st and st.get('combat') and _val is None:
                if cd_none_since[_key][0] is None:
                    cd_none_since[_key][0] = now
            else:
                cd_none_since[_key][0] = None
                cd_sensor_logged[_key][0] = False
            _since = cd_none_since[_key][0]
            sensor_failed[_key] = bool(
                _since is not None and now - _since >= CD_SENSOR_DEGRADE_AFTER)
            if sensor_failed[_key] and not cd_sensor_logged[_key][0]:
                log(f'  [降级] {_label} 战斗中连续 None '
                    f'≥{CD_SENSOR_DEGRADE_AFTER:.0f}s → 按传感器不可用放行星辰/鞭笞'
                    '（不谎称在 CD）')
                cd_sensor_logged[_key][0] = True
        # ★规则C门动态化（2026-12-09 latency_audit 基线：填充门值中位 1.9s/
        #   max 5.5s，>2s 26 次——PBGCD 可读时 1.6s 固定门纯属多等）。
        #   PBGCD==0（GCD 真结束）→ 门降 0.4s；不可读/仍 >0 → 1.6s 兜底。
        idle_gate = 0.4 if (isinstance(gcd_left, int) and gcd_left == 0) else None
        skill, why = decide(st, dotsecs, nxt, now=now, nxt_zero_for=zero_for,
                            star_left=star_dec, swd_left=swd_dec,
                            swd_ok=now >= swd_stall_until[0],
                            idle_gate=idle_gate, mb_left=mbcd_dec,
                            mb_sensor_failed=sensor_failed['mb'],
                            swd_sensor_failed=sensor_failed['swd'],
                            star_sensor_failed=sensor_failed['star'],
                            mb_synth=synth.get('mb'),
                            swd_synth=synth.get('swd'),
                            star_synth=synth.get('star'))
        # ★全技能 GCD 门：PBGCD>0 → 推迟一拍，零盲按（见 gcd_blocked）。
        if gcd_blocked(skill, gcd_left):
            skill, why = None, f'GCD 剩 {gcd_left}s → 按压推迟一拍→ 等'
        # ★2026-12-12 02:5x 星辰缓冲地板：PBSTARCD 整秒导出截断（剩 0.9s 显示
        #   000）→ decide 判就绪 → 服务器拒（244ms 实锤）。星辰被拒后 1.2s 内
        #   主循环拦截（decide 是纯函数拿不到 reject_backoff，在此层做）。
        if skill == STAR_PRESS_ID:
            _now_s = time.time()
            _star_rej = reject_backoff.get(STAR_PRESS_ID, 0.0)
            if _now_s < _star_rej:
                skill = None
                why = '星辰缓冲地板: 退避余 %.1fs' % (_star_rej - _now_s)
        if skill == SWD_PRESS_ID:
            _now_s2 = time.time()
            _swd_rej = reject_backoff.get(SWD_PRESS_ID, 0.0)
            if _now_s2 < _swd_rej:
                skill = None
                why = '灭缓冲地板: 退避余 %.1fs' % (_swd_rej - _now_s2)
        #   避免给每拍热路径再叠一次 read_string（SLOW 打点已证明读耗时敏感）。
        _pbrwhy = None
        if skill is None and not nx_now and gr_box[0] is not None:
            try:
                _pbrwhy = gr_box[0].read_string('PBRWhy')
            except Exception:
                _pbrwhy = None
        if skill is None and not nx_now and _pbrwhy and _pbrwhy != '-' \
                and _pbrwhy not in (why or ''):
            why = (why or '') + f'（PBRWhy={_pbrwhy}）'
        # ★[不切] 仪器：本地 ready 但插件点名别的技能。不干预，只量化
        #   用户报的「已冷却了还不切」；去抖同态只打一行，变化再打。
        if skill is None and nx_now:
            _hint = no_switch_hint(dotsecs, nxt, star_left, swd_left)
            if _hint:
                _hsig = re.sub(r'[0-9.]+', 'N', _hint)
                if _hsig != last_noswitch:
                    log('  · ' + _hint)
                    last_noswitch = _hsig
        else:
            last_noswitch = None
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
            # ★prequeue 预按元数据：被拒/吞键后冷却记账压回 GCD 到期点，
            #   让「到期一次」真能落在到期点，而不是被 COOLDOWN 拖到 +0.9s。
            _preq_info = (rcpt[2] if isinstance(rcpt, tuple) and len(rcpt) > 2
                          and isinstance(rcpt[2], dict) and rcpt[2].get('preq')
                          else None)
            # ★预按成功后新 GCD 从原到期点起算（不是预按时刻 pts），
            #   否则下一轮预按窗整窗落在真 GCD 里，每轮 3 按全废。
            _gate_base = (_preq_info['gcd_due'] if _preq_info else pts)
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
            elif sid == FILL_PRESS_ID:
                limit = FILL_PENDING_SEC
            else:
                limit = MB_PENDING_SEC
            if seg >= 0 and trio and trio[seg] > 0:
                log(f'  [OK] {SKILL_KEY[sid][1]} 已上账 {trio[seg]}s')
                fail_streak[0] = 0        # 能上账 = 按键链路正常
                clear_reject_backoff(reject_streak, reject_backoff, sid)
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                del pending[sid]
            elif (sid == STAR_PRESS_ID and star_left is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 's'
                  and star_left >= rcpt[1] + 5):
                # ★星辰回执：PBSTARCD 跳涨（施法前 ≤2s → 施法后 ≈30）
                log(f'  [OK] 星辰碎片 回执（剩 {star_left:.0f}s）')
                clear_reject_backoff(reject_streak, reject_backoff, STAR_PRESS_ID)
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                del pending[sid]
            elif (sid == SWD_PRESS_ID and swd_left is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 'w'
                  and swd_left >= rcpt[1] + 5):
                # ★灭回执：PBSWDCD 跳涨（施法前 ≤2s → 施法后 ≈18）
                log(f'  [OK] 暗言术：灭 回执（剩 {swd_left:.0f}s）')
                fail_streak[0] = 0
                clear_reject_backoff(reject_streak, reject_backoff, SWD_PRESS_ID)
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                del pending[sid]
            elif (sid == SWD_PRESS_ID and swd_left is not None
                  and rcpt is None):
                # ★建账型按压确认（06:18 实战卡点）：按压时 998/None 无从
                #   记快照，账一旦出现（无论数值）= 施法落地 + 账已建，
                #   不再重按刷屏、不再挡星辰的名额。
                log(f'  [OK] 暗言术：灭 账已建立（剩 {swd_left:.0f}s）')
                fail_streak[0] = 0
                clear_reject_backoff(reject_streak, reject_backoff, SWD_PRESS_ID)
                blind_wait[SWD_PRESS_ID] = 5.0   # 建账成功 → 退避复位
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                del pending[sid]
            elif (sid == STAR_PRESS_ID and star_left is not None
                  and rcpt is None):
                # ★星辰建账确认（镜像灭）：按压时 998/None，账出现=落地+建账
                log(f'  [OK] 星辰碎片 账已建立（剩 {star_left:.0f}s）')
                clear_reject_backoff(reject_streak, reject_backoff, STAR_PRESS_ID)
                blind_wait[STAR_PRESS_ID] = 5.0   # 建账成功 → 退避复位
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                del pending[sid]

            elif (sid == 8092 and mbcast is not None
                  and isinstance(rcpt, tuple) and rcpt[0] == 'm'
                  and mbcast > rcpt[1]):
                # ★心爆回执（PBRotate v16-mbreceipt 的 _G.PBRMBCAST 计数增量）：
                #   02:0x 三场实锤按 8 零回执零反馈 → 2s 盲重试；有回执才算落地。
                log('  [OK] 心灵震爆 回执（PBRMBCAST 增量）')
                fail_streak[0] = 0
                mb_fail_streak[0] = 0
                clear_reject_backoff(reject_streak, reject_backoff, 8092)
                local_gcd_until[0] = max(local_gcd_until[0],
                                         _gate_base + LOCAL_GCD_AFTER_OK)
                # ★个人 CD 闸：压满学习 CD，插件 mb 账滞后时不再每 1.5s 空按
                _mfl = mb_cd_floor(_gate_base, mb_learn)
                if _mfl > cd_floor.get(8092, 0.0):
                    cd_floor[8092] = _mfl
                del pending[sid]
            # ★prequeue 吞键早退（必须在所有成功回执分支之后）：
            #   GCD 吐键不产生 UIERR 也不产生回执，不能挂满窗口把到期重按
            #   拖到 +1.5s；也不计 fail_streak。0.5s 余量盖住慢回执尾部。
            elif (_preq_info and time.time() > _preq_info.get('gcd_due', 0.0) + 0.5
                  and not reject_reason(SKILL_KEY[sid][1], rcpt, uierr_n,
                                        uierr_msg, mbfail_n, mbfail_sid)):
                _due = prequeue_reject_floor(_preq_info.get('gcd_due'), time.time())
                cd_floor[sid] = _due
                last_press[sid] = min(last_press.get(sid, time.time()),
                                      _due - COOLDOWN)
                log('  [·] 预按无回执（可能被吞）→ 到期放行，冷却记账压回')
                del pending[sid]
            elif reject_reason(SKILL_KEY[sid][1], rcpt, uierr_n, uierr_msg,
                               mbfail_n, mbfail_sid):
                # ★★ 2026-12-08 拒绝早退（本次「判断太慢」修复的主体）★★
                #   旧路径：按完必等满窗口（DoT 3.0s / MB 1.8s / 星·灭 2.5s）
                #   才能判「没上账」，期间该技能被 pending 封死不再按。
                #   历史实销：MB 落空 359 次 × 1.8s、DoT 落空 154 次 × 3.0s。
                #   新路径：UIERR/PBMBFAIL 计数一旦增量（= 游戏已明确回答「拒了」），
                #   当拍就拿原因结案，**零额外等待**。
                #   安全性：计数未增 → 不进此分支（说明游戏没收到键，走原超时分派）；
                #   与 GCD 吐键互斥（吐键不产生 UIERR），两种情形不会互相掩盖。
                _why = reject_reason(SKILL_KEY[sid][1], rcpt, uierr_n, uierr_msg,
                                     mbfail_n, mbfail_sid)
                _waited = (time.time() - pts) * 1000.0
                log(f'  [拒] {SKILL_KEY[sid][1]} 按后 {_waited:.0f}ms 被拒（早退）：{_why}')
                # ★prequeue：GCD 类预按被拒=「我按早了」，重按钉回原 GCD 到期点，
                #   不计 CD 证据、不翻盲按退避、不污染 mb_rejected_at；
                #   通道类（另外一个动作）不吃这个例外，保持原逻辑。
                if prequeue_pin_applies(_preq_info, _why):
                    _due = prequeue_reject_floor(_preq_info.get('gcd_due'), time.time())
                    cd_floor[sid] = _due
                    last_press[sid] = min(last_press.get(sid, time.time()),
                                          _due - COOLDOWN)
                    log('  [·] 预按被拒（按早了）→ 重按钉回 GCD 到期点')
                elif is_cd_rejection(_why):
                    # ★鞭笞专用：它只在全冷却 strict 分支被选中，拒绝即 GCD 残余，
                    #   0.25s 后重试并压回单键冷却；不吃 1.3s 技能底/1.45s 全局闸。
                    #   通道类仍走通用逻辑（另一个动作 ~3s，不能短等连按）。
                    if sid == FILL_PRESS_ID and '另外一个动作' not in _why:
                        _retry = time.time() + FILL_GCD_RETRY
                        cd_floor[sid] = _retry
                        last_press[sid] = min(last_press.get(sid, time.time()),
                                              _retry - COOLDOWN)
                        log(f'  [·] 鞭笞撞 GCD → {FILL_GCD_RETRY:.2f}s 后重试'
                            '（全冷却专用，不吃 1.3s 拒绝底）')
                    else:
                        if sid == 8092:
                            mb_rejected_at[0] = time.time()
                        # ★鞭笞通道忙无回执可清零：保持旧通道推闸，不进递进退避，
                        #   否则连续 4 次后 cd_floor 钉死 10s，填充整场报废。
                        if sid == FILL_PRESS_ID and '另外一个动作' in _why:
                            _now = time.time()
                            cd_floor[sid] = _now + REJECT_RETRY_FLOOR
                            local_gcd_until[0] = max(local_gcd_until[0],
                                                     _now + CHANNEL_BUSY_FLOOR)
                            log('  [·] 鞭笞通道忙 → 保留通道推闸，不进递进退避')
                        else:
                            # ★2026-12-11 拒绝回写退避：连续 CD 类拒绝 → 递进退避
                            #   2s 起步、逐次翻倍、封顶 10s；收到 [OK] 立即清零。
                            #   同时写 reject_backoff 让合成 CD 顶掉插件假就绪读数。
                            _now = time.time()
                            _streak, _wait = next_reject_backoff(
                                reject_streak, reject_last, sid, _now)
                            _floor = _now + _wait
                            # ★2026-12-11 修复③：CD 拒绝即「服务器说真 CD 没走完」
                            #   → 此刻起整个学习时长内必然仍不可用 → 用学习值上
                            #   个人 CD 地板（与 [OK] 回执分支的 mb_cd_floor 对称）。
                            #   堵住「0 成功 → 地板永不上 → 30s 衰减后重蹈」死锁。
                            #   学习值缺失（None）不上——那种技能只有退避。
                            #   取 max(退避, 学习地板)：退避可能更长（连续拒绝）。
                            _learn = learn_floor_sec(sid, mb_learn)
                            if _learn:
                                _lfloor = _now + _learn
                                if _lfloor > _floor:
                                    _floor = _lfloor
                            cd_floor[sid] = _floor
                            reject_backoff[sid] = _now + _wait
                            log(f'  [·] {SKILL_KEY[sid][1]} 连续 CD 拒绝 {_streak} 次'
                                f' → 退避 {_wait:.0f}s（拒推定 CD 顶掉插件读数）'
                                + (f'；CD 地板 {_learn:.1f}s' if _learn else ''))
                            # GCD 证据类（无个人 CD）被拒 → 全局闸后移：
                            # 跨技能不再撞同一个 GCD（见 REJECT_GCD_EVIDENCE_IDS）。
                            if sid in REJECT_GCD_EVIDENCE_IDS:
                                _gfloor = (CHANNEL_BUSY_FLOOR
                                           if '另外一个动作' in _why else REJECT_GLOBAL_FLOOR)
                                local_gcd_until[0] = max(local_gcd_until[0],
                                                         _now + _gfloor)
                            # 冷却类 = 真实约束 → 让 blind 退避接管（下一步会翻倍）
                            if sid in (STAR_PRESS_ID, SWD_PRESS_ID):
                                blind_wait[sid] = min(blind_cap[sid], blind_wait[sid] * 2)
                                log(f'  [·] 冷却未到 → 盲按间隔 {blind_wait[sid]:.0f}s')
                else:
                    # 环境类（被打断/距离/目标/移动/资源/死亡）
                    # → **不计失败、不降频**，下一拍自然重试
                    log('  [·] 环境类拒绝（非 CD）→ 不计失败、不降频，下一拍重试')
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
                        f'（连续 {fail_streak[0]} 次）→ 1.5s 单键退避')
                    cd_floor[sid] = time.time() + 1.5  # star/病灶B: 账缺 1.5s 单键退避（防 0.5s 密集重按）
                    # ★2026-12-13：20s 全局退避只挂在「战斗中账缺」分支。
                    #   此前它在 _ooc 分支里读战斗段累加的 fail_streak →
                    #   嘴上打「不计失败」却仍每场战斗结束白退避 20s（12-07 想消灭的假阳性回流）。
                    #   注意账缺≠链路坏（抵抗/驱散会虚挂 18s），故保留连续计数门槛。
                    if fail_streak[0] >= FAIL_BACKOFF_AFTER:
                        backoff_until[0] = time.time() + FAIL_BACKOFF_SEC
                        fail_streak[0] = 0
                        log(f'  [!!] 连续按键未能生效 → 退避 {FAIL_BACKOFF_SEC:.0f}s。'
                            '请检查：①游戏内是否开着聊天框/输入框 '
                            '②动作条第 7 条第 1 格是否真的是痛 '
                            '③游戏窗口是否有焦点')
                elif seg >= 0 and _ooc:
                    log(f'  [·] {SKILL_KEY[sid][1]} 核对窗撞上脱战清账 → 不计失败、不跨场携带计数')
                    fail_streak[0] = 0
                elif sid == 8092:
                    # ★心爆无回执分级：读通道不可用（mbcast None，/reload 后
                    #   GlobalReader 未重建）→ 静默丢弃；近 1.6s 内按过其它键
                    #   （GCD 吞键）→ 静默丢弃；真无回执 → 计数 → 降频。
                    _other = [time.time() - t2 for s2, t2 in last_press.items()
                              if s2 != 8092 and t2]
                    _gcd_swallow = bool(_other) and min(_other) < 1.6
                    _why = reject_reason('心灵震爆', rcpt, uierr_n, uierr_msg,
                                         mbfail_n, mbfail_sid)
                    if mbcast is None:
                        log('  [·] 心爆回执通道不可读（PBRMBCAST None）→ 不计失败')
                    elif _why:
                        # ★2026-12-08：读到了拒绝原因 → 按原因分流，
                        #   不再一律计失败/降频（这就是「判断太慢」的直接修复）。
                        #   历史 5134 次 UIERR 实测：42.3% 的拒绝不是 CD 问题
                        #   （被打断 2.7% / 距离 3.3% / 目标 10.6% / 移动 4.2%
                        #   / 死亡 3.0% / 资源 3.9% …）——全被当成「链路故障」
                        #   累加 fail_streak，触发 20s 全局退避 / 10s 降频。
                        mb_fail_streak[0] = 0
                        log(f'  [拒] 心灵震爆 被拒：{_why}')
                        if is_cd_rejection(_why):
                            mb_rejected_at[0] = time.time()
                            # ★2026-12-11 拒绝回写退避（同 pending 循环）。
                            _now = time.time()
                            _streak, _wait = next_reject_backoff(
                                reject_streak, reject_last, 8092, _now)
                            cd_floor[8092] = _now + _wait
                            reject_backoff[8092] = _now + _wait
                            log(f'  [·] 心灵震爆 连续 CD 拒绝 {_streak} 次'
                                f' → 退避 {_wait:.0f}s（拒推定 CD 顶掉插件读数）')
                        elif is_transient_rejection(_why):
                            log('  [·] 瞬态拒绝（打断/移动/GCD）→ 下一拍直接重试')
                        else:
                            log('  [·] 环境/资源类拒绝（非 CD）→ 不降频、不计失败')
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
                  and (star_dec if skill == STAR_PRESS_ID else swd_dec) is None)
        _cd_needed = blind_wait.get(skill, 5.0) if _blind else COOLDOWN
        # ★本地证据闸（2026-12-09）：成功回执后 1.75s 全局不按；CD 类拒绝后
        #   1.3s 该技能不重按。战斗中 PBGCD 不可靠（CLEU 机密 → gcdUntil
        #   停更），本地事实是唯一可靠闸。闸激活时用独立 reason（去抖后
        #   ★2026-12-11：GCD 尾巴 PREQUEUE_WINDOW 内放行一次预按（用户定案：
        #   翻页延迟藏进 GCD；被拒不惩罚，重按钉回 GCD 到期点）。资格门：
        #   无个人 CD / 个人 CD 已归零才允许预按（prequeue_eligible）。
        _prequeue = bool(skill) and prequeue_eligible(
            skill, star_left=star_dec, swd_left=swd_dec, mb_left=mbcd_dec
        ) and prequeue_open(time.time(), local_gcd_until[0],
                            prequeued_gcd_until[0])
        # 个人 CD 闸先于预按窗：cd_floor 未到期绝不标 prequeue（否则 diag 会
        #   把一次普通 CD 拒绝误当「按早了」，把重按钉到过期点）。
        if _prequeue and time.time() < cd_floor.get(skill, 0.0):
            _prequeue = False
        if skill and press_gated(skill, time.time(), cd_floor,
                                 local_gcd_until[0], prequeued_gcd_until[0],
                                 allow_prequeue=_prequeue):
            _why = (f'本地GCD闸（成功回执后 {LOCAL_GCD_AFTER_OK}s / '
                    f'拒绝重按底 {REJECT_RETRY_FLOOR}s）→ 等')
            _sig = re.sub(r'[0-9.]+', 'N', _why)
            if _sig != last_reason:
                log('  · ' + _why)
                last_reason = _sig
            skill = None
        # ★2026-12-10：pending 相在本拍后置位 mb_stall_until 时，决策相已错过。
        #   press 相必须再查一次，否则 [!!] 同拍还会漏按一次（03:24:26 #40 实证）。
        if skill == 8092 and time.time() < mb_stall_until[0]:
            log('  · 心爆降频中（本拍后置位）→ 本次按压取消')
            skill = None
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
            # 第三元素 = 诊断快照（UIERR/MBFAIL 计数），供 reject_reason 算增量；
            #   ★prequeue 预按记 gcd_due，被拒后重按钉回 GCD 到期点（不吃 1.3s）。
            _diag_snap = {'uierr_n': uierr_n, 'mbfail_n': mbfail_n}
            if _prequeue:
                _diag_snap['preq'] = True
                _diag_snap['gcd_due'] = local_gcd_until[0]
            rcpt = None
            # ★2026-12-08：每个技能都要带 diag 快照，否则「拒绝早退」只对
            #   m/s/w 三种生效，DoT 族（589/2944/15286，历史落空 154 次 ×
            #   3.0s 窗口）与填充仍要等满片。带 'd' 前缀不触发 m/s/w 回执
            #   分支，也避开 SWD/STAR 的「账未建→rcpt is None」建账确认。
            if skill == 8092:
                rcpt = ('m', mbcast, _diag_snap) if mbcast is not None else None
            elif skill == STAR_PRESS_ID:
                # ★快照用 effective：raw=None 但历史推算 ready 时，走的是就绪分支，
                #   不能误判成「首按建账」。施法后 raw 跳 30 即回执成立。
                rcpt = ('s', star_dec, _diag_snap) if star_dec is not None else None
            elif skill == SWD_PRESS_ID:
                rcpt = ('w', swd_dec, _diag_snap) if swd_dec is not None else None
            else:
                # DoT 族（有账段，成功靠账上账销账）与填充（无账）
                rcpt = ('d', None, _diag_snap)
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
                if _prequeue:
                    # ★同一 GCD 只预按一次：登记本轮 GCD 截止，直到下一轮 GCD
                    #   才重新开窗。即使被拒也不重复预按。
                    prequeued_gcd_until[0] = local_gcd_until[0]
                    log(f'  [PRE] GCD 尾巴预按 {key}（{name}，'
                        f'剩 {(local_gcd_until[0]-time.time())*1000:.0f}ms）')
                log(f'  [PRESS] #{presses} 按 {key}（{name}）')
                log_press(key, skill, nxt, why)
                # ★无条件登记 pending（含心爆/星辰）：nxt 不随按键即时变化，
                # 光靠 1.2s 冷却会在 nxt 仍指同一技能时重按（#24/#25 前车之鉴）。
                pending[skill] = (time.time(), seg, rcpt)
            else:
                log('  [FAIL] SendInput 未投递（检查 INPUT 尺寸/权限）')
                last_reason = None
        # ★心跳：死亡窗口定位到 ≤5min（对照 12-08 实战：死亡 35min 后才被
        #   prod_status 发现，中间无法区分「健康空闲」与「已死」）
        if time.time() - hb_last[0] >= HEARTBEAT_SEC:
            hb_last[0] = time.time()
            log(f'  [心跳] 运行 {int(time.time()-t0)}s，累计按 {presses} 次，'
                f'pid={os.getpid()}')
        time.sleep(a.poll)

    log(f'exit 共按 {presses} 次')
    return 0


if __name__ == '__main__':
    sys.exit(main())
