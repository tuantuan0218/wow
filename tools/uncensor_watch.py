# -*- coding: utf-8 -*-
# uncensor_watch.py - 反和谐自动挂载器（Python 发现 + C# pin.exe 写环）
#
# ★★2026-12-09 模型更正（General.log 实测，推翻旧「出生瞬间读走」论）：
#   客户端把 overrideArchive 生效的读点在【登录/重登时的 LoadGameCVars】，
#   不是进程出生瞬间。本局 11092 实测链（Logs/General.log）：
#     出生 +14s AccountLogin → +20s CharacterSelect → +23s PreLoadGameCVars
#     → **+26s LoadGameCVars（生效读点，客户端自驱非用户门控）** → +117s 进世界。
#   12-07 14184（19:50 裸启→21:55 挂 pin→21:57 用户 relog 生效）与本局
#   initCounter 1→3（00:16:46/00:18:14）互证。
#   推论：①重登会重读 → 已进世界进程挂写环+重登即可修（无需重启游戏）；
#         ②写环只需在 LoadGameCVars 前就位（出生后 ~26s，从容）；
#         ③出生窗口（0-9s）是崩溃区（3 次崩溃全在出生挂后 3-9s），别去。
#
# 为什么混合：.NET Process.GetProcessesByName 本机挂死过；C# Toolhelp32 枚举偶发残缺。
#   #   Python 的 Toolhelp32 枚举实测稳定（242 条全量），负责发现 Wow.exe 并在
#   年龄过闸（>=SAFE_AGE_S，避开崩溃区、赶在 LoadGameCVars 前）后 spawn
#   pin.exe --any <pid>；C# pin.exe 另有 12s 年龄闸（纵深防御，越层越保险）。
# 背景（CNWoW_Patcher README）：国服客户端启动时按区域把 overrideArchive 默认值强设 1，
#   （「启动瞬间读走固定」论已被 12-09 General.log 证据推翻，见顶注。）#   无限服 _forever_ 1.60.1.71309 偏移（ini + 活体验证 sha256 一致）：
#     uncensor_rva=0x84A3608  svc_rva=0x84A3550  sig_rva=0x30E9B3  svc_value_off=0x120
#
# ★2026-12-08 22:2x 修「又掉了」根因（progress 记录）：
#   21:12:25 游戏 21968 启动时**没有任何 watcher/pin 在跑**（上一轮 pin 挂的是已死的
#   21616，15min 窗口 21:18 就到期）→ 启动窗口期无人覆写，客户端读走 1 → 画面和谐。
#   事后字节已回 0 也无法补救「本次登录已发生的读」→ 需重登才重读（重登会重读）。#   两处结构性补丁：
#     ① --attach <pid>：对**已在运行**的进程常驻守护（pin 15min 窗口到期自动重挂），
#        让「用户随时重登」都有写环在守，不再赌启动那 5 秒被逮到。
#     ② uncensor_state.json：每拍落盘真值（byte+4 槽位），prod_status 才可能报红——
#        此前 pin 死掉全靠用户肉眼发现「又掉了」。
#
# 用法：
#   python uncensor_watch.py              # 守护任意活的 Wow（年龄>=SAFE_AGE_S 即挂写环）#   python uncensor_watch.py --attach PID # 常驻守护已有进程（重登场景；pin 死即重挂）
#   python uncensor_watch.py --pid PID    # 一次性 spawn pin 后退出（旧行为，调试用）
import ctypes, ctypes.wintypes as wt, json, os, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PIN_EXE = os.path.join(HERE, 'pin.exe')
STATE = os.path.join(HERE, 'uncensor_state.json')
BIRTH = os.path.join(HERE, 'uncensor_birth.json')
# ★年龄闸（唯一真闸在 pin.cs MIN_AGE_S=12，watcher 不重复设以免错过首读）：
#   出生 0-9s 是崩溃区（3 次崩溃全在出生挂后 3-9s）；LoadGameCVars 生效读点
#   在出生后 ~26s。12s = 避开崩溃区 + 稳覆盖首读（别设 20s：热缓存/换机
#   时序更快会错过首读）。此处常量仅作文档/测试参照，挂载时不再判它。
SAFE_AGE_S = 12
# 客户端 General.log 里 LoadGameCVars（登录 CVar 生效读）标记行 —— startup_covered 的真证据
CVAR_LOG = r'D:\World of Warcraft\_forever_\Logs\General.log'
CVAR_MARK = 'LoadGameCVars request dispatch'
AGE_MAX_S = 5  # 保留：兼容旧引用；挂载策略已改由 SAFE_AGE_S 决定
UNCENSOR_RVA = 0x862A5C8   # ★71542 重标定（2026-12-19 03:4x，= svc_rva+0xB8，byte 实测 01；71427 旧值 0x85E15C8）
SVC_RVA = 0x862A510        # ★71542 重标定（+0x88 名字内联，读侧槽指针结构未变；71427 旧值 0x85E1510）
# ★写集/判据口径（2026-12-10 定案，e47b9d5 实证；2026-12-12 增补 0x158）：
#   · 写集（pin.exe 侧）= 全量 0x08/0x50/0x118/0x160 + 0x10/0x14/0x18 + 0x120..0x12B
#     + 0x158（71346 新增 qword 当前值，出生即 1，旧写集漏写=坟包根因）——
#     「收窄写集只写 0x08/0x50」实测画面失效，e47b9d5 回滚后才有视觉确认；
#     铁律：改写集必须过用户视觉确认。旧「+0x118/+0x160 是相邻对象、写它=崩溃向量」
#     的说法已被该实证推翻（那是收窄版时期的误读），勿再据此收窄。
#   · 读侧判定（本工具/check）只看 +0x08/+0x50 串槽 + +0x10 三元组——这是判定口径，
#     不是写集口径；0x118/0x160 仅作信息展示，不代表「不许写」。
SLOTS = (0x08, 0x50)

