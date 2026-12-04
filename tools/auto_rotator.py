# -*- coding: utf-8 -*-
"""auto_rotator.py — 战斗中自动翻页（CD 真值驱动；R 由用户自己按）。

用户口径（2026-12-05 06:2x）：战斗中检查冷却好的技能，自动翻页；
R 用户自按。优先保证瘟疫和拥抱，剩下的根据冷却来判定。

行为：
  门（全过才动作）：前台窗口=Wow + cd_mem fresh(≤15s)
                   + 帧活跃（90s 内有施放痕迹=某帧 start 变化）
  ★06:40 教训：probe 假阴性（combat=False 而用户明明在打）锁死翻页——
    probe 不再作为门，战斗由「冷却帧活跃度」推断（帧更新=施法=战斗）。
  决策：只翻「已冷却好」（left≤0.4）的技能页
        瘟疫 → 拥抱（最优先）→ 灭/震爆/星辰碎片 按 left 升序
        全部在 CD → 待命不翻（防预翻页偷 R）
  翻页去抖：目标页与上次相同 → 不重复按
CD 源：cd_mem.json（内存冷却帧真值，锚定纪元）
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
    '震爆': 0x38,      # 页4
    '星辰碎片': 0x39,  # 页5
}
PRIOR = ('瘟疫', '拥抱')
PAGE_NAME = {0x35: '页1·灭', 0x36: '页2·瘟疫', 0x37: '页3·拥抱',
             0x38: '页4·震爆', 0x39: '页5·星辰'}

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


def decide(spells):
    """纯决策 → 已冷却好的翻页目标（名 or None）。

    优先瘟疫→拥抱 → 灭/震爆/星辰按 left 升序；全在 CD → None（待命）。
    """
    for nm in PRIOR:
        e = spells.get(nm)
        if e and e.get('left') is not None and e['left'] <= 0.4:
            return nm
    rest = sorted((e['left'], nm) for nm, e in spells.items()
                  if nm in ('灭', '震爆', '星辰碎片')
                  and e.get('left') is not None and e['left'] <= 0.4)
    if rest:
        return rest[0][1]
    return None


def main():
    last_vk = None
    last_starts = {}      # 名 -> start（帧活跃度检测用）
    active_until = 0.0    # 战斗信号截止墙钟（CPU 或 帧活跃）
    prev_cpu = None
    prev_t = None
    print('[rotator] 待命（门：前台+cd_mem fresh+战斗信号[CPU/帧活跃]；'
          f'急停=新建 {STOP}）；只翻页，R 用户自按', flush=True)
    while True:
        if os.path.exists(STOP):
            print('[rotator] stop 文件在 → 退出', flush=True)
            return
        t = time.time()
        wow = tape_wow_pid()
        if not wow or foreground_pid() != wow:
            prev_cpu = prev_t = None
            time.sleep(0.3)
            continue
        # ★战斗信号：Wow CPU 占用（战斗 100-240% vs 脱战 <30%，与帧质量/
        #   probe 解耦）——06:4x 教训：帧字典变薄时帧活跃信号失效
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
            time.sleep(0.3)
            continue
        spells = cm.get('spells') or {}
        # 帧活跃度（辅助信号）：任一帧 start 变化 = 有施放
        starts = {nm: e.get('start') for nm, e in spells.items()
                  if e.get('start') is not None}
        if starts != last_starts:
            active_until = max(active_until, t + 90.0)
            last_starts = starts
        if t > active_until:
            time.sleep(0.5)
            continue                       # 无战斗信号 → 待命
        nm = decide(spells)
        if not nm:
            time.sleep(0.25)
            continue
        vk = SPELLS[nm]
        if vk == last_vk:
            time.sleep(0.25)
            continue                     # 已在该页，不重复翻
        wininput.press_vk(vk)
        last_vk = vk
        print(f'[flip] {PAGE_NAME[vk]} ← {nm} 可放', flush=True)
        time.sleep(0.25)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    main()
