# -*- coding: utf-8 -*-
# ⚠ 已淘汰——现役是 aura_reader_v11.py（无状态快照版），本文件勿跑勿改。
# aura_reader_v9.py - 光环真值：光环记录数组模型（0x128 步长，2026-11-22 22:xx 实测）
#
# v8 的失败（本次事故）：定位判据「8B 等距 + >=3 ID」在游戏重启后命中了
# 纯数字巧合聚簇（0x22fc4563e90 区，999~1009 的 UI/统计数值里恰好含
# 589/1006），reader 从此报假在位 → keeper 看到心火"还在"永不补。
#
# 真结构（本进程实测，0xeca92c5360 区）：
#   光环记录数组，步长 0x128：
#     +0x00 u32 spellId（空槽=0）
#     +0x04 u32 auraInstanceID
#     +0x0c u32 duration 毫秒（暗影形态=0，不可作判据）
#     +0x18 u32 序列号（空槽=0；实测 ~2.62M，递增）
#   在位 = 记录存在且 spellId ∈ KNOWN 且序列号非零。
#   掉 buff 时 spellId 原地清零（同数组空槽实证）。
#
# 判据设计：spellId + 序列号双检——数字巧合聚簇（序列号位置是小整数
# 1002~1009）天然被过滤。宁缺勿假：假"在位"会阻止补挂（危险方向），
# 假"缺失"只是多按一次键（keeper 有冷却兜底，安全方向）。
#
# 输出 aura_data.json，格式与 v8 兼容（buff_keeper 无需改动）：
#   {ts, stale, count, auras:[{spellId,name,addr,instance,dur_ms}]}
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, threading
import numpy as np

OUT = r"D:\tdsh\wow\tools\aura_data.json"
RELOCATE_EVERY = 600.0     # 定期重扫（游戏重启/新数组出现）——在后台线程跑，不阻塞读取
STALE_AFTER = 5.0          # 读失败超过该秒数 → stale=true（keeper 停动作）
REC_LOCK = threading.Lock()
RECORDS = []               # 共享记录表：主线程读、relocate_worker 写