k32 = ctypes.WinDLL('kernel32', use_last_error=True)


class PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('pid', wt.DWORD),
                ('defHeap', ctypes.c_void_p), ('modID', wt.DWORD), ('cntThreads', wt.DWORD),
                ('ppid', wt.DWORD), ('priClass', ctypes.c_long), ('flags', wt.DWORD),
                ('exe', ctypes.c_wchar * 260)]


class ME32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('mid', wt.DWORD), ('ppid', wt.DWORD),
                ('gcnt', wt.DWORD), ('pcnt', wt.DWORD),
                ('base', ctypes.POINTER(ctypes.c_byte)), ('size', wt.DWORD),
                ('hmod', ctypes.c_void_p), ('name', ctypes.c_wchar * 256),
                ('path', ctypes.c_wchar * 260)]


def find_wow_pids():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == -1:
        return []
    pe = PE32(); pe.dwSize = ctypes.sizeof(PE32)
    out = []
    ok = k32.Process32FirstW(snap, ctypes.byref(pe))
    while ok:
        if pe.exe.lower() == 'wow.exe':
            out.append(pe.pid)
        ok = k32.Process32NextW(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def module_base(pid):
    snap = k32.CreateToolhelp32Snapshot(0x18, pid)
    if not snap or snap == -1:
        return None
    me = ME32(); me.dwSize = ctypes.sizeof(ME32)
    b = None
    ok = k32.Module32FirstW(snap, ctypes.byref(me))
    while ok:
        if me.name.lower() == 'wow.exe':
            b = ctypes.cast(me.base, ctypes.c_void_p).value
            break
        ok = k32.Module32NextW(snap, ctypes.byref(me))
    k32.CloseHandle(snap)
    return b


def read_mem(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return None


def read_q(h, addr):
    d = read_mem(h, addr, 8)
    return struct.unpack('<Q', d)[0] if d and len(d) == 8 else 0


def read_cstr(h, addr, n=8):
    if not addr:
        return None
    d = read_mem(h, addr, n)
    return d.split(b'\x00')[0] if d else None


def uncensor_truth(pid):
    """→ dict(byte, slots, ok) 或 None（读不到）。只读，不写。"""
    base = module_base(pid)
    if not base:
        return None
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    if not h:
        h = k32.OpenProcess(0x0438, False, pid)
    if not h:
        return None
    try:
        v = read_mem(h, base + UNCENSOR_RVA, 1)
        svc = read_q(h, base + SVC_RVA)
        slots = [read_cstr(h, read_q(h, svc + s), 4) for s in SLOTS] if svc else []
        tri = read_mem(h, svc + 0x10, 12) if svc else None
        byte = v[0] if v else None
        ok = (byte == 0) and bool(slots) and all(s == b'0' for s in slots) \
             and tri == bytes(12)
        return {'byte': byte, 'slots': [s.decode('latin1') if s else None for s in slots],
                'ok': ok, 'base': hex(base)}
    finally:
        k32.CloseHandle(h)


def proc_age_s(pid):
    h = k32.OpenProcess(0x0400, False, pid)
    if not h:
        return None
    ct = wt.FILETIME(); et = wt.FILETIME(); kt = wt.FILETIME(); ut = wt.FILETIME()
    if not k32.GetProcessTimes(h, ctypes.byref(ct), ctypes.byref(et), ctypes.byref(kt), ctypes.byref(ut)):
        k32.CloseHandle(h)
        return None
    k32.CloseHandle(h)
    created = (ct.dwHighDateTime << 32) | ct.dwLowDateTime
    return (time.time() * 10_000_000 + 116444736000000000 - created) / 10_000_000


def pid_reused(prev_age, current_age):
    """同 PID 是否已换成新进程：新实例年龄必须显著变小。

    正常进程年龄只会增长，绝不能把 age 变大当复用（41728 曾因此每 30s 多一条 pin 链）。
    """
    return prev_age is not None and current_age < prev_age - 30


def log(msg):
    print(time.strftime('%H:%M:%S ') + msg, flush=True)


def write_state(**kw):
    kw['ts'] = time.time()
    try:
        tmp = STATE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(kw, f, ensure_ascii=False)
        os.replace(tmp, STATE)
    except Exception:
        pass


pin_proc = None
current_wow = None
last_spawn = 0.0
last_adopt_check = 0.0
last_external_hits = []   # 10s 退避窗口内返回上次实查结果，不能把「未查」当「无 pin」
_last_rotate = 0.0
PIN_ROTATE_S = 840.0   # 已停用：pin 自接力已无缝；保留常量仅为兼容旧引用


def external_pins(pid):
    """→ [pin.exe 的 pid]（别的进程/手动挂的，含本进程 spawn 的）。

    ★必须收养外部 pin：否则 watcher 自己 pin_proc=None 会误判「无 pin」反复
      spawn，两三个 pin 同时盲写（虽幂等但白烧 CPU、日志交错难读）。
    CIM 调用较贵 → 只在「认为 pin 死了」时查，且 10s 退避。
    """
    global last_adopt_check, last_external_hits
    if time.time() - last_adopt_check < 10:
        return list(last_external_hits)
    last_adopt_check = time.time()
    ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
          "Get-CimInstance Win32_Process -Filter \"Name='pin.exe'\" | "
          "ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.CommandLine }")
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                           capture_output=True, timeout=30,
                           creationflags=0x08000000)
        out = (r.stdout or b'').decode('utf-8', 'replace')
    except Exception:
        return list(last_external_hits)
    hits = []
    for line in out.splitlines():
        if '|' not in line:
            continue
        p, cl = line.split('|', 1)
        if p.strip().isdigit() and str(pid) in cl:
            hits.append(int(p))
    last_external_hits = hits
    return hits


