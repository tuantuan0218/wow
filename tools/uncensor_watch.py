# -*- coding: utf-8 -*-
# uncensor_watch.py - 反和谐自动挂载器（Python 发现 + C# pin.exe 写环）
#
# 为什么混合：.NET Process.GetProcessesByName 本机挂死过；C# Toolhelp32 枚举偶发残缺。
#   Python 的 Toolhelp32 枚举实测稳定（242 条全量），负责"秒级发现新 Wow.exe"，
#   发现后立刻 spawn pin.exe --any <pid>；C# 只负责高优先级盲写环（~2.5µs/次）。
#
# 背景（CNWoW_Patcher README）：国服客户端启动时按区域把 overrideArchive 默认值强设 1，
#   并在 1-2µs 内读走固定 → Config.wtf 里写 0 架构上无效，必须内存高频覆写。
#   无限服 _forever_ 1.60.1.71309 偏移（ini + 活体验证 sha256 一致）：
#     uncensor_rva=0x84A3608  svc_rva=0x84A3550  sig_rva=0x30E9B3  svc_value_off=0x120
#
# ★2026-12-08 22:2x 修「又掉了」根因（progress 记录）：
#   21:12:25 游戏 21968 启动时**没有任何 watcher/pin 在跑**（上一轮 pin 挂的是已死的
#   21616，15min 窗口 21:18 就到期）→ 启动窗口期无人覆写，客户端读走 1 → 画面和谐。
#   事后字节已回 0 也无法补救（客户端在启动 1-2µs 内已读走）→ 必须重登才重读。
#   两处结构性补丁：
#     ① --attach <pid>：对**已在运行**的进程常驻守护（pin 15min 窗口到期自动重挂），
#        让「用户随时重登」都有写环在守，不再赌启动那 5 秒被逮到。
#     ② uncensor_state.json：每拍落盘真值（byte+4 槽位），prod_status 才可能报红——
#        此前 pin 死掉全靠用户肉眼发现「又掉了」。
#
# 用法：
#   python uncensor_watch.py              # 等新进程（年龄<=AGE_MAX_S），发现即挂写环
#   python uncensor_watch.py --attach PID # 常驻守护已有进程（重登场景；pin 死即重挂）
#   python uncensor_watch.py --pid PID    # 一次性 spawn pin 后退出（旧行为，调试用）
import ctypes, ctypes.wintypes as wt, json, os, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PIN_EXE = os.path.join(HERE, 'pin.exe')
STATE = os.path.join(HERE, 'uncensor_state.json')
BIRTH = os.path.join(HERE, 'uncensor_birth.json')
AGE_MAX_S = 5
UNCENSOR_RVA = 0x84A3608
SVC_RVA = 0x84A3550
SLOTS = (0x08, 0x50, 0x118, 0x160)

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
        byte = v[0] if v else None
        ok = (byte == 0) and bool(slots) and all(s == b'0' for s in slots)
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
_last_rotate = 0.0
PIN_ROTATE_S = 840.0   # pin 寿命 900s → 840s 时预 spawn，重叠 60s


