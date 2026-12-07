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
# 用法：
#   python uncensor_watch.py            # 等新进程（年龄<=AGE_MAX_S），发现即挂写环
#   python uncensor_watch.py --pid 1234 # 直接盯指定 pid（调试/补救）
import ctypes, ctypes.wintypes as wt, subprocess, sys, time, os

HERE = os.path.dirname(os.path.abspath(__file__))
PIN_EXE = os.path.join(HERE, 'pin.exe')
AGE_MAX_S = 5

k32 = ctypes.WinDLL('kernel32')

class PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('pid', wt.DWORD),
                ('defHeap', ctypes.c_void_p), ('modID', wt.DWORD), ('cntThreads', wt.DWORD),
                ('ppid', wt.DWORD), ('priClass', ctypes.c_long), ('flags', wt.DWORD),
                ('exe', ctypes.c_wchar * 260)]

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

def spawn_pin(pid):
    global pin_proc, last_spawn
    if time.time() - last_spawn < 5:
        log('[watch] respawn backoff (<5s since last) — skip')
        return
    log(f'[watch] spawn pin.exe --any {pid}')
    last_spawn = time.time()  # 成功失败都退避，防持久失败刷屏
    # pin.exe 自己写 D:\tdsh\wow\tools\_pin_cs.log，不依赖 stdout 重定向
    try:
        pin_proc = subprocess.Popen([PIN_EXE, '--any', str(pid)], cwd=HERE,
                         creationflags=0x08000000)  # CREATE_NO_WINDOW
    except Exception as e:
        log(f'[watch] spawn FAIL: {e}')

pin_proc = None
current_wow = None
last_spawn = 0.0

if __name__ == '__main__':
    forced = None
    if len(sys.argv) > 2 and sys.argv[1] == '--pid':
        forced = int(sys.argv[2])
    if forced:
        spawn_pin(forced)
        sys.exit(0)
    # 单实例：命名互斥量查重，已有人守就自杀（防 relaunch 积累 N 个 watcher）
    k32.CreateMutexW.restype = wt.HANDLE
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, ctypes.c_wchar_p]
    _mutex = k32.CreateMutexW(None, False, 'Local\\WowUncensorWatcher')
    if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        log('[watch] another watcher already running — exit')
        sys.exit(0)
    log(f'[watch] waiting for new Wow.exe (age<={AGE_MAX_S}s) ...')
    # handled 记 (pid, 创建时间)：防 pid 复用误跳过
    handled = {}
    while True:
        alive = set()
        for pid in find_wow_pids():
            alive.add(pid)
            if pid in handled and handled[pid] is not None:
                continue
            age = proc_age_s(pid)
            if age is None:
                continue
            if pid in handled and handled[pid] is not None and age > handled[pid] + 30:
                pass  # pid 复用：同 pid 但年龄变大了，当新进程处理（下面重置）
            prev = handled.get(pid)
            if prev is not None and age > prev + 30:
                handled.pop(pid)  # pid 被复用
                continue
            if age <= AGE_MAX_S:
                handled[pid] = age
                current_wow = pid
                spawn_pin(pid)
            else:
                log(f'[watch] pid={pid} age={age:.1f}s (too old — 登录后再挂会缺材质，跳过)')
                handled[pid] = age
        # 清掉已死 pid，允许 pid 复用时重新处理
        for dead in [p for p in handled if p not in alive]:
            del handled[dead]
        # pin 存活监视：pin 死且 Wow 还活着 → 立即 respawn（pin 设计寿命 15min，
        # relog 后登录重设需要 writer 在守）
        if current_wow and current_wow in alive:
            if pin_proc is None or pin_proc.poll() is not None:
                log('[watch] pin dead but Wow alive — respawn')
                spawn_pin(current_wow)
        time.sleep(0.1)
