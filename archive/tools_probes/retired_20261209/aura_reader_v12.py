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
import ctypes, ctypes.wintypes as wt, struct, sys, json, os, time, threading
import numpy as np

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # ★2026-11-30：GBK 控制台导致 sweep/reopen 中文日志全乱码（体检 §2.7）
except Exception:
    pass

# ★2026-11-30 日志轮转（体检 P2：日志无限增长，beat 每 0.5s 一条是体量大头）。
# 诊断行改写旋转文件，cap 4MB，满了换 .1；stdout 仍照常（兼容手动重定向）。
RLOG = r"D:\tdsh\wow\tools\aura_reader_v12.log"
_RLOG_MAX = 4 * 1024 * 1024

def _rlog(msg):
    try:
        if os.path.exists(RLOG) and os.path.getsize(RLOG) > _RLOG_MAX:
            os.replace(RLOG, RLOG + '.1')
        with open(RLOG, 'a', encoding='utf-8', errors='replace') as f:
            f.write(f'{time.strftime("%m-%d %H:%M:%S")} {msg}\n')
    except Exception:
        pass

OUT = r"D:\tdsh\wow\tools\aura_data.json"
SWEEP_EVERY = 90.0      # （旧）全堆扫周期——已被 SWEEP_KEEPALIVE 取代，保留常量防外部引用
# ★2026-11-30 周期保鲜间隔：原实现「扫45s+睡45s」背靠背，池稳定时也常年 50%+ 单核
# （实测 99%）。改后：按需（记录丢失）≤2s 立即重扫，周期保鲜 600s 一次。
SWEEP_KEEPALIVE = 600.0
# ★2026-12-02 判据失效熔断（本次实测定案）：
#   事故：sweep 连续 157 次全 0 命中，每次 5-10s 满读 828MB 私有内存，
#   两个线程并行 ~1.45 核（实测 Tid 29304/26260 各 72%），持续 4.6 小时。
#   根因链：probe 说有 buff → reader hot 全空 → _zero_streak 触发 sweep
#   → sweep 0 命中（v12 判据对当前客户端已失效）→ 90s 后又触发 → 死循环。
#   修法：连续 N 次 0 命中 → 判定「判据失效」→ 长冷却（指数退避，封顶 1h），
#   并在 aura_data.json 写 deaf 标志（keeper 已认 reader_deaf 会静默，不误按）。
SWEEP_EMPTY_BREAKER = 3        # 连续这么多次 0 命中 → 熔断
SWEEP_BACKOFF_BASE = 300.0     # 熔断后首次冷却 5 分钟
SWEEP_BACKOFF_MAX = 3600.0     # 冷却封顶 1 小时
# ★2026-11-28 提速：原 1MB 半径。实测三条 buff 记录全在同一 64KB 页内
# （跨度 0KB），1MB 窗口 = 读 2MB × 3 窗口 = 6MB/轮（约 60ms）。
# 降到 32KB 仍留足余量（池内记录通常同页），单轮读 128KB（约 13ms）。
# 若未来记录分散，sweep 会重新合并出多个窗口，不依赖常量。
WIN = 32 * 1024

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
    976: '暗影防护',       # ★2026-11-30 实弹探针认出（_probe_shadow_protection.py，dur=600s 三记录同款分布）
}
# 施法 id → reader/keeper 用的 buff id（沿用既有 buff id 体系）
CASTER_TO_BUFFID = {
    1006: 8914,
    14818: 2791,
    2791: 19852,
    21562: 19852,
    11334: 429959,
    15473: 15473,
    976: 976,              # ★2026-11-30 暗影防护（buff id 沿用施法 id，同 15473 模式）
}
# 施法 id → 期望 dur_ms（用于交叉校验，防止同名不同时长的技能混入）
CASTER_DUR = {
    1006: 600000,
    14818: 3600000,
    2791: 3600000,
    21562: 3600000,
    11334: 900000,
    976: 600000,           # ★2026-11-30 实测 dur=600s（不是猜的，内存记录原值）
}
KNOWN_CASTER_IDS = np.array(sorted(CASTER_NAME.keys()), dtype='<u4')