def spawn_pin(pid, why=''):
    global pin_proc, last_spawn
    if time.time() - last_spawn < 5:
        log('[watch] respawn backoff (<5s since last) — skip')
        return
    log(f'[watch] spawn pin.exe --any {pid} {why}'.rstrip())
    last_spawn = time.time()  # 成功失败都退避，防持久失败刷屏
    record_birth(pid)        # ★出生台账（启动窗口期覆盖判据的唯一真源）
    # pin.exe 自己写 D:\tdsh\wow\tools\_pin_cs.log，不依赖 stdout 重定向
    # ★有界接力（2026-12-10）：watcher 拉的链限 3 代≈45min。
    #   pin 自带 15min 无缝自接力；旧 watcher 每 840s 又开一条 96 代新链，
    #   导致同 pid 多条 4×HIGHEST 热旋写线程无界累积。watcher 若被批量杀掉，
    #   45min 兜底足够用户发现/恢复，不再造 24h 野链。
    try:
        # ★2026-12-16 修 71427 spawn 断链：pin.exe 自己 OpenProcess(Wow) 一律 err=5
        #   （22:37:54 _pin_cs.log 实证，71346 时代 err=183 成功史不再成立），
        #   裸 --any 拉起的 pin 秒死。改走 launch 同款：python 开句柄 →
        #   DuplicateHandle(可继承) → --handle 传值 + close_fds=False（bInheritHandles
        #   =TRUE，子代同值有效）。OpenProcess 失败时退回裸 --any（赌 OpenProcess 恢复）。
        args = [PIN_EXE, '--any', str(pid), '--gens', '3']
        close_fds = True
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        h = k32.OpenProcess(0x1F0FFF, False, pid)
        if h:
            inh = wt.HANDLE()
            k32.DuplicateHandle.argtypes = [wt.HANDLE, wt.HANDLE, wt.HANDLE,
                                            ctypes.POINTER(wt.HANDLE), wt.DWORD, wt.BOOL, wt.DWORD]
            k32.DuplicateHandle.restype = wt.BOOL
            k32.GetCurrentProcess.restype = wt.HANDLE
            if k32.DuplicateHandle(k32.GetCurrentProcess(), h, k32.GetCurrentProcess(),
                                   ctypes.byref(inh), 0, True, 0x2):
                args += ['--handle', str(inh.value)]
                close_fds = False   # 必须关：否则可继承句柄不进子代表
        pin_proc = subprocess.Popen(args, cwd=HERE, close_fds=close_fds,
                                    creationflags=0x08000000)  # CREATE_NO_WINDOW
    except Exception as e:
        log(f'[watch] spawn FAIL: {e}')


