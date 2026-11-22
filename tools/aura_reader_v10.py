# -*- coding: utf-8 -*-
# aura_reader_v10.py - 光环真值：serial 时代模型（2026-11-23）
#
# v9 事件模型的两个致命伤（aura_reader_v9.log 03:02-03:11 实锤）：
#   ① 缓存槽也会清零/易主（0xda31cb58f8 在 03:02 清零）——增量 25 的
#      「缓存槽永不清零」假设不成立，「是否变化」分不出活跃池/缓存池
#   ② relocate 全堆扫扫进大量短命草稿记录（18 条记录存活 ~25 秒），
#      多份镜像互相触发 GAIN/LOSS，present 震荡
#
# v10 核心：serial 时代（epoch）模型
#   serial（记录 +0x18）全局递增，serial 最大 = 最新施放（增量 19/21 已证
#   「取最新施放」思路）。规则：
#     - epoch[sid]：该 sid 最近一次「失去事件」时刻的观测最大 serial
#     - 槽合格 = 稳定持有 sid（连续 4 轮/2s）且 serial ≥ epoch[sid]
#     - 失去事件（稳定持有的槽 sid→0 或易主）→ epoch[sid] = 观测 max serial
#       → 该 sid 的所有旧 serial 缓存镜像瞬间失格（心火假阳性根除）
#     - present[sid] = 存在合格持有者（每轮重算，不靠事件序列；
#       单份镜像清零不影响——另一份仍持有）
#   草稿记录：出现 <2s 达不到稳定度；消失后自动失去持有资格。
#   野值防护：serial 样本滑窗（120 轮），观测 max 取窗口内最大值；
#   失效记录连续 60 轮读不到/非 KNOWN → 从 RECORDS 删除（草稿不堆积）。
#
# 2026-11-23 03:4x 实测修订（+0x10 = GetTickCount 轴过期时刻，探针实证）：
#   03:44:38 事故：灵的真身记录搬迁清零 → epoch 拨到 3211270 → 存活镜像
#   （serial 2818054）全部失格 → present 抖掉真在场的灵。serial 裁判对
#   「真身搬迁」内生失效。修订：
#     - dur>0：合格 = 稳定 + now < end_tick ≤ now+dur+10s（绝对真值，
#       过期缓存镜像/垃圾草稿双双出局，不依赖失去事件）
#     - dur==0（暗影形态等无时长 buff）：保留 serial 时代模型
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, threading
from collections import deque
import numpy as np

OUT = r"D:\tdsh\wow\tools\aura_data.json"
RELOCATE_EVERY = 600.0
STALE_AFTER = 5.0
REC_LOCK = threading.Lock()
RECORDS = []