SERIAL_LO, SERIAL_HI = 2_800_000, 4_000_000
DUR_LO, DUR_HI = 5000, 7200000
END_SLACK = 60000

k32 = ctypes.WinDLL('kernel32')
k32.GetTickCount.restype = ctypes.c_uint32
k32.OpenProcess.restype = ctypes.c_void_p
k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]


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
_h_lock = threading.RLock()      # 保护 h/PID 的换代（游戏重启时 sweep 线程与主循环并发）


def reopen():
    """重探游戏进程。加锁：sweep 线程可能正在用 h，绝不能与 CloseHandle 并发。"""
    global PID, h
    with _h_lock:
        newpid = find_wow_pid()
        if h:
            k32.CloseHandle(h)
            h = None
        if newpid:
            PID = newpid
            h = k32.OpenProcess(0x0410, False, PID)
        return h


def ensure_alive():
    """每轮探活：游戏崩溃/重启 → 换句柄。返回 (ok, 是否刚刚换了进程)。"""
    with _h_lock:
        cur = find_wow_pid()
        if not cur:
            return False, False          # 游戏没在跑
        if cur == PID and h:
            # 句柄仍有效？用 GetExitCodeProcess 快速验活（259=STILL_ACTIVE）
            code = wt.DWORD(0)
            k32.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
            if code.value == 259:
                return True, False
        reopen()
        return bool(h), True


k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID) if PID else None


