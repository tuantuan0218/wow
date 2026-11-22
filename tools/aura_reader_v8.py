# -*- coding: utf-8 -*-
# ⚠ 已淘汰——现役是 aura_reader_v11.py（无状态快照版），本文件勿跑勿改。
# aura_reader_v8.py - 光环 + 剩余时间：池合并 + expiration 地址表（后台线程重扫）
# 输出 aura_data.json: {ts, pools, stale, auras:[{spellId,name,slot,addr,expires,remaining}]}
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, threading
import numpy as np

def find_wow_pid():
    """自动探测 Wow.exe PID（游戏重启后免手改；2026-11-22 22312→25444 事故根治）"""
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
            k.CloseHandle(snap)
            return pe.th32ProcessID
        ok = k.Process32Next(snap, ctypes.byref(pe))
    k.CloseHandle(snap)
    return 0

PID = find_wow_pid()
BASE = 0x7ff7b8780000   # 未使用（池定位全堆扫，ASLR 安全）
OUT = r"D:\tdsh\wow\tools\aura_data.json"
POOLS_FILE = r"D:\tdsh\wow\tools\last_pool.json"
EXPS_FILE = r"D:\tdsh\wow\tools\exp_addrs.json"
GT_EPOCH_FILE = r"D:\tdsh\wow\tools\gt_epoch.json"