KNOWN = {1006: '心灵之火', 2791: '真言术：韧', 14818: '神圣之灵', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ID_VALS = sorted(KNOWN.keys())
SERIAL_MIN, SERIAL_MAX = 1000, 2**31 - 1
REC_STRIDE = 0x128
STABLE_ROUNDS = 4      # 稳定持有 = 连续 4 轮（2s）同 sid
DROP_AFTER = 60        # 连续 60 轮（30s）读不到/非 KNOWN → 从 RECORDS 删除
SERIAL_WIN = 120       # serial 样本滑窗轮数
# 2026-11-23 04:00 实测：心火记录标称 dur=600s/end=施放+600s，但服务器 300s
# 就到期清记录（03:47:42→03:52:42、03:52:4x→03:57:4x 两次实锤，均为整 300s）。
# end_tick 对这类 buff 虚标一倍 → 「假在场」最长 5 分钟，keeper 不补。
# 修法：从失去事件学习真实寿命 life_obs[sid]（清零时刻-施放时刻，取历史最小），
# 有效过期 = min(end_tick, 施放时刻 + life_obs)。施放时刻 = 记录 end_tick - dur_ms。
LIFE_MIN = 30.0        # 学习到的寿命下限（防野值把寿命学成 0）
LIFE_SEED = {1006: 300000.0}   # ms；2026-11-23 两次实测心火真实寿命 300s（标称 600s）

def find_wow_pid():
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k = ctypes.WinDLL('kernel32')
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k.CloseHandle(snap); return pe.th32ProcessID
        ok = k.Process32Next(snap, ctypes.byref(pe))
    k.CloseHandle(snap); return 0

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

PID = find_wow_pid()
h = k32.OpenProcess(0x0410, False, PID) if PID else None

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def reopen():
    global PID, h
    newpid = find_wow_pid()
    if newpid and newpid != PID:
        print(f'[reopen] pid {PID} -> {newpid}', flush=True)
        PID = newpid
        if h:
            k32.CloseHandle(h)
        h = k32.OpenProcess(0x0410, False, PID)
    return h

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not h or not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b''
    return buf.raw[:got.value]

def regions_all():
    regions = []
    addr = 0; mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            regions.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return regions

def locate_records():
    """全堆扫 → 记录形状 + 数组邻接三层过滤（与 v9 相同）"""
    hits = []
    for base, size in regions_all():
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = max(0, (len(data) - 0x1C) // 4) * 4
            arr = np.frombuffer(data[:cnt], dtype='<u4')
            for sid in ID_VALS:
                idx = np.nonzero(arr == sid)[0]
                for k in idx:
                    hits.append(base + off + int(k) * 4)
            off += n

    def rec_ok(va):
        d = rd(va, 0x20)
        if len(d) < 0x20:
            return False
        u = struct.unpack('<8I', d)
        return (u[5] == 1 and SERIAL_MIN <= u[6] <= SERIAL_MAX
                and (u[1] != 0 or u[3] != 0))

    def slot_empty(va):
        d = rd(va, 0x20)
        if len(d) < 0x20:
            return False
        u = struct.unpack('<8I', d)
        return u[0] == 0 and u[6] == 0

    cand = [va for va in hits if rec_ok(va)]
    ok = []
    for va in cand:
        linked = False
        for k in range(1, 65):
            if va + k * REC_STRIDE in cand or va - k * REC_STRIDE in cand:
                linked = True; break
        if not linked:
            linked = slot_empty(va + REC_STRIDE) and slot_empty(va - REC_STRIDE)
        if linked:
            ok.append(va)
    if len(ok) > 64:
        print(f'[locate] {len(ok)} records > cap 64, locate FAILED', flush=True)
        return []
    return sorted(ok)

def relocate_worker(t0, dur):
    last = time.time()
    while time.time() - t0 < dur:
        time.sleep(5)
        if time.time() - last < RELOCATE_EVERY:
            continue
        last = time.time()
        nr = locate_records()
        if nr:
            with REC_LOCK:
                changed = set(nr) != set(RECORDS)
                RECORDS[:] = nr
            if changed:
                print(f'[relocate] -> {len(nr)} records', flush=True)

def rec_ok(va):
    d = rd(va, 0x20)
    if len(d) < 0x20:
        return False
    u = struct.unpack('<8I', d)
    return (u[5] == 1 and SERIAL_MIN <= u[6] <= SERIAL_MAX
            and (u[1] != 0 or u[3] != 0))

def pool_walk(cur):
    found = []
    seen = set()
    for va in cur:
        for k in range(1, 9):
            for nv in (va + k * REC_STRIDE, va - k * REC_STRIDE):
                if nv in cur or nv in seen:
                    continue
                seen.add(nv)
                if rec_ok(nv):
                    found.append(nv)
    return found

def write_atomic(obj):
    import os
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    for i in range(10):
        try:
            os.replace(tmp, OUT); return
        except OSError:
            time.sleep(0.02)

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    global OUT
    if len(sys.argv) > 2:
        OUT = sys.argv[2]      # 测试期写独立文件，不碰生产 aura_data.json
    t_start = time.time()
    while not h:
        if time.time() - t_start > 3600:
            print('no game (1h), exit', flush=True); return
        print('no game, retry 30s', flush=True)
        time.sleep(30); reopen()
    print(f'reader v10 start pid={PID}', flush=True)

    records = []
    t0 = time.time()
    while not records:
        records = locate_records()
        if records:
            break
        if time.time() - t0 > 3600:
            print('no records (1h), exit', flush=True); return
        print(f'no aura records yet (pid={PID}), retry 30s', flush=True)
        time.sleep(30); reopen()

    print(f'records: {[hex(a) for a in records[:16]]} ({len(records)})', flush=True)
    with REC_LOCK:
        RECORDS[:] = records
    threading.Thread(target=relocate_worker, args=(t0, dur), daemon=True).start()

    n = 0
    hold = {}          # va -> {'sid','cnt','serial','cast','dur'}
    failcnt = {}       # va -> 连续读失败/失效轮数
    epoch = {}         # sid -> 最近失去事件时刻的观测 max serial
    life_obs = {}      # sid -> [观察到的真实寿命 ms]（清零事件习得，保留最近 10 条）
    pending_life = {}  # osid -> {'age','dur','t_clear','left'} 死亡观察待确认
    LIFE_CONFIRM_ROUNDS = 12   # 清零后 6s 内重现且非新施放 → 记录搬迁，废弃观察
    present = {}       # sid -> bool（每轮重算）
    serial_win = deque(maxlen=SERIAL_WIN)
    last_ids = None
    while time.time() - t0 < dur:
        now = time.time()
        now_tick = k32.GetTickCount()   # 游戏内过期时刻用同一系统 ms 时钟
        with REC_LOCK:
            records = list(RECORDS)
        holders = {}       # sid -> set(合格持有槽)
        auras = []
        drop = []
        for va in records:
            d = rd(va, 0x20)
            if len(d) < 0x20:
                failcnt[va] = failcnt.get(va, 0) + 1
                if failcnt[va] >= DROP_AFTER:
                    drop.append(va)
                continue
            sid, inst = struct.unpack('<2I', d[:8])
            serial = struct.unpack('<I', d[0x18:0x1C])[0]
            dur_ms = struct.unpack('<I', d[0x0c:0x10])[0]
            end_tick = struct.unpack('<I', d[0x10:0x14])[0]
            if SERIAL_MIN <= serial <= SERIAL_MAX and dur_ms <= 7200000:
                # dur>2h 的垃圾草稿（float1.0 野值）serial 不入窗，
                # 防其经失去事件把 epoch 拨到 10.6 亿、dur==0 镜像集体失格
                serial_win.append(serial)
            if sid in KNOWN:
                failcnt[va] = 0
                rh = hold.get(va)
                if not rh or rh['sid'] != sid:
                    if rh and rh['cnt'] >= STABLE_ROUNDS:
                        # 旧持有者被挤掉（易主）= 失去事件 → 拨 epoch
                        osid = rh['sid']
                        obs_max = max(serial_win) if serial_win else 0
                        if obs_max > epoch.get(osid, 0):
                            epoch[osid] = obs_max
                            print(f"[epoch] {KNOWN[osid]} 易主 → epoch={obs_max}", flush=True)
                    hold[va] = {'sid': sid, 'cnt': 1, 'serial': serial}
                    rh = hold[va]
                else:
                    rh['cnt'] += 1
                    rh['serial'] = max(rh['serial'], serial)
                rh['cast'] = end_tick - dur_ms   # 记录声称的施放时刻（失去事件算寿命用）
                rh['dur'] = dur_ms
                # 合格持有：稳定 + 真值判定（dur>0 用 end_tick 绝对过期时刻，
                # 再按习得寿命收敛；dur==0 无时长可比，退回 serial 时代模型）
                if dur_ms:
                    life = dur_ms
                    if sid in LIFE_SEED:
                        life = min(life, LIFE_SEED[sid])
                    ages = life_obs.get(sid)
                    # 一致性带 ±10%：记录搬迁会产生偏离真寿命的假观察
                    # （04:12 心火 244s vs 真 300s，差 23%），太宽会误收敛
                    if ages and len(ages) >= 2 and 0.9 * ages[-2] <= ages[-1] <= 1.11 * ages[-2]:
                        life = min(life, min(ages[-2:]))   # 最近两次观察一致才采信
                    end_eff = min(end_tick, rh['cast'] + life)
                    # 上界只用于排除 end 巨大的垃圾草稿，放宽到 dur+60s：
                    # 容忍撕裂读（新 end 配旧 dur 的单轮误判）；GetTickCount
                    # 49.7 天回绕时此判定会全灭一轮，keeper 例行刷新自愈
                    end_ok = now_tick < end_eff <= now_tick + dur_ms + 60000
                    qualified = rh['cnt'] >= STABLE_ROUNDS and end_ok
                else:
                    qualified = rh['cnt'] >= STABLE_ROUNDS and rh['serial'] >= epoch.get(sid, 0)
                if qualified:
                    holders.setdefault(sid, set()).add(va)
                    auras.append({'spellId': sid, 'name': KNOWN[sid], 'addr': hex(va),
                                  'instance': inst, 'dur_ms': dur_ms,
                                  'end_left_ms': end_tick - now_tick if dur_ms else None,
                                  'serial': rh['serial']})
            else:
                rh = hold.pop(va, None)
                if rh and rh['cnt'] >= STABLE_ROUNDS:
                    # 稳定持有者清零/失效 = 失去事件 → 拨 epoch（缓存镜像全部失格）
                    osid = rh['sid']
                    # 候选寿命观察（清零时刻-施放时刻）：挂起待确认——重现且
                    # 带新施放=真死亡+补挂（采信）；旧施放重现=搬迁（废弃）
                    age = now_tick - rh.get('cast', 0)
                    if LIFE_MIN * 1000 <= age < rh.get('dur', 0):
                        e = pending_life.get(osid)
                        if not e or age < e['age']:
                            pending_life[osid] = {'age': age, 'dur': rh.get('dur', 0),
                                                  't_clear': now_tick,
                                                  'left': LIFE_CONFIRM_ROUNDS}
                    obs_max = max(serial_win) if serial_win else 0
                    if obs_max > epoch.get(osid, 0):
                        epoch[osid] = obs_max
                        print(f"[epoch] {KNOWN[osid]} 失去（{va:#x} 清零）→ epoch={obs_max}"
                              f"（旧 serial 记录失格）", flush=True)
                if rh:
                    failcnt[va] = failcnt.get(va, 0) + 1
                    if failcnt[va] >= DROP_AFTER:
                        drop.append(va)
        # 草稿/失效记录清理
        if drop:
            with REC_LOCK:
                RECORDS[:] = [va for va in RECORDS if va not in set(drop)]
            print(f'[drop] 移除 {len(drop)} 条失效记录: {[hex(x) for x in drop]}', flush=True)
        # 寿命学习确认：重现鉴别（新施放≈真死亡+补挂→采信；旧施放=搬迁→废弃）
        # 或倒计时耗尽（真死亡且无人补挂）→ 采信
        for osid in list(pending_life):
            e = pending_life[osid]
            if holders.get(osid):
                casts = [hold[va]['cast'] for va in holders[osid] if va in hold and 'cast' in hold[va]]
                if max(casts, default=0) >= e['t_clear'] - 15000:
                    lst = life_obs.setdefault(osid, [])
                    lst.append(e['age']); del lst[:-10]
                    print(f"[life] {KNOWN[osid]} 存活 {e['age']/1000:.0f}s（标称 "
                          f"{e['dur']/1000:.0f}s）→ 真死亡+重施采信", flush=True)
                else:
                    print(f"[life] {KNOWN[osid]} 观察废弃（旧施放重现=记录搬迁）", flush=True)
                del pending_life[osid]
            else:
                e['left'] -= 1
                if e['left'] <= 0:
                    lst = life_obs.setdefault(osid, [])
                    lst.append(e['age']); del lst[:-10]
                    print(f"[life] {KNOWN[osid]} 存活 {e['age']/1000:.0f}s（标称 "
                          f"{e['dur']/1000:.0f}s）→ 无重现采信", flush=True)
                    del pending_life[osid]
        # 池邻接快扫：发现新 buff 槽位
        fresh = pool_walk(set(records))
        if fresh:
            with REC_LOCK:
                RECORDS.extend(fresh)
            records = list(RECORDS)
            print(f'[pool-walk] +{len(fresh)} 新槽: {[hex(x) for x in fresh]}', flush=True)
        if records and all(len(rd(va, 0x20)) == 0 for va in records):
            reopen()
        # present = 每轮重算：存在合格持有者
        new_present = {sid: bool(holders.get(sid)) for sid in KNOWN}
        changed = {sid for sid in KNOWN if new_present.get(sid) != present.get(sid)}
        present = new_present
        auras.sort(key=lambda e: e['spellId'])
        data = {'ts': time.time(), 'stale': False, 'count': len(auras),
                'pid': PID, 'auras': auras,
                'present': sorted(sid for sid in KNOWN if present.get(sid))}
        write_atomic(data)
        n += 1
        ids_now = tuple(present.get(s) for s in sorted(KNOWN))
        if ids_now != last_ids or changed:
            print(f"[{time.strftime('%H:%M:%S')}] present: "
                  + (', '.join(KNOWN[s] for s in sorted(KNOWN) if present.get(s)) or '(empty)')
                  + f' | auras={len(auras)} holders={{{", ".join(f"{KNOWN[s]}:{len(v)}" for s, v in sorted(holders.items()))}}}'
                  + (f' 变化:{",".join(KNOWN[s] + ("+" if present.get(s) else "-") for s in sorted(changed))}' if changed else ''),
                  flush=True)
            last_ids = ids_now
        time.sleep(0.5)
    print(f'done, {n} reads', flush=True)

if __name__ == '__main__':
    main()
