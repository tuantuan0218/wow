# -*- coding: utf-8 -*-
"""auto_rotator.py — 战斗中自动翻页（CD 转好瞬间事件驱动；R 由用户自己按）。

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

# 技能 → 翻页键 VK（5-0 = 翻页宏页1-6）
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

    同批多事件排序：优先级（瘟疫/拥抱=0，其余=1）→ PRIOR 声明顺序
    → left 升序。★不能只按名字排：'拥抱' 的码位小于 '瘟疫'，会让拥抱
    偷到瘟疫的前排（已踩过）。
    调用约定：prev_left 必须是上一拍的值（见 step）。
    """
    rank = {nm: i for i, nm in enumerate(PRIOR)}
    events = []
    for nm, e in spells.items():
        if nm not in SPELLS or e.get('left') is None:
            continue
        now_rdy = e['left'] <= 0.4
        was = prev_left.get(nm)
        # ★2026-12-07 加上限闸：只在「从真 CD 倒数（≤40s）跨到 0」时才算
        #   转好事件。was 巨大（如哨兵残留 998/陈旧值）→ 非真实倒数，不翻。
        if was is not None and 0.4 < was <= 40.0 and now_rdy:
            pri = 0 if nm in PRIOR else 1
            events.append((pri, rank.get(nm, 99), max(0.0, e['left']), nm))
    if not events:
        return None
    if len(events) >= 2:
        # ★2026-12-07 同拍多事件 = 脱战批量归零特征（真实过期因施放时刻
        #   不同应错拍）：整拍弃判防「战斗结束凭空翻一页」。代价：真实同拍
        #   双过期极罕见时丢一次翻页，可接受（有 DoTimer 面板兜底）。
        print(f"[rotator {time.strftime('%H:%M:%S')}] 同拍{len(events)}个跨零，"
              f"判为脱战重置，弃判：{[e[3] for e in events]}", flush=True)
        return None
    events.sort()
    return events[0][3]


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
    print('[rotator] 状态驱动待命（读到谁就绪翻到谁那页；优先级 瘟疫>拥抱>灭>震爆>星辰，全冷却兜底鞭子页；'
          f'R 用户自按；急停=新建 {STOP}）', flush=True)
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
        # ★2026-12-07 帧真值权威判据：当前页技能的帧 rem>1600 = 实际在 CD
        #   （外推漂移时以帧为准）——此时不是有效目标，重选下一就绪技能。
        _frame = cm.get('frame')
        if (target == last_target and _frame is not None and _frame > 1600
                and last_target is not None):
            e2 = spells.get(last_target)
            if e2 and e2.get('left') is not None and e2['left'] <= 0.4:
                # 外推说就绪但帧说在 CD → 外推漂移，排除当前页重选
                _picked = False
                for nm2 in PRIOR_ORDER:
                    if nm2 == last_target:
                        continue
                    e3 = spells.get(nm2)
                    if e3 and e3.get('left') is not None and e3['left'] <= 0.4:
                        target = nm2
                        _picked = True
                        break
                if _picked:
                    vk = SPELLS[target]
                    wininput.press_vk(vk)
                    last_target = target
                    last_flip_t = time.time()
                    print(f"[flip {time.strftime('%H:%M:%S')}] → {PAGE_NAME[vk]}（{target} 帧纠正）", flush=True)
                    time.sleep(0.2)
                    continue
        if target == last_target:
            time.sleep(0.25)
            continue
        # ★2026-12-07 驻留门 v2：翻页间隔强制 ≥1.0s（无条件，取消施放旁路）。
        #   旁路曾致同秒连翻 5 次（05:33:10-12：灰→鞭→瘫→鞭——快刷时 DoT 账本
        #   清账/重挂与施放事件密集触发）。1s 一翻保证每页可读可按。
        if time.time() - last_flip_t < 1.0:
            time.sleep(0.1)
            continue
        vk = SPELLS[target]
        wininput.press_vk(vk)
        _prev = last_target
        last_target = target
        last_flip_t = time.time()
        _tl = spells.get(target, {}).get('left')
        _tl = _tl if _tl is not None else (chr(20828)+chr(24213)) if target == FALLBACK else '未知(引导)'
        _age = int(time.time() - cm.get('ts', 0))
        _y = ""
        print(f"[flip {time.strftime('%H:%M:%S')}] → {PAGE_NAME[vk]}（{target} 可放 left={_tl} ts龄={_age}s combat={cm.get('combat')}）{_y}", flush=True)
        time.sleep(0.2)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    main()