def regions_all(private_only=False):
    rs = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFF0000:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        # ★2026-11-30：private_only=True 时只留 MEM_PRIVATE（0x40000）——
        # aura 池全在私有堆，sweep 跳过 mapped/image 区提速（41cca2c CPU 妥协不动）
        if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01) \
                and (not private_only or mbi.Type == 0x40000):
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
    _rlog(f'reader v12 start pid={PID}')
    try:
        with open(r'D:\tdsh\wow\tools\reader.pid', 'w') as f:
            f.write(str(os.getpid()))   # ★2026-11-30：auto_recover 看护用（免 powershell/cmdline 解析）
    except Exception:
        pass
    n = 0
    hot = []            # [(lo,hi)] 曾出现真记录的可行区域（±WIN）
    sweep_out = {'hot': [], 'done': 0.0, 'busy': False, 'swept': False, 'deaf': False}

    def sweep_worker():
        """后台全堆扫；★2026-11-30 改造：原「扫45s+睡45s」背靠背死循环，池稳定时也
        常年 50%+ 单核（实测 99%）。改为 2s 轮询 need 标志：
          ①按需（记录丢失→swept=False）→ ≤2s 立即重扫（原延迟 ≤45s，反而更好）；
          ②周期保鲜 SWEEP_KEEPALIVE=600s（慢漂移兑底，期间由 ±16MB 复核+按需扫兜住）。
        CPU 占比 ~50%+ → <15%。"""
        last_done = 0.0
        empty_streak = 0          # ★2026-12-02 连续 0 命中计数（判据失效熔断用）
        breaker_until = 0.0       # ★2026-12-02 熔断冷却截止墙钟
        while True:
            if sweep_out['busy']:
                time.sleep(1)
                continue
            # ★2026-12-02 熔断冷却期内不扫（判据已判定失效，扫了也是白烧 828MB）
            if time.time() < breaker_until:
                sweep_out['deaf'] = True      # 告知下游「reader 聋了」
                time.sleep(5)
                continue
            need_now = not sweep_out.get('swept')
            periodic = (time.time() - last_done) >= SWEEP_KEEPALIVE
            if not need_now and not periodic:
                time.sleep(2)
                continue
            # ★2026-11-30 最小间隔闸：活跃游玩时池漂移快于全堆扫（59s/8.5GB 追不上），
            # 按需触发会连轴转烧满核（实测 99%）。扫完 90s 内不再扫——追不上就别狂奔，
            # 期间 ±16MB 复核继续兜，CPU 封顶 ~40%。
            if time.time() - last_done < 90:
                time.sleep(5)
                continue
            sweep_out['busy'] = True
            try:
                t0w = time.time()
                full = scan_regions(regions_all(private_only=True))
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
                # ★2026-11-28 审查修复：无条件替换 hot（含空），并置 swept 标志。
                # 原实现 `if merged:` 导致「启动时身上恰好没目标 buff」→ hot 永不建立
                # → 主循环无限等待 → 该补 buff 的场景下工具彻底不工作。
                # 空 hot 也照常写盘，keeper 才能看到「三缺」去补。
                sweep_out['hot'] = merged[:24]
                sweep_out['swept'] = True
                sweep_out['done'] = time.time()
                last_done = sweep_out['done']
                took = time.time() - t0w
                print(f'[sweep] {len(merged)} 热点, {took:.1f}s', flush=True)
                _rlog(f'[sweep] {len(merged)} 热点, {took:.1f}s')
                # ★2026-12-02 熔断：连续 0 命中 = 判据对当前客户端失效
                # （v12 判据基于 pid 40700 考古；今日实测 pid 26344 上
                #  状态位==1 只剩 1 条、serial 全在 33.5M 区间外 → 判据整体失配）。
                # 继续扫只是每 90s 白读 828MB → 指数退避，别跟游戏抢核。
                if not merged:
                    empty_streak += 1
                    if empty_streak >= SWEEP_EMPTY_BREAKER:
                        cooldown = min(SWEEP_BACKOFF_MAX,
                                       SWEEP_BACKOFF_BASE * (2 ** (empty_streak - SWEEP_EMPTY_BREAKER)))
                        breaker_until = time.time() + cooldown
                        sweep_out['deaf'] = True
                        msg = (f'[熔断] 连续 {empty_streak} 次 0 命中 → 判据失效，'
                               f'冷却 {cooldown/60:.0f} 分钟。probe 可顶上；'
                               f'修法见 SWEEP_EMPTY_BREAKER 注释')
                        print(msg, flush=True)
                        _rlog(msg)
                else:
                    empty_streak = 0
                    sweep_out['deaf'] = False
            except Exception as e:
                print(f'[sweep-err] {e!r}', flush=True)
                _rlog(f'[sweep-err] {e!r}')
            finally:
                sweep_out['busy'] = False
            # ★2026-11-30：不再背靠背；下一轮由顶部 2s 轮询决定（need/保鲜到期才扫）

    sweep_thread = threading.Thread(target=sweep_worker, daemon=True)
    sweep_thread.start()
    # 首轮等一次 sweep 完成（不再以 hot 非空为条件——冷启动身上无 buff 时 hot 合法为空）
    _w0 = time.time()
    while not sweep_out.get('swept'):
        if time.time() - _w0 > 180:
            print('[!] 首次全堆扫 180s 未完成——继续运行但先报 stale', flush=True)
            _rlog('[!] 首次全堆扫 180s 未完成——先报 stale')
            break
        time.sleep(0.5)
    hot = sweep_out['hot']
    prev_ok = False          # 上次是否成功读到数据（供 stale 判定）
    _zero_streak = 0         # 连续全空计数（probe 门控盲区触发用）
    _last_probe_sweep_log = [0.0]  # 盲区触发日志节流

    # ★失联处理（2026-11-29 定案）：点掉/施放任一 buff 时 aura 池整体重建，
    # hot 窗口会短暂扫不到已在身的其他 buff。但**不能用时间宽限**——
    # 原 GRACE=5s 让真缺失也迟报 5 秒（实测点掉心火 5.1s 才补）。
    # 改为「扫不到立即 ±2MB 复核」：搬家场景 13ms 内就能找到新地址，
    # 真点掉则复核也找不到、立刻上报。零宽限、零误判。
    last_seen = {}      # bsid → {'end_tick': int, 'ts': float, 'rec': dict}
    blind_start = [0.0]   # ★盲区旗标（整份置疑）：0=非盲；非 0=进入盲区的墙钟
    BLIND_FALLBACK = 180.0  # 180s 兕底：防 sweep 线程异常让 keeper 永久哑火
    while True:
        t = time.time()
        # ★盲区清除：sweep 在进入盲区后完成过一轮 → 热窗已重建，置疑解除；
        # 或 180s 兕底到期（sweep 异常时不能让 keeper 永久静默）
        if blind_start[0] and (sweep_out['done'] > blind_start[0] or t - blind_start[0] > BLIND_FALLBACK):
            _rlog('[blind] 解除（%s）' % ('sweep 重建完成' if sweep_out['done'] > blind_start[0] else '180s 兕底'))
            blind_start[0] = 0.0
        # ★探活（2026-11-28 审查修复）：游戏崩溃/重启后必须换句柄，
        # 否则对死句柄读全失败 → 报「三缺」→ keeper 对已死的游戏盲发键。
        alive, switched = ensure_alive()
        if not alive:
            # 游戏不在跑：报 stale，keeper 看到 stale 会停手
            if prev_ok or True:
                write_atomic({'ts': time.time(), 'stale': True, 'reason': 'no_game',
                              'count': 0, 'pid': PID, 'auras': [], 'present': []})
            prev_ok = False
            time.sleep(3)
            continue
        if switched:
            print(f'[reopen] 游戏进程变更 → pid={PID}，清空热点与历史', flush=True)
            _rlog(f'[reopen] 游戏进程变更 → pid={PID}，清空热点与历史')
            last_seen.clear()
            sweep_out['hot'] = []
            sweep_out['swept'] = False
            time.sleep(2)
            continue
        hot = sweep_out['hot']          # 后台线程随时原子更新
        # ★2026-12-02 空 hot 快路径：无热点可扫时，scan_regions([]) 看似“零开销”，
        # 但主循环仍每 25ms 空转一轮（含 ensure_alive、json 原子写、日志拼接），
        # 实测熔断后还占 51% 单核。无 hot = 没东西可读 → 直接睡到下一次 sweep
        # 重建成 hot 或 5s 超时，期间维持 deaf/stale 标志（keeper 不盲按）。
        if not hot:
            write_atomic({'ts': time.time(), 'stale': False,
                          'blind': bool(blind_start[0]),
                          'deaf': bool(sweep_out.get('deaf')),
                          'swept_done': sweep_out.get('done', 0.0),
                          'count': 0, 'pid': PID, 'auras': [], 'present': []})
            # 睡到下一次 sweep 完成或 5s。用 swept 时间戳判重建，不用 hot 内容
            # （sweep 真扫到 0 热点时 hot 仍为空，但不应无限循环——时间到了就醒）。
            _sd0 = sweep_out.get('done', 0.0)
            _w0b = time.time()
            while time.time() - _w0b < 5.0:
                if sweep_out.get('done', 0.0) > _sd0:
                    break
                time.sleep(0.25)
            n += 1
            if n % 80 == 0:
                _rlog(f'[idle] hot 空，空转退避中（sweep={sweep_out.get("done", 0.0):.0f}）')
            continue
        found = scan_regions([(lo, hi - lo) for lo, hi in hot])
        now_tick = k32.GetTickCount()
        present = {}
        auras = []
        for bsid in list(last_seen.keys()) + [b for b in found if b not in last_seen]:
            recs = found.get(bsid)
            if recs:
                best = dict(max(recs, key=lambda r: r['end_left_ms']))
                best['instances'] = len(recs)
                # ★2026-11-29 治本：buff 被重施时记录会搬到新地址，hot 窗口可能仍指向
                # 旧地址的那条残留记录（剩余时间短）。表现：游戏里心火满值598s，
                # reader 却报25s → keeper 以为要补 → 狂补无效（游戏已满）→ 判未确认。
                # 判据：若本轮读到的剩余比上次骤降 >8s（正常每轮只掉不到1s），
                # 说明读到的可能是错误/旧记录 → 在旧地址±2MB 复核一次，取剩余最大。
                _prev = last_seen.get(bsid)
                if _prev is not None:
                    _prev_left = _prev['rec']['end_left_ms'] / 1000.0
                    _now_left = best['end_left_ms'] / 1000.0
                    if _prev_left - _now_left > 8.0:   # 骤降，疑似记录搬家
                        a0 = int(_prev['rec']['addr'], 16)
                        verify = scan_regions([(a0 - 2 * 1024 * 1024, 4 * 1024 * 1024)])
                        vrecs = verify.get(bsid)
                        if vrecs:
                            vbest = dict(max(vrecs, key=lambda r: r['end_left_ms']))
                            if vbest['end_left_ms'] > best['end_left_ms']:
                                vbest['instances'] = len(vrecs)
                                best = vbest          # 复核找到更长剩余 → 用新的（搬家成功）
                last_seen[bsid] = {'end_tick': now_tick + best['end_left_ms'],
                                   'ts': t, 'rec': best}
            else:
                ent = last_seen.get(bsid)
                if not ent:
                    continue
                # ★2026-11-29 去时间宽限（原 GRACE=5s 导致真缺失迟报 5 秒，
                # 用户实测「点掉心火后 5.1 秒才补上」）。
                # ★2026-11-30 复核梯：±16MB → ±64MB → ±192MB。缺失事件低频
                # （只在 buff 掉落/迁移时触发），最坏 ~3s；命中即记迁移距离，
                # 拿实测数据定梯长。梯尽仍未命中 → 见下方 blind 处理。
                a0 = int(ent['rec']['addr'], 16)
                vbest = None
                for rng in (16, 64, 192):
                    verify = scan_regions([(a0 - rng * 1024 * 1024, 2 * rng * 1024 * 1024)])
                    vrecs = verify.get(bsid)
                    if vrecs:
                        vbest = dict(max(vrecs, key=lambda r: r['end_left_ms']))
                        vbest['instances'] = len(vrecs)
                        try:
                            _dist = abs(int(vbest['addr'], 16) - a0) // 1024 // 1024
                            _rlog(f'[迁移] bsid={bsid} 复核梯 ±{rng}MB 命中，迁移距离 ~{_dist}MB')
                        except Exception:
                            pass
                        break
                if vbest is not None:
                    last_seen[bsid] = {'end_tick': now_tick + vbest['end_left_ms'],
                                       'ts': t, 'rec': vbest}
                    best = vbest
                else:
                    # 复核梯尽仍未命中 → 两种可能：①真被你点掉了 ②过地图记录搬到
                    # 很远的新池。无法区分 → 置盲区旗（整份置疑，keeper 静默），
                    # 同时触发一次全堆扫——sweep 完成后 blind 解除；若真被点掉，
                    # keeper 恢复后按缺失补（代价：真点掉的补挂延迟一次 sweep，
                    # 换取迁移期不再对镜像记录狂按——今夜实测心火每 2-5min 假风暴的根治）。
                    last_seen.pop(bsid, None)
                    if not blind_start[0]:
                        _rlog(f'[blind] 进入盲区：bsid={bsid} 复核梯(±192MB)未尽命中，触发全堆扫')
                    blind_start[0] = blind_start[0] or t
                    if not sweep_out['busy']:
                        sweep_out['swept'] = False      # 触发后台立即全堆扫
                    continue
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
        # ★probe 门控盲区触发（2026-11-30）：UnitAura 真值说有 buff、hot 窗口却全空
        # → 必然是池搬家失明（不是玩家真空身）→ 触发按需全堆扫重建热点。
        # probe 不健康（无光环/读图/死亡）时不触发，防真空身场景狂扫。
        if not auras:
            _zero_streak += 1
        else:
            _zero_streak = 0
        if _zero_streak >= 80 and not sweep_out['busy']:   # 80×25ms = 2s 稳定全空
            try:
                _pj = json.load(open(r"D:\tdsh\wow\tools\buffprobe_state.json", encoding='utf-8'))
                _seen = set(_pj.get('seen') or [])
                # ★只认白名单 buff：玩家身上只有非目标 aura 时全空是正常的，不触发
                _hit = (any(any(_k in _nm for _k in ('心灵之火', '神圣之灵', '真言术', '防护暗影'))
                             for _nm in _seen)
                        or any((_pj.get(_k) or 0) > 0
                               for _k in ('fire', 'spirit', 'fort', 'shadow')))
                if _pj.get('healthy') and _hit and time.time() - _pj.get('wall_ts', 0) < 5:
                    # ★2026-12-02 熔断联动：sweep 已判定「判据失效」（deaf）→ 不再触发。
                    # 事故复盘：这里每 2s 把 swept 置 False → sweep 每 90s 白读 828MB
                    # ×157 次 4.6 小时。判据坏的时候，触发得越频繁越费电。
                    if sweep_out.get('deaf'):
                        if time.time() - _last_probe_sweep_log[0] > 600:   # 10 分钟一次就够
                            _last_probe_sweep_log[0] = time.time()
                            _rlog('[blind] probe 有 buff 但判据已熔断（deaf）——不触发扫，靠 probe 顶上')
                    else:
                        if time.time() - _last_probe_sweep_log[0] > 10:   # 节流：worker 自有 90s 闸，日志别跟着刷
                            _last_probe_sweep_log[0] = time.time()
                            _rlog(f'[blind] probe 真值有白名单 buff 而 hot 全空 → 触发按需全堆扫（池搬家失明）')
                        sweep_out['swept'] = False
                        _zero_streak = 0
            except Exception:
                pass
        # stale 判定：本轮扫过 hot 却一条记录都没有，且历史也空 → 可能失明。
        # 但只要 hot 本身为空（冷启动/池搬走），sweep 会重建，不算 stale。
        # 真正失明的信号是「有 hot 但读不到任何字节」——用读失败计数判。
        read_ok = True
        if hot and not found:
            # 有热点却零命中：抽样验证一处能否读出（区分「真没 buff」和「句柄失效」）
            lo, hi = hot[0]
            read_ok = len(rd(lo, 16)) > 0 or (hi - lo) < 16
        stale = (not read_ok)
        if not stale:
            prev_ok = True
        write_atomic({'ts': time.time(), 'stale': stale,
                      'blind': bool(blind_start[0]),
                      # ★2026-12-02：deaf=判据失效（连续 0 命中熔断）。
                      # keeper 侧 _state_from_memory 已认 swept_done<300s 判 reader_deaf 静默，
                      # 但那是时间窗推断；这里给显式标志，下游可直接消费。
                      'deaf': bool(sweep_out.get('deaf')),
                      'swept_done': sweep_out.get('done', 0.0),
                      'count': len(auras),
                      'pid': PID, 'auras': auras, 'present': sorted(present)})
        n += 1
        if n % 20 == 0:
            _rlog(f'[beat] round={n} hot={len(hot)} auras={len(auras)}')   # 体量大头，只进旋转文件不进 stdout
        # ★2026-11-28 提速：热点扫描仅 13ms、JSON 写 0.5ms，原 1.0s 周期
        # 纯属浪费——用户要求毫秒级响应。改为固定 25ms 周期（≈40Hz），
        # 单轮实际开销约 14ms，CPU 占用可控。
        time.sleep(max(0.005, 0.025 - (time.time() - t)))


if __name__ == '__main__':
    main()
