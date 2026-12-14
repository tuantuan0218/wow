# -*- coding: utf-8 -*-
"""确定性反和谐启动：Wow 主线程挂起创建 → pin 写环先启动 → 恢复主线程。

消除「watcher/pin 发现进程时已经越过 ~759ms 首读」竞速。
用法：先完全退出 Wow，再运行 python -X utf8 tools/launch_uncensor_suspended.py
"""
import ctypes as C, ctypes.wintypes as W, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
PIN = os.path.join(HERE, 'pin.exe')
LOG = os.path.join(HERE, '_pin_cs.log')
WORKDIR = os.path.dirname(EXE)
CREATE_SUSPENDED = 0x00000004
CREATE_UNICODE_ENVIRONMENT = 0x00000400

k = C.WinDLL('kernel32', use_last_error=True)
u = C.WinDLL('user32')

class STARTUPINFO(C.Structure):
    _fields_ = [('cb', W.DWORD), ('reserved', W.LPWSTR), ('desktop', W.LPWSTR),
                ('title', W.LPWSTR), ('x', W.DWORD), ('y', W.DWORD),
                ('xsize', W.DWORD), ('ysize', W.DWORD), ('xchars', W.DWORD),
                ('ychars', W.DWORD), ('fill', W.DWORD), ('flags', W.DWORD),
                ('show', W.WORD), ('reserved2', W.WORD), ('reserved3', C.c_void_p),
                ('stdin', W.HANDLE), ('stdout', W.HANDLE), ('stderr', W.HANDLE)]

class PROCESS_INFORMATION(C.Structure):
    _fields_ = [('process', W.HANDLE), ('thread', W.HANDLE),
                ('pid', W.DWORD), ('tid', W.DWORD)]

k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p,
                             W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR,
                             C.POINTER(STARTUPINFO), C.POINTER(PROCESS_INFORMATION)]
k.CreateProcessW.restype = W.BOOL
k.ResumeThread.argtypes = [W.HANDLE]
k.ResumeThread.restype = W.DWORD
k.TerminateProcess.argtypes = [W.HANDLE, W.UINT]
k.CloseHandle.argtypes = [W.HANDLE]
k.GetCurrentProcess.restype = W.HANDLE
k.DuplicateHandle.argtypes = [W.HANDLE, W.HANDLE, W.HANDLE, C.POINTER(W.HANDLE), W.DWORD, W.BOOL, W.DWORD]
k.DuplicateHandle.restype = W.BOOL


def log(s):
    from datetime import datetime
    print(datetime.now().strftime('%H:%M:%S.%f')[:-3] + ' ' + s, flush=True)


def click_button(dlg, label):
    found = []
    CB = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        cls = C.create_unicode_buffer(64)
        u.GetClassNameW(h, cls, 64)
        if cls.value == 'Button':
            n = u.GetWindowTextLengthW(h)
            text = C.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, text, n + 1)
            if text.value == label:
                found.append(h)
        return True
    u.EnumChildWindows(dlg, CB(cb), 0)
    if found:
        u.SendMessageW(found[0], 0x00F5, 0, 0)  # BM_CLICK
        return True
    return False


def dismiss_intel(pid):
    hits = []
    CB = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        p = W.DWORD()
        u.GetWindowThreadProcessId(h, C.byref(p))
        if p.value != pid or not u.IsWindowVisible(h):
            return True
        r = W.RECT(); u.GetWindowRect(h, C.byref(r))
        if 0 < r.right-r.left < 500 and 0 < r.bottom-r.top < 500:
            hits.append(h)
        return True
    u.EnumWindows(CB(cb), 0)
    clicked = False
    for h in hits:
        clicked = click_button(h, '确定') or clicked
    return clicked