KNOWN = {1006: '心灵之火', 2791: '真言术：韧', 14818: '神圣之灵', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ID_VALS = sorted(KNOWN.keys())
ALL_IDS = sorted(set(KNOWN.keys()) | {589, 2944, 15286})

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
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

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

# ---------- 池定位（v7 逻辑） ----------
def locate_pool():
    regions = regions_all()
    CH = 16 * 1024 * 1024
    hits = []
    for base, size in regions:
        off = 0
        while off < size:
            n = min(CH, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            cnt = (len(data) // 4) * 4
            arr = np.frombuffer(data[:cnt], dtype='<u4')
            for sid in ID_VALS:
                idx = np.nonzero(arr == sid)[0]
                for k in idx:
                    hits.append((base + off + int(k) * 4, sid))
            off += n
    if not hits:
        return None, 0
    hits.sort()
    clusters = []
    cur = [hits[0]]
    for a, sid in hits[1:]:
        if a - cur[-1][0] <= 0x400:
            cur.append((a, sid))
        else:
            clusters.append(cur); cur = [(a, sid)]
    clusters.append(cur)
    best, best_n = None, 0
    for cl in clusters:
        addrs = [a for a, _ in cl]
        if len(cl) >= 3 and all(8 <= addrs[i+1] - addrs[i] <= 0x40 for i in range(len(addrs)-1)):
            nid = len({s for _, s in cl})
            if nid > best_n:
                best, best_n = cl, nid
    if not best:
        return None, 0
    return min(a for a, _ in best) & ~0xF, best_n

def load_pool_list():
    try:
        return [int(p, 16) for p in json.load(open(POOLS_FILE))["pools"]]
    except Exception:
        return []

def save_pool_list(pools):
    try:
        json.dump({"pools": [hex(p) for p in pools], "ts": time.time()}, open(POOLS_FILE, "w"))
    except Exception:
        pass

def parse_pool(pool_base, span=0x900):
    raw = rd(pool_base, span)
    if not raw:
        return []
    n = len(raw) // 4
    u = struct.unpack(f'<{n}I', raw)
    out = []
    for i, v in enumerate(u):
        if v in KNOWN and i > 0:
            out.append({"addr": hex(pool_base + i*4), "slot": u[i-1],
                        "spellId": v, "name": KNOWN[v]})
    seen = {}
    for e in out:
        seen.setdefault(e["spellId"], e)
    return list(seen.values())

# ---------- expiration 扫描（后台线程） ----------
GT_EPOCH = {'gt': None, 'unix': None}   # GetTime <-> unix 时间标定
def load_gt_epoch():
    try:
        d = json.load(open(GT_EPOCH_FILE))
        GT_EPOCH['gt'] = d['gt']; GT_EPOCH['unix'] = d['unix']
    except Exception:
        pass

def exp_scan_thread(stop_evt, exp_table):
    """后台线程：每 5 分钟全堆扫 (expiration float, 邻域 spellId) 对，更新 exp_table
    值域自适应：上界 = max(已知最大 exp + 7200, 34500)——补挂新 exp ≤ 旧 exp + 7200
    （GetTime 增量 <2h），数学上保证永远覆盖；下界固定 18000（服务器运行起点）"""
    def bounds():
        max_known = max((v['exp'] for v in exp_table.values()), default=31849.83)
        hi = min(max_known + 7200.0, 60000.0)
        lo_u = struct.unpack('<I', struct.pack('<f', 18000.0))[0]
        hi_u = struct.unpack('<I', struct.pack('<f', hi))[0]
        return np.uint64(lo_u), np.uint64(hi_u)
    CH = 16 * 1024 * 1024
    while not stop_evt.is_set():
        try:
            results = []
            regions = regions_all()
            LO, HI = bounds()
            t0 = time.time()
            for base, size in regions:
                off = 0
                while off < size:
                    n = min(CH, size - off)
                    data = rd(base + off, n)
                    if not data:
                        off += n; continue
                    cnt = (len(data) // 4) * 4
                    arr = np.frombuffer(data[:cnt], dtype='<u4').astype(np.uint64)
                    m = (arr >= LO) & (arr <= HI)
                    if not m.any():
                        off += n; continue
                    kin = np.isin(arr, ALL_IDS)
                    cs = np.concatenate([[0], np.cumsum(kin.astype(np.int32))])
                    idxs = np.arange(len(arr))
                    near = (cs[np.minimum(idxs + 26, len(arr))] - cs[np.maximum(idxs - 26, 0)]) > 0
                    both = m & near
                    for k in np.nonzero(both)[0]:
                        ki = int(k)
                        fv = struct.unpack('<f', struct.pack('<I', int(arr[ki])))[0]
                        lo_i, hi_i = max(0, ki-26), min(len(arr), ki+26)
                        for j in range(lo_i, hi_i):
                            if int(arr[j]) in ALL_IDS:
                                results.append((base + off + ki*4, fv, int(arr[j])))
                                break
                    off += n
            # 同一 spellId 取「最大 exp」= 最新一次施放（历史记录 exp 更小）
            g_now = get_now_gt() or 19600.0
            best = {}
            for va, fv, sid in results:
                if sid not in best or fv > best[sid][0]:
                    best[sid] = (fv, va)
            exp_table.clear()
            exp_table.update({sid: {'exp': fv, 'addr': hex(va)} for sid, (fv, va) in best.items()})
            print(f'[exp-scan] {time.strftime("%H:%M:%S")} '
                  + ', '.join(f'{KNOWN.get(s, s)}={v["exp"]:.1f}' for s, v in sorted(exp_table.items())),
                  flush=True)
        except Exception as e:
            print(f'[exp-scan] error: {e}', flush=True)
        stop_evt.wait(300.0)

def get_now_gt():
    """当前 GetTime 估计：标定锚 + unix 差"""
    if GT_EPOCH['gt'] is None:
        return None
    return GT_EPOCH['gt'] + (time.time() - GT_EPOCH['unix'])

def write_atomic(obj):
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    import os
    for i in range(10):
        try:
            os.replace(tmp, OUT); return
        except OSError:
            time.sleep(0.02)

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    if not PID or not h:
        print(f'Wow.exe not running (pid={PID}, h={h}), exit', flush=True)
        return
    load_gt_epoch()
    pools = load_pool_list()
    t0p = time.time()
    while True:                       # 游戏刚起/登录界面时池未生成：等待而非退出
        pool, nid = locate_pool()
        if pool and nid >= 2 and pool not in pools:
            pools.append(pool)
        if pools:
            break
        if time.time() - t0p > 3600:
            print('pool not found (1h), exit', flush=True)
            return
        print(f'pool not found (pid={PID}), retry 30s — 进世界后自动接上', flush=True)
        time.sleep(30)
    save_pool_list(pools)
    print(f'pools: {[hex(p) for p in pools]}', flush=True)

    exp_table = {}
    stop_evt = threading.Event()
    th = threading.Thread(target=exp_scan_thread, args=(stop_evt, exp_table), daemon=True)
    th.start()

    t0 = time.time()
    nread = 0
    last_ids = None
    while time.time() - t0 < dur:
        merged = {}
        for p in pools:
            for e in parse_pool(p, span=0x900):
                merged[e['spellId']] = e
        now_gt = get_now_gt()
        auras = sorted(merged.values(), key=lambda e: e['spellId'])
        for e in auras:
            ei = exp_table.get(e['spellId'])
            if ei:
                e['expires'] = round(ei['exp'], 1)
                e['exp_addr'] = ei['addr']
                if now_gt:
                    e['remaining'] = max(0, round(ei['exp'] - now_gt, 1))
        ids_now = sorted(merged.keys())
        data = {'ts': time.time(), 'pools': [hex(p) for p in pools], 'count': len(auras),
                'stale': False, 'gt_now': round(now_gt, 1) if now_gt else None, 'auras': auras}
        write_atomic(data)
        nread += 1
        if ids_now != last_ids:
            print(f"[{time.strftime('%H:%M:%S')}] {len(auras)} auras: "
                  + ', '.join(f"{e['name']}({e.get('remaining','?')}s)" for e in auras) or '(empty)', flush=True)
            last_ids = ids_now
        time.sleep(0.5)
    stop_evt.set()
    print(f'done, {nread} reads', flush=True)

if __name__ == '__main__':
    main()