def pin_alive():
    if pin_proc is not None and pin_proc.poll() is None:
        return True
    if pin_proc is None or pin_proc.poll() is not None:
        # 收养外部 pin（手动补挂的、或上一个 watcher 留下的）
        return bool(external_pins(current_wow))
    return False


def rotate_if_needed(pid):
    """已停用（2026-12-10）：pin.cs 到期前自接力已无缝，watcher 再 rotate
    会每条链都继续自接力 → 同 pid 写线程无界累积。保留函数仅为旧引用兼容，
    不再由 tick 调用。"""
    return


def read_last_cvar_load_ts():
    """从客户端 General.log 取最近一次 LoadGameCVars（登录 CVar 生效读）的 epoch 秒。

    ★这是 startup_covered 的首选真证据：客户端自己记录了「本次登录何时读 CVar」。
    读尾部（日志可能很大），解析 "M/D HH:MM:SS.mmm" → 假定当前年份本地时区。
    读不到/解析不出 → None（调用方按「未知」处理，不假绿）。

    ★★2026-12-09 实测坑：General.log 会**长期停更**（本局 00:20:03 后 50min 不写，
    期间 01:06 char select / 01:09 进世界都没落行）→ 不能单靠它判覆盖，
    调用方需配合 read_last_screen_transition_ts() 做回退。
    """
    try:
        with open(CVAR_LOG, 'rb') as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 262144))   # 尾部 256KB 足够
            tail = f.read().decode('utf-8', 'replace')
    except Exception:
        return None
    pos = tail.rfind(CVAR_MARK)
    if pos < 0:
        return None
    line_start = tail.rfind('\n', 0, pos) + 1
    line = tail[line_start:pos]
    # 例: "12/9 00:18:14.183  [N][AccountData] LoadGameCVars request dispatch ..."
    import re
    m = re.search(r'(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2}):(\d{2})', line)
    if not m:
        return None
    mon, day, hh, mm, ss = (int(x) for x in m.groups())
    now = time.localtime()
    try:
        ts = time.mktime((now.tm_year, mon, day, hh, mm, ss, 0, 0, -1))
    except Exception:
        return None
    if ts > time.time() + 120:      # 未来时间 = 跨年残留，弃判
        return None
    return ts


GX_LOG = r'D:\World of Warcraft\_forever_\Logs\gx.log'


def _file_mtime_ts(path):
    """→ 文件 mtime（epoch 秒）；不存在/读不到 → None。"""
    try:
        return os.path.getmtime(path)
    except Exception:
        return None


def read_last_screen_transition_ts():
    """回退证据：gx.log mtime = 渲染器重建点（world→char select 必触发）。

    ★General.log 停更时（见 read_last_cvar_load_ts 坑注），用它判「发生过
    回选人界面的屏幕切换」。局限：它标记的是「回选人」而非「进世界」，
    且图形设置变更也会碰它 —— 所以只能作 OR 回退，不能独立定案。
    """
    return _file_mtime_ts(GX_LOG)


