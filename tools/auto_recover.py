# -*- coding: utf-8 -*-
# auto_recover.py - 不在场调试 watchdog：游戏死亡/掉线 → 自动恢复链
#   杀残留 → relaunch_game.py（-launcherlogin 免战网直拉）→ _drive_login.py 盲驱
#   → rm stale state → arm → 注入 call_target → strlen 复验 → 回监控
#
# 用法: python auto_recover.py [监控间隔秒=30]
# 前台运行（不做计划任务/服务）；Ctrl+C 停止。tap 产线状态由本脚本维护：
#   - 游戏死亡时 state 直接 rm（勿 disarm——会把旧地址写进新进程）
#   - 在世界上绝不发 Enter（会开聊天框）
import json, os, subprocess, sys, time, ctypes, ctypes.wintypes as wt

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
INTERVAL = int(sys.argv[1]) if len(sys.argv) > 1 else 30
STATE = os.path.join(TOOLS, 'flash_tap_state.json')
LOG = os.path.join(TOOLS, 'auto_recover.log')

u32 = ctypes.WinDLL('user32')

def log(msg):
    line = f'[{time.strftime("%m-%d %H:%M:%S")}] {msg}'
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

def _enum_pys():
    """★2026-11-30 体检 §2.8：原每 30s 起一个 powershell（累计 CPU 3.8%），废。
    ctypes Toolhelp 直接枚举，返回 {pid: exe_name}（只含 python.exe / Wow.exe 调用方自筛）。"""
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k32 = ctypes.WinDLL('kernel32')
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    out = {}
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        out[pe.th32ProcessID] = pe.szExeFile.decode(errors='ignore').lower()
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def wow_pids():
    return [p for p, exe in _enum_pys().items() if exe == 'wow.exe']


def _alive(pid, want_exe='python.exe'):
    """pid 活着且进程名匹配（防 pid 复用误判）"""
    if not pid:
        return False
    return _enum_pys().get(int(pid)) == want_exe


# ★2026-11-30 看护补盲区（体检 §2.8）：reader/keeper 挂了无人拉起。
# 口径：pid 文件（reader.pid/keeper.pid）存在但进程死 → 重拉；文件不存在 →
# 首启也拉（reader/keeper 起来后自己写 pid 文件）。每组件 60s 防抖。
_helpers = {'reader': {'pid_file': os.path.join(TOOLS, 'reader.pid'),
                       'args': [sys.executable, '-u', os.path.join(TOOLS, 'aura_reader_v12.py')],
                       'last': 0.0},
            'keeper': {'pid_file': os.path.join(TOOLS, 'keeper.pid'),
                       'args': [sys.executable, '-u', os.path.join(TOOLS, 'buff_keeper.py'), '1e18'],
                       'last': 0.0},
            # ★2026-11-30：BuffProbe 真值通道看护（同口径 pid 文件+防抖）
            'probe': {'pid_file': os.path.join(TOOLS, 'buffprobe.pid'),
                      'args': [sys.executable, '-u', os.path.join(TOOLS, 'buffprobe_live.py'), '1e18'],
                      'last': 0.0}}


def _ensure_helpers(now):
    for name, cfg in _helpers.items():
        try:
            pid = 0
            if os.path.exists(cfg['pid_file']):
                with open(cfg['pid_file']) as f:
                    pid = int((f.read() or '0').strip() or 0)
            if _alive(pid):
                continue
            if now - cfg['last'] < 60:      # 防抖：拉起失败不轰炸
                continue
            cfg['last'] = now
            flags = 0x08000000  # CREATE_NO_WINDOW
            # ★2026-11-30：stdout/stderr 重定向到文件（原 DEVNULL 吐掉现场——
            # 43840 静默死亡无 traceback 无法尸检）
            out = open(os.path.join(TOOLS, f'{name}_stdout.log'), 'ab')
            subprocess.Popen(cfg['args'], cwd=TOOLS, creationflags=flags,
                             stdout=out, stderr=subprocess.STDOUT)
            label = '缺' if not pid else f'{pid}死'
            log(f'[watchdog] {name} 不在（pid_file={label}）→ 已重拉')
        except Exception as e:
            log(f'[!] {name} 看护异常: {e!r}')

def find_L_in(pid):
    """flash_tap 头部环境：返回 (ns, L) 或 (None, None)"""
    src = open(os.path.join(TOOLS, 'flash_tap.py'), encoding='utf-8').read()
    head = src.split('L = find_L()')[0]
    ns = {'__name__': 'ftx', '__file__': os.path.join(TOOLS, 'flash_tap.py')}
    try:
        old_argv = sys.argv
        sys.argv = ['flash_tap.py', str(pid)]  # 头部第 47 行 exec 时即读 argv[1]
        try:
            exec(head, ns)
            L = ns['find_L']()
        finally:
            sys.argv = old_argv
        return ns, L
    except SystemExit:
        return None, None
    except Exception as e:
        log(f'[!] find_L 异常: {e!r}')
        return None, None