def main():
    # 防重复实例：调用方负责退出旧 Wow；这里 fail-closed，不抢杀。
    sys.path.insert(0, HERE)
    import uncensor_watch as uw
    old = uw.find_wow_pids()
    if old:
        log(f'[FAIL] Wow 已在运行 pids={old}；请先完全退出再启动')
        return 2

    log_offset = os.path.getsize(LOG) if os.path.exists(LOG) else 0
    si = STARTUPINFO(); si.cb = C.sizeof(si)
    pi = PROCESS_INFORMATION()
    cmd = C.create_unicode_buffer(f'"{EXE}" -launcherlogin -uid wowf')
    log('[create] Wow.exe CREATE_SUSPENDED（主线程尚未执行任何客户端代码）')
    ok = k.CreateProcessW(EXE, cmd, None, None, False,
                          CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT,
                          None, WORKDIR, C.byref(si), C.byref(pi))
    if not ok:
        log(f'[FAIL] CreateProcessW err={C.get_last_error()}')
        return 1
    pid = pi.pid
    log(f'[create] suspended pid={pid} tid={pi.tid}')
    # 可继承复制 pi.process（全权限）传给 pin：本机对 .NET pin 进程的 OpenProcess 被
    # 外部一律拒绝（err=5，2026-12-13 实测：同 token Python 全掩码可开、旧版/改名
    # pin 同被拒）。pin 从此不再自己 OpenProcess。
    inh = W.HANDLE()
    cur = k.GetCurrentProcess()
    if not k.DuplicateHandle(cur, pi.process, cur, C.byref(inh), 0, True, 0x2):  # DUPLICATE_SAME_ACCESS
        log(f'[FAIL] DuplicateHandle err={C.get_last_error()}')
        k.TerminateProcess(pi.process, 1)
        k.CloseHandle(pi.thread)
        k.CloseHandle(pi.process)
        return 1
    log(f'[handle] inheritable dup=0x{inh.value:x}')
    pin = None
    resumed = False
    try:
        pin = subprocess.Popen([PIN, '--any', str(pid), '--gens', '96', '--hot', '60',
                                '--handle', str(inh.value)],
                               cwd=HERE, creationflags=0x08000000, close_fds=False)
        deadline = time.time() + 10
        ready = False
        while time.time() < deadline:
            if pin.poll() is not None:
                break
            try:
                with open(LOG, 'rb') as f:
                    f.seek(log_offset)
                    text = f.read().decode('utf-8', 'replace')
                # 只认 pin 校验 pid 后落的 HANDLE READY 行（非零继承句柄）；
                # OpenProcess 行/失败行（-> 0x0 err=5）不作为 ready 依据。
                m = re.search(rf'\[pin\] HANDLE READY pid={pid} handle=0x([0-9a-fA-F]+) source=inherited', text)
                if m and int(m.group(1), 16) != 0:
                    ready = True
                    break
            except OSError:
                pass
            time.sleep(0.01)
        if not ready:
            log(f'[FAIL] pin 未在 10s 内抢到句柄（pin exit={pin.poll()}），不恢复游戏')
            return 3
        log(f'[pin] HANDLE READY before resume, pin_pid={pin.pid}')
        # ★2026-12-14 补 birth 台账：startup_covered()/watcher 依赖 birth.json 的
        #   pin_at 判「最近登录读是否被覆盖」；此前只有 watcher 路径的 spawn_pin 记账，
        #   launch 直启从不记 → 每局必报假警报「覆盖=False 需重登」（42192 视觉通过
        #   那局同样被误报），历次排查被它带偏。
        uw.record_birth(pid)
        # 恢复前留 20ms 让 pin 主线程进入基址轮询；游戏主线程仍 suspended。
        time.sleep(0.02)
        n = k.ResumeThread(pi.thread)
        if n == 0xFFFFFFFF:
            log(f'[FAIL] ResumeThread err={C.get_last_error()}')
            return 4
        resumed = True
        log('[resume] Wow 主线程已恢复（pin 会在基址轮询成功后立即写，早于 759ms）')

        # 恢复后等 svc 对象初始化并核对完整写集；同时处理 Intel 提示窗。
        deadline = time.time() + 30
        truth = None
        clicked = False
        while time.time() < deadline:
            if pin.poll() is not None:
                log(f'[FAIL] pin 提前退出 code={pin.returncode}')
                return 5
            if not clicked and dismiss_intel(pid):
                clicked = True
                log('[ui] Intel 提示窗已关闭')
            truth = uw.uncensor_truth(pid)
            if truth and truth.get('ok'):
                break
            time.sleep(0.1)
        log(f'[verify] truth={truth}')
        if not (truth and truth.get('ok')):
            log('[FAIL] 恢复后 30s 内未读到完整反和谐写集')
            return 6
        log('[verify] byte=0 + slots=0 + triple=0；恢复后写集验证通过')
        # 再观察 10s：游戏和 pin 都必须存活，写入计数应持续推进。
        time.sleep(10)
        alive = uw.proc_age_s(pid) is not None
        pin_alive = pin.poll() is None
        log(f'[verify] +10s Wow_alive={alive} pin_alive={pin_alive}')
        if not alive or not pin_alive:
            return 7
        try:
            p = subprocess.run(['powershell', '-NoProfile', '-Command',
                                f"(Get-Process -Id {pid}).PriorityClass='High'"],
                               capture_output=True, timeout=10)
            log(f'[ui] priority High exit={p.returncode}')
        except Exception as e:
            log(f'[warn] priority set failed: {e}')
        log('[OK] 确定性启动完成；请进游戏做模型视觉验收')
        return 0
    finally:
        if not resumed:
            try:
                if pin and pin.poll() is None:
                    pin.terminate()
            finally:
                k.TerminateProcess(pi.process, 1)
        k.CloseHandle(pi.thread)
        k.CloseHandle(pi.process)


if __name__ == '__main__':
    sys.exit(main())