def startup_covered(pid):
    """「最近一次登录 CVar 读」是否在写环覆盖下（真证据=客户端自己的 LoadGameCVars 行）。

    ★2026-12-09 重写：旧实现判「pin 挂载点距进程出生 <=10s」，依据是已被推翻的
      「出生瞬间读走」模型。真模型（本局 General.log 实测）：生效读点=登录/重登时的
      LoadGameCVars（出生后 ~26s，且每次 relog 都会再读一次）。
      判据改为：**写环挂载时间 <= 最近一次 LoadGameCVars 时间** → 该次读发生时
      写环已在写 0 → 客户端读到 0 → 画面反和谐。这才是「画面会不会和谐」的真判据。

    返回：True=已覆盖（画面应反和谐）/ False=未覆盖（需重登）/ None=尚无读点可判。
    """
    b = load_birth()
    rec = b.get(str(pid))
    if rec and rec.get('confirmed'):
        return True            # 用户重登后视觉确认过本局（--confirm 盖章，最高证据）
    age = proc_age_s(pid)
    if age is None:
        return None
    birth_wall = time.time() - age
    read_ts = read_last_cvar_load_ts()
    # 读点必须属于本进程：早于出生的属上一局
    if read_ts is not None and read_ts < birth_wall - 5:
        read_ts = None
    gx_ts = read_last_screen_transition_ts()
    # gx 切换点同样要过滤上一局的残留
    if gx_ts is not None and gx_ts < birth_wall - 5:
        gx_ts = None
    # ★2026-12-10 修 gx mtime 假绿（24244 实锤）：read_ts 存在时**只信 read_ts**。
    #   gx.log mtime 会被进世界/图形变更 touch，与 LoadGameCVars 读点不同权；
    #   旧 max() 让它压过真实读点 → 本局读 23:55:41 早于挂环 23:57:00 却判覆盖。
    #   read_ts 为 None（General.log 停更/读不到）时才允许 gx 作 OR 回退，
    #   且证据只剩 gx 时只回 None（不假绿）——覆盖与否交给用户视觉 --confirm 定案。
    if read_ts is not None:
        newest = read_ts
        gx_only = False
    else:
        newest = gx_ts
        gx_only = gx_ts is not None
    if newest is None:
        return None            # 无任何登录/切换证据 → 不假绿
    if not rec or not rec.get('pin_at'):
        return False           # 已有登录但无写环挂载记账 → 未覆盖（需重登）
    if gx_only:
        return None            # 只有 gx 佐证，不独立定案（防 mtime 假绿）
    return rec['pin_at'] <= newest + 1.0


