# -*- coding: utf-8 -*-
# aura_reader_v11.py - 第一性原理版（2026-11-23 06:0x）
#
# v10 的教训（一晚 10 个提交的补丁史）：真值判定只有一句话——
#   「buff 在场 = 内存中存在 spellId 已知 + 过期时刻(end_tick)在未来的记录」
# 其余全是缓存层（记录池地址表/稳定轮次/serial 时代/邻接过滤/pool-walk/
# relocate 周期），每一层都在游戏重分配内存时失明，补丁摞补丁。
#
# v11：无状态快照。
#   - 每轮扫「热点窗口」（曾出现真记录的 ±1MB 邻域），present 从零重算，
#     过期缓存镜像被 end_tick 天然排除，垃圾被形状+过期窗口排除
#   - 后台每 120s 全堆扫，把含真记录的新区域并入热点（只服务游戏重启找新家）
#   - 群体版 buff ALIAS 到单体（keeper 按 2791 判缺失，实际是 19852）
#   - dur==0（暗影形态类）记录存在即算在场，用户自管，不追求精确
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, threading
import numpy as np

OUT = r"D:\tdsh\wow\tools\aura_data.json"
SWEEP_EVERY = 25.0      # 全堆扫周期（池搬家实锤后提频：buff 刷新即重建池）
WIN = 1 << 20           # 热点窗口半径 1MB

# 2026-11-27 考古修正（45636 进程实锤，serial/end 跟踪铁证）：
#   私服 buff 记录 sid ≠ 施法法术 id！心火 buff=8914（施法 1006）、
#   神圣之灵 buff=2791（施法 14818）、韧 buff=19852（群施法同 id）。
#   旧表把施法 id 当 buff id（1006/14818）→ reader 全程瞎。
# 心火家族（私服 20 层强化：每次施法 buff sid 会变——8914/10952 已实锤，家族 id 动态增长）
# 追加方式：keeper 确认失败时人工把新 sid 加进来；或后续在 reader 里加「10min 玩家自体 buff」形状规则。
KNOWN = {8914: '心灵之火', 10952: '心灵之火', 2791: '神圣之灵', 19852: '真言术：韧', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ALIAS = {}  # 2026-11-27 修：不再映射（原 {8914:1006} 致 present 出现 KNOWN 没有的键→打印 KeyError）。keeper KEYMAP 直接用 buff id。
KNOWN_IDS = np.array(sorted(KNOWN.keys()), dtype='<u4')
SERIAL_MIN, SERIAL_MAX = 1000, 2**31 - 1
DUR_MAX = 7200000                   # 时长上限 2h（垃圾记录巨 dur 出局）
END_SLACK = 60000                   # end_tick 窗口余量（容忍撕裂读）

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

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

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def regions_all():
    """全部已提交可读区域 [(base, size)]"""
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

def rd(va, size):
    # 2026-11-23 06:1x 关键修复：RPM 跨已提交/未提交边界时返回 False 但
    # 部分数据已读到（实验：请求 2MB 实读 745KB）——以 got.value 为准，
    # 丢弃部分读曾使热点窗口扫描全空、present 全瞎（v11 上线首日事故）
    if not h:
        return b''
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value] if got.value else b''

def scan_regions(regions):
    """扫描区域 → {sid: [record dict]}（活体形状 + 已知 sid + end 窗口）"""
    now = k32.GetTickCount()
    out = {}
    for base, size in regions:
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = len(data) // 32 * 32
            arr = np.frombuffer(data[:cnt], dtype='<u4').reshape(-1, 8)
            m = np.isin(arr[:, 0], KNOWN_IDS)
            m &= (arr[:, 5] == 1) & (arr[:, 6] >= SERIAL_MIN) & (arr[:, 6] <= SERIAL_MAX)
            m &= (arr[:, 3] <= DUR_MAX)
            # dur>0：过期时刻必须在 (now, now+dur+60s]（过期镜像/垃圾出局）
            # dur==0：无时长可比（暗影形态类），存在即算（用户自管）
            m &= (arr[:, 3] == 0) | ((arr[:, 4] > now)
                                     & (arr[:, 4] <= now + arr[:, 3] + END_SLACK))
            # ★心火家族形状规则（2026-11-27 二次修订——用户裁决「按状态算不按时值算」）：
            # 真心火记录与神圣之灵同构（32B 槽：sid/dur/end/u5==1/serial），家族 sid 动态变。
            # serial 是记录分配序号，真记录集群实测 ∈[2.8M,4.0M]（两代实锤 2883599/3932175 +
            # 神圣之灵 2949134/3014671）；浮点垃圾（0x3f800000 序列）serial≈1.07e9 天然分离。
            # dur≈600000 保留作必要条件（心火 10min），serial 集群窗为「状态真值」判据。
            m_fire = (~m) & (arr[:, 5] == 1) & (arr[:, 6] >= 2_500_000) & (arr[:, 6] <= 4_500_000)                      & (np.abs(arr[:, 3].astype(np.int64) - 600000) <= 5000)                      & (arr[:, 4] > now) & (arr[:, 4] <= now + arr[:, 3] + END_SLACK)
            if m_fire.any():
                # 推断的心火：临时改写 arr 的 sid 列视图不可行（只读）——单独处理
                for i in np.nonzero(m_fire)[0]:
                    u = arr[i]
                    out.setdefault(8914, []).append({
                        'addr': hex(base + off + int(i) * 32),
                        'dur_ms': int(u[3]), 'end_left_ms': int(u[4]) - now,
                        'serial': int(u[6])})
            for i in np.nonzero(m)[0]:
                u = arr[i]
                sid = int(u[0])
                out.setdefault(sid, []).append({
                    'addr': hex(base + off + int(i) * 32),
                    'dur_ms': int(u[3]), 'end_left_ms': int(u[4]) - now,
                    'serial': int(u[6])})
            off += n
    return out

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

