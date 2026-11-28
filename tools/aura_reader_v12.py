# -*- coding: utf-8 -*-
# aura_reader_v12.py — 2026-11-28 新布局考古版（推翻 v11 判据）
#
# 背景：v11 判据（32B 槽：sid@+0, dur@+12, end@+16, u5@+20==1, serial@+24）
# 是对 pid 45636 考古的。2026-11-28 连环崩溃重启后（45636→…→40700），
# 全堆扫 2791 只找到 7.7 小时前的过期尸体，活记录零命中——判据整体失效。
#
# v12 新布局（pid 40700 活体实证，差分+指纹法定位）：
#   记录里 dur 的位置 = 记录基准；字段相对 dur 的偏移：
#     dur-0x0C : 施法 spellId（1006 心火 / 14818 神圣之灵 / 2791 韧 / 11334 精神饱满）
#     dur-0x08 : 未知（小整数，如 241117）
#     dur+0x00 : dur_ms（600000 心火 / 3600000 灵·韧）
#     dur+0x04 : end_tick（GetTickCount 32 位，随时间单调→递减判活）
#     dur+0x08 : **状态位 == 1**（旧 v11 的 u5，字段从 +0x14 漂移到 +0x08）
#     dur+0x0C : serial（真记录集群 ∈ [2.8M, 4.0M]）
#     dur+0x10 : 偶然值（0 或浮点），不可用于识别
#
# 关键考古结论（2026-11-28）：
#   1. 真假记录的唯一分野 = dur+0x08 == 1 且 serial ∈ [2.8M,4.0M]；
#      假记录 +0x08 == 7（或其它）且 serial < 2.5M（如 2359317）
#   2. 同一 buff 可有多条活记录（按施法源区分），读"剩余最长者"作代表
#   3. end_tick 递减 = 真活数据；恒定不变 = 冻结镜像，必须丢弃
#
# 验收标准：present 正确 + end_left_ms 随时间递减。
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, threading
import numpy as np

OUT = r"D:\tdsh\wow\tools\aura_data.json"
SWEEP_EVERY = 90.0      # 全堆扫周期（全堆扫本身要 ~45s，周期必须远大于它）
WIN = 1 << 20

# 施法 spellId → 名字（记录里 dur-0x0C 处）
# ★2026-11-28 修正：10938 曾被误映射为心灵之火，但实测其 dur=3600s——
#   真心灵之火是 600s / 施法 1006。10938 是另一技能，不能当心火。
CASTER_NAME = {
    1006: '心灵之火',
    14818: '神圣之灵',
    2791: '真言术：韧',
    11334: '精神饱满',
    15473: '暗影形态',
    21562: '真言术：韧',   # 群体韧变体
}
# 施法 id → reader/keeper 用的 buff id（沿用既有 buff id 体系）
CASTER_TO_BUFFID = {
    1006: 8914,
    14818: 2791,
    2791: 19852,
    21562: 19852,
    11334: 429959,
    15473: 15473,
}
# 施法 id → 期望 dur_ms（用于交叉校验，防止同名不同时长的技能混入）
CASTER_DUR = {
    1006: 600000,
    14818: 3600000,
    2791: 3600000,
    21562: 3600000,
    11334: 900000,
}
KNOWN_CASTER_IDS = np.array(sorted(CASTER_NAME.keys()), dtype='<u4')

SERIAL_LO, SERIAL_HI = 2_800_000, 4_000_000
DUR_LO, DUR_HI = 5000, 7200000
END_SLACK = 60000

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('PartitionId', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]


def find_wow_pid():
    TH32CS = 0x2

    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD),
                    ('th32DefaultHeapID', ctypes.c_size_t), ('th32ModuleID', wt.DWORD),
                    ('cntThreads', wt.DWORD), ('th32ParentProcessID', wt.DWORD),
                    ('pcPriClassBase', ctypes.c_long), ('dwFlags', wt.DWORD),
                    ('szExeFile', ctypes.c_char * 260)]

    snap = k32.CreateToolhelp32Snapshot(TH32CS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k32.CloseHandle(snap)
            return pe.th32ProcessID
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return 0


PID = find_wow_pid()
h = None


def reopen():
    global PID, h
    newpid = find_wow_pid()
    if h:
        k32.CloseHandle(h)
        h = None
    if newpid:
        PID = newpid
        h = k32.OpenProcess(0x0410, False, PID)
    return h


k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID) if PID else None