def load_birth():
    try:
        with open(BIRTH, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def record_birth(pid):
    """每次给 pid 挂 pin 时记一笔；已有记录不覆盖（要的是第一次）。"""
    age = proc_age_s(pid)
    if age is None:
        return
    b = load_birth()
    k = str(pid)
    rec = b.setdefault(k, {'start': round(time.time() - age, 1)})
    if not rec.get('pin_at'):
        rec['pin_at'] = round(time.time(), 1)
        # 只留最近 8 条，防文件无限增长
        if len(b) > 8:
            for old in sorted(b, key=lambda x: b[x].get('start', 0))[:-8]:
                b.pop(old, None)
        try:
            with open(BIRTH + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(b, f, ensure_ascii=False, indent=1)
            os.replace(BIRTH + '.tmp', BIRTH)
        except Exception:
            pass


def tick(pid, allow_old):
    """每拍：真值落盘 + pin 存活补给。"""
    global current_wow
    current_wow = pid
    age = proc_age_s(pid)
    if age is None:
        write_state(pid=pid, phase='gone', pin_ok=False, ok=False)
        return False
    truth = uncensor_truth(pid)
    cov = startup_covered(pid)
    pin_ok_now = pin_alive()
    ok = bool(truth and truth['ok'])
    write_state(pid=pid, age=round(age, 1), phase='running',
                pin_ok=pin_ok_now, ok=ok,
                byte=(truth or {}).get('byte'), slots=(truth or {}).get('slots'),
                base=(truth or {}).get('base'),
                startup_covered=cov,
                # ★画面判据：字节 0 + 登录读已覆盖 + 写环此刻活着。
                #   三者缺一都可能是和谐画面（写环死时 relog 的读会漏 → 假绿风险）。
                screen_ok=bool(ok and cov and pin_ok_now),
                allow_old=allow_old)
    if cov is False and ok and not getattr(tick, '_warned', False):
        tick._warned = True
        log('[watch] ⚠ 最近一次登录的 CVar 读未被写环覆盖 → 画面仍和谐，需重登才恢复'
            '（现在起的写环会覆盖下一次重登的 LoadGameCVars）')
    elif cov is True and getattr(tick, '_warned', False):
        tick._warned = False
        log('[watch] ✓ 写环已覆盖最近一次登录 CVar 读（LoadGameCVars 在挂载之后发生）')
    if not pin_ok_now:
        spawn_pin(pid, why='(respawn: pin 窗口到期/退出)')
    # 不再 rotate_if_needed：pin 自接力负责无缝换岗，watcher 只在无 pin 时补一条。
    return True


def persistent(pid):
    log(f'[watch] attach persistent pid={pid}（重登的 LoadGameCVars 由写环覆盖）')
    age = proc_age_s(pid)
    if age is not None and age < 12:
        log(f'[watch] pid={pid} age={age:.1f}s <12s（出生崩溃区）→ 立即挂，pin.cs 自闸等到 12s 才开写')
    cov = startup_covered(pid)
    log(f'[watch] 最近登录 CVar 读覆盖={cov}'
        + ('' if cov else ' → 本局画面需重登才恢复（写环现在起会覆盖下一次重登）'))
    while True:
        if not tick(pid, allow_old=True):
            log(f'[watch] pid={pid} 已退出 — attach 结束')
            return 0
        time.sleep(1.0)


def main():
    global current_wow
    if len(sys.argv) > 2 and sys.argv[1] == '--attach':
        return persistent(int(sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == '--pid':
        spawn_pin(int(sys.argv[2]))
        return 0
    if len(sys.argv) > 1 and sys.argv[1] == '--confirm':
        # 用户重登+视觉确认后盖章：本局画面已恢复，prod_status 销红。
        pid = int(sys.argv[2]) if len(sys.argv) > 2 else (find_wow_pids() or [0])[0]
        b = load_birth()
        rec = b.setdefault(str(pid), {})
        rec['confirmed'] = round(time.time(), 1)
        try:
            with open(BIRTH + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(b, f, ensure_ascii=False, indent=1)
            os.replace(BIRTH + '.tmp', BIRTH)
            log(f'[watch] --confirm pid={pid} 已盖章（本局视觉确认）')
            return 0
        except Exception as e:
            log(f'[watch] --confirm 失败: {e}')
            return 1
    # 单实例：命名互斥量查重，已有人守就自杀（防 relaunch 积累 N 个 watcher）
    k32.CreateMutexW.restype = wt.HANDLE
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, ctypes.c_wchar_p]
    _mutex = k32.CreateMutexW(None, False, 'Local\\WowUncensorWatcher')
    if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        log('[watch] another watcher already running — exit')
        return 0
    log(f'[watch] waiting for Wow.exe (发现即挂；pin.cs 12s 自闸避开出生崩溃区) ...')
    handled = {}
    while True:
        alive = set()
        for pid in find_wow_pids():
            alive.add(pid)
            prev = handled.get(pid)
            age = proc_age_s(pid)
            if age is None:
                continue
            # ★pid 复用判据（2026-12-10 修正，41728 实锤）：真复用=新进程**更年轻**，
            #   条件必须是 age < prev - 30。旧条件 age > prev + 30 把正常变老也当复用，
            #   同一 pid 每 ~30s 被误判一次 → handled pop + 无条件重挂 --gens 3 自接力链，
            #   写线程指数级累积。重挂路径也改为先 pin_alive() 收养，不再无条件 spawn。
            if pid_reused(prev, age):
                handled.pop(pid, None)
                prev = None
            if prev is not None:
                continue
            # ★发现即挂（12-09 修 blocker）：不在 watcher 侧重复设年龄闸。
            #   若在这里等 age>=12s，新进程首次被看到时（age~3s）会走
            #   handled[pid]=3 → 之后每拍被 prev 挡住，直到 33s 才被「pid 复用」
            #   分支放行 → 错过 ~26s 的首次 LoadGameCVars → 每次冷启动都得重登。
            #   崩溃区防护由 pin.cs MIN_AGE_S=12 自闸承担（挂早了它自己等）。
            handled[pid] = age
            current_wow = pid
            if pin_alive():
                log(f'[watch] pid={pid} 已有健康 pin 链 → 收养，不重复挂')
            else:
                log(f'[watch] pid={pid} age={age:.1f}s → 挂写环（pin 自闸 {12}s 后开写）')
                spawn_pin(pid)
        for dead in [p for p in handled if p not in alive]:
            del handled[dead]
        # pin 存活监视：pin 死且 Wow 还活着 → 立即 respawn（pin 设计寿命 15min，
        # relog 后登录重设需要 writer 在守）
        if current_wow and current_wow in alive:
            if not pin_alive():
                log('[watch] pin dead but Wow alive — respawn')
                spawn_pin(current_wow)
            tick(current_wow, allow_old=False)
        else:
            write_state(phase='no_wow', pin_ok=pin_alive(), ok=False)
        time.sleep(1.0)


if __name__ == '__main__':
    sys.exit(main() or 0)