def reopen():
    global PID, h
    newpid = find_wow_pid()
    if newpid and newpid != PID:
        print(f'[reopen] pid {PID} -> {newpid}', flush=True)
        PID = newpid
        if h:
            k32.CloseHandle(h)
        h = k32.OpenProcess(0x0410, False, PID)

PID = find_wow_pid()
h = k32.OpenProcess(0x0410, False, PID) if PID else None

def main():
    global h
    t0 = time.time()
    while not h:
        if time.time() - t0 > 3600:
            print('no game (1h), exit', flush=True); return
        print('no game, retry 30s', flush=True)
        time.sleep(30); reopen()
    print(f'reader v11 start pid={PID}', flush=True)

    hot = []               # [(lo, hi)] 热点窗口（曾出现真记录的邻域）
    last_sweep = 0.0
    last_present = None
    n = 0
    while True:
        now = time.time()
        if not h or not k32.ReadProcessMemory(h, ctypes.c_void_p(0x1000),
                                              ctypes.create_string_buffer(4), 4,
                                              ctypes.byref(ctypes.c_size_t(0))):
            reopen()
            if not h:
                time.sleep(5); continue

        # 2026-11-24 致命修复：hot 存的是 (lo, hi) 地址区间，scan_regions 按
        # (base, size) 消费——直传 hot 会把「终点」当「长度」（2MB 窗口变
        # 824GB 假区域，16MB 步长爬 5 万次，单轮 10 分钟+，100% CPU）。
        # v11 上线以来每次会话僵死（06:50 全天、23:45、23:53）皆此因。
        found = scan_regions([(lo, hi - lo) for lo, hi in hot])
        # 热点更新：本真扫到的记录地址并入窗口
        for sid, recs in found.items():
            for r in recs:
                a = int(r['addr'], 16)
                w = (a - WIN, a + WIN)
                if not any(lo <= a <= hi for lo, hi in hot):
                    hot.append(w)
                    print(f'[hot] +窗口 {w[0]:#x}-{w[1]:#x}（sid={sid}）', flush=True)
        # 全堆扫：发现新区域（游戏重启/池搬家）
        # 2026-11-27 池搬家实锤：每次 buff 刷新 aura 池整个重分配（0x15d7a3ce→新地址），
        # 1MB 热点窗口 + 120s sweep 追不上 → sweep 提频到 25s 且 sweep 结果直接作为本轮 found
        # （sweep 本身就是全量真相，热点窗口只做 sweep 之间的快通道）。
        if now - last_sweep > SWEEP_EVERY or not hot:
            last_sweep = now
            t = time.time()
            fs = scan_regions(regions_all())
            for sid, recs in fs.items():
                for r in recs:
                    a = int(r['addr'], 16)
                    if not any(lo <= a <= hi for lo, hi in hot):
                        hot.append((a - WIN, a + WIN))
                        print(f'[sweep] +热点 {a:#x}（sid={sid}）', flush=True)
            print(f'[sweep] {len(hot)} 热点窗口, 用时 {time.time()-t:.1f}s', flush=True)
            found = fs   # sweep 全量真相直接采用（池搬家免疫）
            pruned = []
            for lo, hi in hot:
                keep = False
                for sid, recs in fs.items():
                    for r in recs:
                        aa = int(r['addr'], 16)
                        if lo <= aa <= hi:
                            keep = True
                            break
                    if keep:
                        break
                if keep:
                    pruned.append((lo, hi))
            hot = pruned[:6]   # 只留仍活着的窗口（旧池窗口丢弃）
        # 心火家族形状规则已下沉到 scan_regions（INFER_FIRE）。
        # present 从零重算（无任何缓存语义）
        present = {}
        auras = []
        for sid, recs in found.items():
            best = max(recs, key=lambda r: r['end_left_ms'])
            target = ALIAS.get(sid, sid)
            present[target] = True
            auras.append({'spellId': sid, 'name': KNOWN[sid], 'addr': best['addr'],
                          'instance': 0, 'dur_ms': best['dur_ms'],
                          'end_left_ms': best['end_left_ms'], 'serial': best['serial']})
        auras.sort(key=lambda e: e['spellId'])
        write_atomic({'ts': time.time(), 'stale': False, 'count': len(auras),
                      'pid': PID, 'auras': auras,
                      'present': sorted(present)})
        n += 1
        if n % 10 == 0:
            print(f'[beat] round={n} hot={len(hot)}', flush=True)
        key = tuple(sorted(present))
        if key != last_present:
            print(f"[{time.strftime('%H:%M:%S')}] present: "
                  + (', '.join(KNOWN[s] for s in sorted(present)) or '(empty)')
                  + f' | auras={len(auras)}', flush=True)
            last_present = key
        time.sleep(1.0)

if __name__ == '__main__':
    main()