def regions_all():
    rs = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
            rs.append((base, mbi.RegionSize))
        addr = base + max(mbi.RegionSize, 0x1000)
    return rs


def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''


def scan_regions(regions):
    """扫指定区域 → {buff_id: [record,...]}（v12 新判据）"""
    now = k32.GetTickCount()
    out = {}
    for base, size in regions:
        off = 0
        while off < size:
            n = min(16 * 1024 * 1024, size - off)
            data = rd(base + off, n)
            if not data:
                off += n
                continue
            # 需要看得见 dur 前 0x0C 与后 0x10
            usable = (len(data) // 4) * 4 - 8
            if usable <= 24:
                off += n
                continue
            arr = np.frombuffer(data[:usable], dtype='<u4')
            g = arr.astype(np.int64)
            # 掩码下标对齐：g[i]=dur, g[i+1]=end, g[i+2]=状态位, g[i+3]=serial
            dur = g[:-7]
            end = g[1:-6]
            st = g[2:-5]
            ser = g[3:-4]
            m = (dur >= DUR_LO) & (dur <= DUR_HI)
            m &= (end > now) & (end <= now + dur + END_SLACK)
            m &= (st == 1)
            m &= (ser >= SERIAL_LO) & (ser <= SERIAL_HI)
            for i in np.nonzero(m)[0]:
                dur_va = base + off + int(i) * 4
                cb = rd(dur_va - 0x0C, 4)
                if len(cb) != 4:
                    continue
                caster_id = struct.unpack('<I', cb)[0]
                if caster_id not in CASTER_NAME:
                    continue
                # 交叉校验：dur 必须匹配该施法 id 的期望时长（防同名不同时长技能混入）
                exp_dur = CASTER_DUR.get(caster_id)
                if exp_dur is not None and abs(int(dur[i]) - exp_dur) > 5000:
                    continue
                bsid = CASTER_TO_BUFFID.get(caster_id, caster_id)
                out.setdefault(bsid, []).append({
                    'addr': hex(dur_va),
                    'caster': caster_id,
                    'dur_ms': int(dur[i]),
                    'end_left_ms': int(end[i]) - now,
                    'serial': int(ser[i]),
                })
            off += n
    return out


def scan():
    """全堆扫（慢，约 50s）"""
    return scan_regions(regions_all())


def write_atomic(obj):
    import os
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    for _ in range(10):
        try:
            os.replace(tmp, OUT)
            return True
        except OSError:
            time.sleep(0.02)
    return False


def main():
    global h
    t0 = time.time()
    while not h:
        if time.time() - t0 > 3600:
            print('no game (1h), exit', flush=True)
            return
        time.sleep(10)
        reopen()
    print(f'reader v12 start pid={PID}', flush=True)
    n = 0
    hot = []            # [(lo,hi)] 曾出现真记录的可行区域（±WIN）
    sweep_out = {'hot': [], 'done': 0.0, 'busy': False}

    def sweep_worker():
        """后台全堆扫（45s）；完成后原子换 hot。绝不阻塞主循环。"""
        while True:
            if sweep_out['busy']:
                time.sleep(SWEEP_EVERY)
                continue
            sweep_out['busy'] = True
            try:
                t0w = time.time()
                full = scan_regions(regions_all())
                raw = []
                for _bsid, recs in full.items():
                    for r in recs:
                        a = int(r['addr'], 16)
                        raw.append((a - WIN, a + WIN))
                raw.sort()
                merged = []
                for lo, hi in raw:
                    if merged and lo <= merged[-1][1]:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
                    else:
                        merged.append((lo, hi))
                if merged:
                    sweep_out['hot'] = merged[:24]
                    sweep_out['done'] = time.time()
                print(f'[sweep] {len(merged)} 热点, {time.time()-t0w:.1f}s', flush=True)
            except Exception as e:
                print(f'[sweep-err] {e!r}', flush=True)
            finally:
                sweep_out['busy'] = False

    sweep_thread = threading.Thread(target=sweep_worker, daemon=True)
    sweep_thread.start()
    # 首轮等一次 sweep 建好热点
    while not sweep_out['hot']:
        time.sleep(0.5)
    hot = sweep_out['hot']

    # ★失联宽限（2026-11-28 端到端验收暴露）：点掉/施放任一 buff 时 aura 池整体
    # 重建，hot 窗口 1-2 秒扫不到已在身的其他 buff。若不宽限，keeper 会读到
    # 「三个全没」→ 一口气全补（实测 20:28:12 心火缺失导致灵/韧被误刷）。
    # 规则：上轮还在、本轮扫不到 → 保留 GRACE 秒（用 end_tick 继续推算剩余），
    # 超时才真正移除。代价：用户真点掉 buff 时，报告会晚 GRACE 秒。
    GRACE = 5.0
    last_seen = {}      # bsid → {'end_tick': int, 'ts': float, 'rec': dict}
    while True:
        t = time.time()
        hot = sweep_out['hot']          # 后台线程随时原子更新
        found = scan_regions([(lo, hi - lo) for lo, hi in hot])
        now_tick = k32.GetTickCount()
        present = {}
        auras = []
        for bsid in list(last_seen.keys()) + [b for b in found if b not in last_seen]:
            recs = found.get(bsid)
            if recs:
                best = dict(max(recs, key=lambda r: r['end_left_ms']))
                best['instances'] = len(recs)
                last_seen[bsid] = {'end_tick': now_tick + best['end_left_ms'],
                                   'ts': t, 'rec': best}
            else:
                ent = last_seen.get(bsid)
                if not ent:
                    continue
                # 宽限期内：保留（剩余用 end_tick 实时推算，不冻结）
                if (t - ent['ts']) > GRACE:
                    last_seen.pop(bsid, None)
                    continue
                best = dict(ent['rec'])
                best['end_left_ms'] = ent['end_tick'] - now_tick
                if best['end_left_ms'] <= 0:
                    last_seen.pop(bsid, None)
                    continue
                # 失联立刻复核：池搬家时旧记录消失但新地址仍有同施法id记录，
                # 在 ±4MB 大范围重扫一次（只 1 轮，命中即认）。真点掉则扫不到。
                a0 = int(ent['rec']['addr'], 16)
                verify = scan_regions([(a0 - 4 * WIN, 8 * WIN)])
                vrecs = verify.get(bsid)
                if vrecs:
                    vbest = dict(max(vrecs, key=lambda r: r['end_left_ms']))
                    vbest['instances'] = len(vrecs)
                    last_seen[bsid] = {'end_tick': now_tick + vbest['end_left_ms'],
                                       'ts': t, 'rec': vbest}
                    best = vbest
                else:
                    best['instances'] = 0   # 标记：宽限中（本轮未扫到）
            present[bsid] = True
            auras.append({
                'spellId': bsid,
                'name': CASTER_NAME.get(best['caster'], '?'),
                'caster': best['caster'],
                'addr': best['addr'],
                'dur_ms': best['dur_ms'],
                'end_left_ms': best['end_left_ms'],
                'serial': best['serial'],
                'instances': best['instances'],
            })
        auras.sort(key=lambda e: e['spellId'])
        write_atomic({'ts': time.time(), 'stale': False, 'count': len(auras),
                      'pid': PID, 'auras': auras, 'present': sorted(present)})
        n += 1
        if n % 20 == 0:
            print(f'[beat] round={n} hot={len(hot)} auras={len(auras)}', flush=True)
        time.sleep(max(0.2, 1.0 - (time.time() - t)))


if __name__ == '__main__':
    main()