def in_world(pid):
    """进世界判据：L 可寻址 + 主 VM 全局表有 CastSpellByID（选人/登录界面=glue VM 无）"""
    ns, L = find_L_in(pid)
    if not ns or not L:
        return False, None, None
    try:
        ns['L'] = L  # walk_gt_all 读模块级 L（同 _drive_login.py 的做法）
        cast = ns['walk_gt_all'](b'CastSpellByID')
        return len(cast) > 0, ns, L
    except Exception as e:
        log(f'[!] walk 异常: {e!r}')
        return False, ns, L

def relaunch():
    r = subprocess.run([sys.executable, os.path.join(TOOLS, 'relaunch_game.py')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=480, cwd=TOOLS)
    out = (r.stdout or '') + (r.stderr or '')
    for ln in out.strip().splitlines():
        log('  relaunch| ' + ln)
    pid = None
    for ln in out.splitlines():
        if 'game loaded pid=' in ln:
            pid = int(ln.split('pid=')[1].split()[0])
    return pid

def drive_login(pid):
    r = subprocess.run([sys.executable, os.path.join(TOOLS, '_drive_login.py'),
                        str(pid), '480'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=540, cwd=TOOLS)
    out = (r.stdout or '') + (r.stderr or '')
    for ln in out.strip().splitlines():
        log('  drive| ' + ln)
    return r.returncode == 0

def arm_and_verify(pid):
    """rm stale state → arm → 注入 call_target → strlen 零副作用复验"""
    if os.path.exists(STATE):
        os.remove(STATE)  # 旧进程地址已失效，直接 rm（HANDOFF 铁律：勿 disarm）
        log('  已 rm stale state')
    r = subprocess.run([sys.executable, os.path.join(TOOLS, 'flash_tap.py'),
                        str(pid), 'arm'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, cwd=TOOLS)
    for ln in (r.stdout or '').strip().splitlines():
        log('  arm| ' + ln)
    if r.returncode != 0 or not os.path.exists(STATE):
        log('[!] arm 失败')
        return False
    # precheck 拿 strlen 白名单 closure（输出格式：'strlen:' 行后跟 'clo=… → OK' 行）
    r = subprocess.run([sys.executable, os.path.join(TOOLS, 'wowtap_precheck.py'),
                        str(pid), 'strlen'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180, cwd=TOOLS)
    clo, cur = None, None
    for ln in (r.stdout or '').splitlines():
        s = ln.strip()
        if s.endswith(':') and not s.startswith('→'):
            cur = s[:-1]
        elif 'clo=' in ln and '→ OK' in ln and cur == 'strlen':
            clo = int(ln.split('clo=')[1].split()[0], 16)
            break
    if not clo:
        log('[!] precheck 未给出 strlen OK 闭包')
        return False
    st = json.load(open(STATE))
    st['call_target'] = clo
    json.dump(st, open(STATE, 'w'), indent=1)
    r = subprocess.run([sys.executable, os.path.join(TOOLS, 'flash_tap.py'),
                        str(pid), 'call', '--keep'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180, cwd=TOOLS)
    out = (r.stdout or '')
    for ln in out.strip().splitlines():
        log('  call| ' + ln)
    ok = 'stage=0x21' in out and 'errcode=0x0' in out
    log(('[+] strlen 复验通过' if ok else '[!] strlen 复验未达标') + f'（closure={clo:#x}）')
    return ok

def recover():
    log('=== 恢复链启动 ===')
    pid = relaunch()
    if not pid:
        log('[!] relaunch 未产出 pid，下轮重试')
        return False
    log(f'[+] 新 pid={pid}')
    if not drive_login(pid):
        log('[!] 盲驱未进世界，下轮重试')
        return False
    ok, _, _ = in_world(pid)
    if not ok:
        log('[!] 盲驱报成功但 CastSpellByID 缺失，下轮重试')
        return False
    if not arm_and_verify(pid):
        log('[!] arm/复验失败（游戏在世界上，tap 未挂，下轮重试 arm）')
        return False
    log('=== 恢复链完成，回监控 ===')
    return True

log(f'watchdog 启动 间隔={INTERVAL}s pid=自身{os.getpid()}')
consec_fail = 0
while True:
    try:
        pids = wow_pids()
        if not pids:
            log('游戏进程消失')
            consec_fail += 1
            if consec_fail >= 2:  # 迟滞：连续两轮确认再动，防 ps 瞬时抖动
                recover()
                consec_fail = 0
        else:
            consec_fail = 0
            pid = pids[0]
            ok, _, _ = in_world(pid)
            if not ok:
                log(f'pid={pid} 不在世界（登录/选人/加载中）→ 盲驱')
                drive_login(pid)
            else:
                if not os.path.exists(STATE):
                    log(f'pid={pid} 在世界但 tap 未挂 → arm+复验')
                    arm_and_verify(pid)
                # 在世界 + tap 已挂 = 一切正常，静默；顺手看护 reader/keeper
                _ensure_helpers(time.time())
    except Exception as e:
        log(f'[!] watchdog 异常: {e!r}')
    time.sleep(INTERVAL)
