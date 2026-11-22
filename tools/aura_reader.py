# -*- coding: utf-8 -*-
# ⚠ 已淘汰（初代）——现役是 aura_reader_v11.py，本文件勿跑勿改。
# 头部 PID/BASE 硬编码已死（游戏重启即失效），照跑只会空转。
# 演进史：本文件 → v8（自动探 PID）→ v9（事件模型）→ v10（serial 时代）→ v11（现役）。
#
# aura_reader.py - 玩家光环读取器：自动定位 aura 池 -> 10Hz 解析 (slot, spellId) -> aura_data.json
# 用法: python aura_reader.py [duration_s]  (缺省长驻)
# 池定位：全堆扫已知 spell ID 聚簇（>=3 个不同 ID 在 0x400 内），取最大簇的池头
# 条目结构（2026-11-22 实测）：(u32 slotHint, u32 spellId) 对数组，后跟 duration 数组
import ctypes, ctypes.wintypes as wt, struct, sys, json, time
import numpy as np

PID = 22312
BASE = 0x7ff7b8780000
OUT = r"D:\tdsh\wow\tools\aura_data.json"
KNOWN = {1006: '心灵之火', 2791: '真言术：韧', 14818: '神圣之灵', 15473: '暗影形态',
         20762: '灵魂石复活', 429959: '精神饱满', 1248406: '进食充分',
         589: '暗言术：痛', 2944: '瘟疫', 15286: '吸血鬼的拥抱'}
ID_VALS = sorted(KNOWN.keys())

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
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

def locate_pool():
    """全堆扫已知 ID，找「8 字节等距」的活跃池（缓存池 ID 间隔散乱）"""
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
                    hits.append((base + off + int(k)*4, sid))
            off += n
    if not hits:
        return None, 0
    hits.sort()
    # 聚簇（0x400 邻域），然后只保留「ID 间隔全 == 8」的簇 = 活跃列表
    clusters = []
    cur = [hits[0]]
    for a, sid in hits[1:]:
        if a - cur[-1][0] <= 0x400:
            cur.append((a, sid))
        else:
            clusters.append(cur)
            cur = [(a, sid)]
    clusters.append(cur)
    best, best_n = None, 0
    for cl in clusters:
        addrs = [a for a, _ in cl]
        # 槽对结构：条目相邻（间距 8~0x40，允许 buff 增删造成的小 gap）
        if len(cl) >= 3 and all(8 <= addrs[i+1] - addrs[i] <= 0x40 for i in range(len(addrs)-1)):
            nid = len({s for _, s in cl})
            if nid > best_n:
                best, best_n = cl, nid
    if not best:
        return None, 0
    pool_base = min(a for a, _ in best) & ~0xF
    return pool_base, best_n

def write_atomic(obj):
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    import os
    for i in range(10):
        try:
            os.replace(tmp, OUT)
            return
        except OSError:
            time.sleep(0.02)

def parse_pool(pool_base, span=0x400):
    """以 KNOWN ID 为锚：ID 所在 u32 的前一 u32 = slot hint"""
    raw = rd(pool_base, span)
    if not raw:
        return []
    n = len(raw)//4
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

LAST_POOL = r"D:\tdsh\wow\tools\last_pool.json"

def load_pool_list():
    try:
        return [int(p, 16) for p in json.load(open(LAST_POOL))["pools"]]
    except Exception:
        return []

def save_pool_list(pools):
    try:
        json.dump({"pools": [hex(p) for p in pools], "ts": time.time()},
                  open(LAST_POOL, "w"))
    except Exception:
        pass

def locate_by_head():
    """槽池结构头特征：0x00A0A000 / 0xD5D5D500 / 0x0531xxxx / 0x02700008 四连"""
    regions = regions_all()
    CH = 16 * 1024 * 1024
    pat = struct.pack('<4I', 10539776, 3579139392, 87058474, 40899480)
    cands = []
    for base, size in regions:
        off = 0
        while off < size:
            n = min(CH, size - off)
            data = rd(base + off, n)
            if not data:
                off += n; continue
            j = data.find(pat)
            while j >= 0:
                cands.append(base + off + j - 0x10)  # 块头回退
                j = data.find(pat, j + 1)
            off += n
    if not cands:
        return None
    # 最多的一段（槽池块聚集）
    cands.sort()
    best, bestn = cands[0], 1
    cur, curn = cands[0], 1
    for a in cands[1:]:
        if a - cur < 0x4000:
            curn += 1
        else:
            if curn > bestn: best, bestn = cur, curn
            cur, curn = a, 1
    if curn > bestn: best, bestn = cur, curn
    return best if bestn >= 3 else None

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    RESCAN_EVERY = 300.0   # 每 5 分钟全堆扫一次，发现新池加入列表
    print("locating aura pool...", flush=True)
    pools = load_pool_list()
    pool, nid = locate_pool()
    if pool and nid >= 2 and pool not in pools:
        pools.append(pool)
    if not pools:
        p2 = locate_by_head()
        if p2:
            pools.append(p2)
    if not pools:
        print("pool not found", flush=True)
        return
    save_pool_list(pools)
    print(f"pools: {[hex(p) for p in pools]}", flush=True)
    t0 = time.time()
    last_rescan = time.time()
    nread = 0
    last_ids = None
    while time.time() - t0 < dur:
        # 合并所有已知池（buff 掉了旧池槽 ID 会清零，并集恒正确）
        merged = {}
        for p in pools:
            for e in parse_pool(p, span=0x900):
                merged[e["spellId"]] = e
        auras = sorted(merged.values(), key=lambda e: e["spellId"])
        ids_now = sorted(merged.keys())
        data = {"ts": time.time(), "pools": [hex(p) for p in pools],
                "count": len(auras), "stale": False, "auras": auras}
        write_atomic(data)
        nread += 1
        if ids_now != last_ids:
            print(f"[{time.strftime('%H:%M:%S')}] {len(auras)} auras: "
                  + (', '.join(f"{e['name']}({e['spellId']})" for e in auras) or '(empty)'), flush=True)
            last_ids = ids_now
        # 周期全堆重扫：发现新池（重建/漂移）加入列表
        if time.time() - last_rescan > RESCAN_EVERY:
            new_pool, new_nid = locate_pool()
            if new_pool and new_nid >= 2 and new_pool not in pools:
                pools.append(new_pool)
                save_pool_list(pools)
                print(f"+new pool {new_pool:#x} ({new_nid} IDs), total {len(pools)}", flush=True)
            last_rescan = time.time()
        time.sleep(0.5)
    print(f"done, {nread} reads", flush=True)

if __name__ == '__main__':
    main()