KNOWN = {1006: '心灵之火', 2791: '真言术：韧', 14818: '神圣之灵', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ID_VALS = sorted(KNOWN.keys())
SERIAL_MIN, SERIAL_MAX = 1000, 2**31 - 1   # 序列号合理域（实测 ~2.62M）
REC_STRIDE = 0x128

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
    """游戏重启后换 PID 重开句柄"""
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
    """全堆扫 → 记录形状 + 数组邻接三层过滤 → 合格记录地址列表

    v9 教训：仅 spellId+序列号双判据仍放进 8225 条巧合（随机 +0x18 大整数
    概率 ~50%）。v10 补：
      ① 记录形状：+0x14==1（两条真记录实测标志）且 +0x18 序列号在域内
      ② 数组邻接：命中 ±k*0x128（k=1..64）处存在另一合格记录，或相邻槽
        是空槽形状（sid==0 且序列号==0，实证空槽全零）
      ③ 熔断：合格记录 >64 条 → 判定位失败返回空（宁可 stale 不可假数据）
    """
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
    """后台重定位：locate_records 全堆扫耗时数分钟，绝不阻塞 2Hz 读取主循环"""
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
        # nr 为空（定位失败/超熔断）→ 保留旧 records 继续读

def rec_ok(va):
    d = rd(va, 0x20)
    if len(d) < 0x20:
        return False
    u = struct.unpack('<8I', d)
    return (u[5] == 1 and SERIAL_MIN <= u[6] <= SERIAL_MAX
            and (u[1] != 0 or u[3] != 0))

def pool_walk(cur):
    """池邻接快扫：新 buff 记录出现在已知槽 ±k×0x128（槽池是等距数组）。
    每轮毫秒级，替代等 10 分钟全堆扫。返回新发现的合格记录地址。"""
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
    while not h:                      # 游戏未起：等待
        if time.time() - t_start > 3600:
            print('no game (1h), exit', flush=True); return
        print(f'no game, retry 30s', flush=True)
        time.sleep(30); reopen()
    print(f'reader v9 start pid={PID}', flush=True)

    records = []
    t0 = time.time()
    while not records:
        records = locate_records()
        if records:
            break
        if time.time() - t0 > 3600:
            print('no records (1h), exit', flush=True); return
        print(f'no aura records yet (pid={PID}), retry 30s — 进世界后自动接上', flush=True)
        time.sleep(30); reopen()

    print(f'records: {[hex(a) for a in records[:16]]} ({len(records)})', flush=True)
    with REC_LOCK:
        RECORDS[:] = records
    # 重定位挪到后台线程（2026-11-23 修复：全堆扫阻塞主循环数分钟 → aura_data 断流 → keeper 熄火）
    threading.Thread(target=relocate_worker, args=(t0, dur), daemon=True).start()
    last_fail = 0.0
    last_ids = None
    n = 0
    hold = {}       # va -> {'sid','cnt','held'}：稳定性 + 持有周期计数（滤草稿内存）
    present = {}    # sid -> bool：事件驱动在场判定（keeper 消费此字段）
    last_holder = {}  # sid -> 最后一次有稳定持有者的时刻（超时兜底用）
    while time.time() - t0 < dur:
        now = time.time()
        with REC_LOCK:
            records = list(RECORDS)
        # 逐条活读：spellId 已清零 → 光环已掉，不再报
        auras = []
        fail = 0
        seen = set()
        for va in records:
            d = rd(va, 0x20)
            if len(d) < 0x20:
                fail += 1; continue
            sid, inst = struct.unpack('<2I', d[:8])
            if sid in KNOWN:
                # 稳定性闸门 + 在场事件模型：
                #   GAIN（槽位稳定持有某 sid）→ present=True（新施放，即时）
                #   LOSS（长期持有者失去 sid，≥10s）→ present=False（被移除，即时——
                #       缓存镜像可能仍残留旧值，但真身已清零，以真身为准）
                rh = hold.get(va)
                if not rh or rh['sid'] != sid:
                    if rh and rh['held'] >= 20 and present.get(rh['sid']):
                        present[rh['sid']] = False
                        print(f"[present] {KNOWN[rh['sid']]} -（{va:#x} 槽易主）", flush=True)
                    hold[va] = {'sid': sid, 'cnt': 1, 'held': 0}
                    rh = hold[va]
                else:
                    rh['cnt'] += 1
                    rh['held'] += 1
                if rh['cnt'] < 2:
                    continue
                if rh['cnt'] == 2 and not present.get(sid):
                    present[sid] = True
                    print(f"[present] {KNOWN[sid]} +（{va:#x}）", flush=True)
                last_holder[sid] = now
                dur_ms = struct.unpack('<I', d[0x0c:0x10])[0]
                auras.append({'spellId': sid, 'name': KNOWN[sid], 'addr': hex(va),
                              'instance': inst, 'dur_ms': dur_ms})
                seen.add(sid)
            else:
                rh = hold.get(va)
                if rh:
                    if rh['held'] >= 20 and present.get(rh['sid']):
                        present[rh['sid']] = False
                        print(f"[present] {KNOWN[rh['sid']]} -（{va:#x} 清零）", flush=True)
                    hold.pop(va, None)
        # 池邻接快扫：发现新 buff 槽位（新施放的 buff 会落新槽）
        fresh = pool_walk(set(records))
        if fresh:
            with REC_LOCK:
                RECORDS.extend(fresh)
            records = list(RECORDS)
            print(f'[pool-walk] +{len(fresh)} 新槽: {[hex(x) for x in fresh]}', flush=True)
        if fail == len(records) and records:
            # 全部读失败：进程可能换了
            if now - last_fail > 30:
                last_fail = now
                reopen()
        # 超时兜底：present=True 但 15s 无任何稳定持有者（草稿内存假 GAIN 后消亡）→ False
        for sid in KNOWN:
            if present.get(sid) and now - last_holder.get(sid, 0) > 15:
                present[sid] = False
                print(f"[present] {KNOWN[sid]} -（无稳定持有者超时）", flush=True)
        auras.sort(key=lambda e: e['spellId'])
        data = {'ts': time.time(), 'stale': False, 'count': len(auras),
                'pid': PID, 'auras': auras,
                'present': sorted(sid for sid in KNOWN if present.get(sid))}
        write_atomic(data)
        n += 1
        ids_now = tuple(present.get(s) for s in sorted(KNOWN))
        if ids_now != last_ids:
            print(f"[{time.strftime('%H:%M:%S')}] present: "
                  + (', '.join(KNOWN[s] for s in sorted(KNOWN) if present.get(s)) or '(empty)')
                  + f' | auras={len(auras)}', flush=True)
            last_ids = ids_now
        time.sleep(0.5)
    print(f'done, {n} reads', flush=True)

if __name__ == '__main__':
    main()
