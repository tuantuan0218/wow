# -*- coding: utf-8 -*-
"""auto_rotator.py — 只读观测模式（2026-12-08 退役发键，详见 main 内注释）。

★历史包袱存档：本进程曾按“翻页宏”模型发键 0x35-0x30，2026-12-08 实锤该模型
  在本机是虚构（键 5-0 = 技能按钮非翻页宏，页从未翻动）——发键=重复施法，
  已退役。决策归 dot_autopress（跟随 PBRotate nxt）；R 由用户自己按。

用户口径（2026-12-05 06:2x）：优先保证瘟疫和拥抱，剩下的根据冷却来判定。

★核心语义（06:5x 定案，根治来回翻页刷屏）：
  只在「CD 刚转好」的瞬间翻页（left 从 >0.4 跨到 ≤0.4 = 事件）。
  「持续可放」（left 早已 ≤0）不是事件——翻了也没信息量。
  用户施放 → left 跳回 ~dur → 下次过期 → 下一次事件 → 完美循环。

门：前台=Wow + cd_mem fresh(≤15s) + 战斗信号（Wow CPU >40% 单核 或 帧变化）
决策：转好事件按优先级（瘟疫/拥抱=0，灭/震爆/星辰=1，同批按 left 升序）
停止：tools/auto_rotator.stop 文件存在即退出
注意：痛(键3)不在自动序列（用户口径不含痛，手动）。
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time

import wininput

HERE = os.path.dirname(os.path.abspath(__file__))
CD_MEM = os.path.join(HERE, 'cd_mem.json')
PROBE = os.path.join(HERE, 'buffprobe_state.json')
TAPE = os.path.join(HERE, 'bp_tape.jsonl')
STOP = os.path.join(HERE, 'auto_rotator.stop')

# ★2026-12-08 勘误：0x35-0x30 实为技能按钮（MAB6B1-6），非翻页宏——
#   本表曾按「翻页键」使用导致重复施法/乱放星辰，现已退役发键（只读）。
SPELLS = {
    '瘟疫': 0x36,      # 页2
    '拥抱': 0x37,      # 页3
    '灭': 0x35,        # 页1
    '星辰碎片': 0x39,  # 页5
    '震爆': 0x38,      # 页4（5.5s CD，用户二次确认实值；参与自动翻页）
    '鞭子': 0x30,      # 页6（★2026-12-07 全冷却兜底页，用户定案）
}
PRIOR = ('瘟疫', '拥抱')
# ★2026-12-07 状态驱动优先级序：瘟疫/拥抱（用户口径优先）> 灭 > 震爆 > 星辰。
#   全部进冷却 → 兜底翻鞭子页（键 0，用户定案）。
#   震爆 5.5s（用户二次确认实值；12-07 曾误判无 CD 一晚，以实测为准）。
PRIOR_ORDER = ('瘟疫', '拥抱', '灭', '震爆', '星辰碎片')
FALLBACK = '鞭子'   # ★全冷却兜底（键 0，用户定案）
PAGE_NAME = {0x35: '页1·灭', 0x36: '页2·瘟疫', 0x37: '页3·拥抱',
             0x38: '页4·震爆', 0x39: '页5·星辰', 0x30: '页6·鞭子'}

user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')


def tape_wow_pid():
    try:
        import collections
        with open(TAPE, encoding='utf-8') as f:
            last = collections.deque(f, 2)[-1]
        return int(json.loads(last).get('wow_pid') or 0)
    except Exception:
        return 0


def foreground_pid():
    hwnd = user32.GetForegroundWindow()
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def wow_cpu_ms(pid):
    """Wow 进程累计 CPU 毫秒（kernel+user）；失败 None。"""
    h = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    ct, et, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    ok = k32.GetProcessTimes(h, ctypes.byref(ct), ctypes.byref(et),
                             ctypes.byref(kt), ctypes.byref(ut))
    k32.CloseHandle(h)
    if not ok:
        return None
    ktms = ((kt.dwHighDateTime << 32) | kt.dwLowDateTime) / 10000.0
    utms = ((ut.dwHighDateTime << 32) | ut.dwLowDateTime) / 10000.0
    return ktms + utms


def seed_prev(spells, prev_left):
    """只灌注 prev_left，不做事件检测（进战斗第一拍 / 换窗回来用）。"""
    for nm, e in spells.items():
        if nm in SPELLS and e.get('left') is not None:
            prev_left[nm] = e['left']


def step(spells, prev_left, active, was_active):
    """一拍决策 → (翻页目标 or None, was_active 新值)。

    ★★★ 2026-12-07 已退役（与 pick_event 同一批）：主循环 v3 状态驱动后无调用点，
    保留备查；新增逻辑勿写这里。

    ★两条顺序铁律（2026-12-06 实锤，此前版本双双踩坑）：
      1) 先用**旧** prev_left 判事件、判完再更新——反过来写 was==now，
         事件恒不成立，翻页永不触发。
      2) inactive→active 的第一拍只 seed 不判——否则脱战期残留的
         prev_left（如灭=5）撞上早已转好的 left=0 会放一发假翻页。
    """
    if not active:
        return None, False
    if not was_active:
        seed_prev(spells, prev_left)
        return None, True
    target = pick_event(spells, prev_left)      # ← 旧 prev_left
    seed_prev(spells, prev_left)                # ← 判完才更新
    return target, True


def pick_event(spells, prev_left):
    """→ 转好事件（名 or None）：left 从 >0.4 跨到 ≤0.4 的那一下。

    ★★★ 2026-12-07 已退役：主循环改状态驱动（读到谁就绪翻到谁那页）后，
    本函数与 step()/seed_prev() 全无调用点，仅保留备查（旧 v2 事件语义的参考实现）。
    新增判据请改主循环选择器，别在这里加——否则又是一份「与真机无关的第二套逻辑」。

    保留语义：
      · 上限闸：只在「从真 CD 倒数（≤40s）跨到 0」时才算事件（998 哨兵残留不翻）。
      · 同拍 ≥2 个跨零 = 脱战批量归零特征 → 整拍弃判（防战斗结束凭空翻页）。
        因此「同批多事件优先级排序」已不可能生效，相关 rank/pri 只剩历史意义；
        单事件时排序恒为唯一元素，PRIOR 不再影响结果。
    调用约定：prev_left 必须是上一拍的值（见 step）。
    """
    events = []
    for nm, e in spells.items():
        if nm not in SPELLS or e.get('left') is None:
            continue
        now_rdy = e['left'] <= 0.4
        was = prev_left.get(nm)
        if was is not None and 0.4 < was <= 40.0 and now_rdy:
            events.append((max(0.0, e['left']), nm))
    if not events:
        return None
    if len(events) >= 2:
        # ★2026-12-07 同拍多事件 = 脱战批量归零特征（真实过期因施放时刻
        #   不同应错拍）：整拍弃判防「战斗结束凭空翻一页」。代价：真实同拍
        #   双过期极罕见时丢一次翻页，可接受（有 DoTimer 面板兜底）。
        print(f"[rotator {time.strftime('%H:%M:%S')}] 同拍{len(events)}个跨零，"
              f"判为脱战重置，弃判：{[e[1] for e in events]}", flush=True)
        return None
    return events[0][1]


def main():
    # ★2026-12-07 状态驱动：这些旧事件检测状态不再参与决策（函数保留备查）
    prev_left = {}
    last_vk = None
    prev_cpu = None
    prev_t = None
    active_until = 0.0
    last_starts = {}
    was_active = False
    last_target = None    # 当前页对应的技能（翻页后记忆）
    last_flip_t = 0.0     # 上次翻页墙钟（0.2s 节奏限制）
    was_in_combat = False
    # v3：deferred/STALE_DWELL 废弃（让位在全就绪态下=循环轮播，用户无法按）
    print('[rotator] 只读观测模式（2026-12-08 退役发键：键 5-0=技能按钮非翻页宏，'
          '按下去=重复施法/乱放星辰；施法唯一归 dot_autopress；'
          f'急停=新建 {STOP}）', flush=True)
    while True:
        if os.path.exists(STOP):
            print('[rotator] stop 文件在 → 退出', flush=True)
            return
        t = time.time()
        wow = tape_wow_pid()
        if not wow or foreground_pid() != wow:
            prev_cpu = prev_t = None
            was_active = False          # 换窗期间 prev_left 已陈旧
            time.sleep(0.3)
            continue
        # 战斗信号：Wow CPU（战斗 100-240% vs 脱战 <30% 单核）
        cpu = wow_cpu_ms(wow)
        if cpu is not None and prev_cpu is not None and prev_t:
            dt = t - prev_t
            if dt >= 0.4:
                pct = (cpu - prev_cpu) / 1000.0 / dt
                if pct > 0.4:
                    active_until = t + 8.0
                prev_cpu, prev_t = cpu, t
        elif cpu is not None:
            prev_cpu, prev_t = cpu, t
        try:
            cm = json.load(open(CD_MEM, encoding='utf-8'))
        except Exception:
            time.sleep(0.3)
            continue
        if time.time() - cm.get('ts', 0) > 15:
            was_active = False
            time.sleep(0.3)
            continue
        # ★2026-12-07 战斗门（probe 真值）：脱战不翻。
        in_combat = bool(cm.get('combat'))
        # ★战斗起始沿：重置当前页记忆（上一场停在哪页与本场无关）
        if in_combat and not was_in_combat:
            last_target = None
            combat_since = time.time()   # ★战斗起始沿：驻留 1.5s 等账本稳定
        was_in_combat = in_combat
        # ★脱战重置窗口防护：进战斗头 1.5s 内 oocVerify 清账/probe 滞后会造成
        #   假就绪（DoT 页空翻）——驻留观察，不做翻页决策。
        if in_combat and time.time() - combat_since < 1.5:
            time.sleep(0.1)
            continue
        spells = cm.get('spells') or {}
        if not in_combat:
            time.sleep(0.3)
            continue
        # ★★2026-12-07 状态驱动翻页（用户定案：读到谁冷却好了就翻到谁那页）。
        #   每拍按优先级找首个就绪技能；目标页 = 当前页 → 不动；否则翻。
        #   节奏限制 0.2s（2026-12-07 用户两连砍 1.5→0.5→0.2；防同拍重复即可）。
        # ★2026-12-07 用户定案：GCD 门删除，改预装模式——技能一出手立刻翻到
        #   下一技能的页，GCD 期间页面已就位，GCD 结束按 R 零延迟。
        #   （_G.PBGCD 仍由插件导出备用，rotator 不再消费）
        # ★2026-12-07 v3：稳定优先级页（v2 让位在全就绪态下=循环轮播，废弃）。
        #   动作条恒 = 优先级最高的就绪技能页；翻页仅发生在
        #   ①更高优先级技能 CD 到期（不就绪→就绪跨沿）
        #   ②当前页技能被施放（left>0.4，立即翻下一就绪页）
        # ★2026-12-07 v4：破自举死锁（reload 后 None→不可达→没施放→没时间戳→
        #   永远 998）。left=None = 未知 → 给页引导施放以便记账（排后就绪者；
        #   语义是「引导」不是「可放」）；left>0.4 = 在 CD，跳过。
        target = None
        unknown = None
        for nm in PRIOR_ORDER:
            e = spells.get(nm)
            left = e.get('left') if e else None
            if left is None:
                if unknown is None:
                    unknown = nm
                continue
            if left <= 0.4:
                target = nm
                break
        if target is None and unknown is not None:
            target = unknown   # 无就绪者 → 引导首个未知技能施放（破死锁）
        if target is None:
            target = FALLBACK   # ★全冷却 → 鞭子页（键 0，用户定案）
        # ★2026-12-07 真值锚接管：帧否决 TTL v2 整块退役——cd_channel 现在把
        #   当前页帧真值记成锚并合并进 left（活锚优先于账本），假就绪在选择器
        #   入口就被拦住，不再需要"翻过去才发现冷却→4s 后文翻回来"的振荡式自放。
        if target == last_target:
            time.sleep(0.25)
            continue
        # ★2026-12-07 驻留门 v2：翻页间隔强制 ≥1.0s（无条件，取消施放旁路）。
        #   旁路曾致同秒连翻 5 次（05:33:10-12：灰→鞭→瘫→鞭——快刷时 DoT 账本
        #   清账/重挂与施放事件密集触发）。1s 一翻保证每页可读可按。
        if time.time() - last_flip_t < 1.0:
            time.sleep(0.1)
            continue
        # ★2026-12-08 结构缺陷退役：本进程停发键（只读观测模式）。
        #   实锤链：①PBCT 槽位今晚只有 slot=7/19——本进程按 0x35-0x30 从未
        #   翻动过页（页 3/4/5 从未出现）；②bindings-cache 键 5-0 =
        #   MULTIACTIONBAR6BUTTON1-6 = 技能按钮（痛/瘟疫/拥抱/震爆/星辰/鞭子），
        #   不是翻页宏——本进程的「翻页」实为**重复施法**：与 dot_autopress
        #   同键双按（5/6/7/8），且按 0x39 直接乱放星辰（02:33:10/02:34:35
        #   STAR 0→30 与按压同秒实锤）、按 0x30 乱发键 0 的技能。
        #   施法决策唯一归 dot_autopress（跟随 PBRotate nxt）；本进程保留
        #   观测日志供现场对照，绝不再发键。
        target_name = PAGE_NAME.get(SPELLS.get(target, 0), target)
        if target != last_target and time.time() - last_flip_t >= 1.0:
            _tl = spells.get(target, {}).get('left')
            _tl = _tl if _tl is not None else ('兜底' if target == FALLBACK else '未知(引导)')
            _age = int(time.time() - cm.get('ts', 0))
            print(f"[obs {time.strftime('%H:%M:%S')}] {target_name}（{target} 可放 "
                  f"left={_tl} ts龄={_age}s combat={cm.get('combat')}）"
                  f"——只读模式，不发键", flush=True)
            last_flip_t = time.time()
        last_target = target
        time.sleep(0.2)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    main()