def external_pins(pid):
    """→ [pin.exe 的 pid]（别的进程/手动挂的，含本进程 spawn 的）。

    ★必须收养外部 pin：否则 watcher 自己 pin_proc=None 会误判「无 pin」反复
      spawn，两三个 pin 同时盲写（虽幂等但白烧 CPU、日志交错难读）。
    CIM 调用较贵 → 只在「认为 pin 死了」时查，且 10s 退避。
    """
    global last_adopt_check
    if time.time() - last_adopt_check < 10:
        return []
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
        return []
    hits = []
    for line in out.splitlines():
        if '|' not in line:
            continue
        p, cl = line.split('|', 1)
        if p.strip().isdigit() and str(pid) in cl:
            hits.append(int(p))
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
    try:
        pin_proc = subprocess.Popen([PIN_EXE, '--any', str(pid)], cwd=HERE,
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
    """pin 窗口 15min，到期再 spawn 中间有 ~1s 空窗。

    用户在那一秒重登就白重登一次（重设被漏掉）→ 提前 60s 预 spawn 下一个：
    两个 pin 同时盲写同一字节是幂等的（都是写 0），无副作用，只多一个核的写入。
    """
    global _last_rotate, last_spawn
    if not last_spawn or time.time() - last_spawn < PIN_ROTATE_S:
        return
    if time.time() - _last_rotate < PIN_ROTATE_S:
        return
    _last_rotate = time.time()
    log('[watch] pin 窗口将到期 → 预 spawn 下一个（重叠覆盖，不留空窗）')
    last_spawn = 0.0  # 绕过 5s backoff
    spawn_pin(pid, why='(rotate 预防空窗)')
    record_birth(pid)


def startup_covered(pid):
    """启动窗口期是否有 pin 在写（真证据=出生台账，不是日志文本）。

    ★为何重要：overrideArchive 默认值在启动 1-2µs 内就被客户端读走并固化。
      事后把内存字节写回 0 只对**下一次读**生效 → 首局画面要重登才恢复。
      本函数判「首局是否被守」，别让 prod_status 绿灯掩盖「画面仍和谐」。

    ★2026-12-08 23:0x 重写：原来靠 _pin_cs.log 行首 HH:MM:SS 拼接当天零点，
      跨零点/日志轮转/pid 复用时算出负数 → 误判 False → prod_status 永久假红。
      现在改为 watcher 自己落 uncensor_birth.json（每次 spawn pin 时记一笔），
      时间戳全是 epoch 秒，无日期歧义。
    """
    age = proc_age_s(pid)
    if age is None:
        return None
    start_wall = time.time() - age
    b = load_birth()
    rec = b.get(str(pid))
    if not rec:
        return None            # 无从得知（watcher 本轮之前就已在跑）
    if rec.get('confirmed'):
        return True            # 用户重登后视觉确认过本局（--confirm 盖章）
    first = rec.get('pin_at')
    if not first:
        return False
    return (first - start_wall) <= 10.0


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
    ok = bool(truth and truth['ok'])
    write_state(pid=pid, age=round(age, 1), phase='running',
                pin_ok=pin_alive(), ok=ok,
                byte=(truth or {}).get('byte'), slots=(truth or {}).get('slots'),
                base=(truth or {}).get('base'),
                startup_covered=cov,
                # ★画面判据：字节 0 + 启动窗口期有人守。cov=False → 内存是 0 但画面仍和谐
                screen_ok=bool(ok and cov),
                allow_old=allow_old)
    if cov is False and ok and not getattr(tick, '_warned', False):
        tick._warned = True
        log('[watch] ⚠ 本局启动窗口期无人守 → 内存已 0 但画面仍和谐，需重登才恢复'
            '（登录/重登时的重设由现在起的写环覆盖）')
    if not pin_alive():
        spawn_pin(pid, why='(respawn: pin 窗口到期/退出)')
    rotate_if_needed(pid)
    return True


def persistent(pid):
    log(f'[watch] attach persistent pid={pid}（重登时的登录重设也由写环覆盖）')
    cov = startup_covered(pid)
    log(f'[watch] 启动窗口期覆盖={cov}'
        + ('' if cov else ' → 本局画面需重登才恢复（内存已/将被写成 0）'))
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
    log(f'[watch] waiting for new Wow.exe (age<={AGE_MAX_S}s) ...')
    handled = {}
    while True:
        alive = set()
        for pid in find_wow_pids():
            alive.add(pid)
            prev = handled.get(pid)
            age = proc_age_s(pid)
            if age is None:
                continue
            if prev is not None and age > prev + 30:
                # pid 复用：同 pid 但年龄变大了，当新进程处理
                handled.pop(pid, None)
                continue
            if prev is not None:
                continue
            if age <= AGE_MAX_S:
                handled[pid] = age
                current_wow = pid
                spawn_pin(pid)
            else:
                log(f'[watch] pid={pid} age={age:.1f}s (too old — 登录后再挂会缺材质，跳过)')
                handled[pid] = age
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
