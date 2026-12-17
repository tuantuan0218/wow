# -*- coding: utf-8 -*-
# launch_game_safe.py — 安全拉起 Wow.exe（relaunch_game.py 的替代品，2026-12-08）
#
# 为什么有这个文件（用户令「老脚本直接删除」）：
#   旧 relaunch_game.py 第 60-62 行会自动 spawn uncensor_watch.py——
#   watcher 的 AGE_MAX_S=5（游戏出生 0.7s 内挂 pin）→ 客户端 6 秒内必崩
#   （12-08 21:03 与 12-07 22:19 两次崩溃栈偏移完全一致 0x3904046，确定性）。
#   老脚本已 git rm（备份 .longtask/backups/relaunch_game.py.deleted-*）。
#
# 本版差异（与老脚本逐段对照）：
#   ① 不 spawn uncensor_watch —— 老脚本第 62 行 spawn 的就是它（出生 0.7s
#      挂 pin = 崩溃元凶）。替代：到【选人界面】后手动 pin.exe --any <pid>
#      （12-07/12-08 两次验证过的流程；15 分钟窗口内进世界）
#   ② 保留：清 Fatal Error 残窗 → 杀 Wow 残留
#   ③ 保留：拉 Wow.exe（-launcherlogin 免战网直拉）+ 点 Intel 13/14 警告框
#      + 等 2.5GB 加载完 + 提优先级
#   ④ 新增：结束时打印「到选人界面后手动挂 pin」提示（含 pid）
#
# 用法：python -X utf8 tools/launch_game_safe.py
import ctypes, ctypes.wintypes as wt, subprocess, time, sys

user32 = ctypes.WinDLL('user32')
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

def enum_windows(pid=None):
    out = []
    def cb(h, lp):
        if pid is not None:
            p = wt.DWORD(0)
            user32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value != pid:
                return True
        if user32.IsWindowVisible(h):
            ln = user32.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(h, buf, ln + 1)
            rc = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(rc))
            out.append((h, buf.value, rc.right - rc.left, rc.bottom - rc.top))
        return True
    # 64 位句柄安全（老脚本 cb 内 OverflowError 修复）
    user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return out

def click_button(dlg, label):
    found = []
    def cb(h, lp):
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
        user32.GetClassNameW(h, cls, 64)
        if cls.value == 'Button':
            ln = user32.GetWindowTextLengthW(h)
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
            user32.GetWindowTextW(h, buf, ln + 1)
            if buf.value == label:
                found.append(h)
        return True
    user32.EnumChildWindows.argtypes = [wt.HWND, WNDENUMPROC, wt.LPARAM]
    user32.EnumChildWindows(dlg, WNDENUMPROC(cb), 0)
    if found:
        user32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.SendMessageW(found[0], 0x00F5, 0, 0)   # BM_CLICK
        return True
    return False

# 1) 清 Fatal Error 残窗
for h, t, w, hh in enum_windows():
    if 'Fatal Error' in t:
        if click_button(h, 'Exit'):
            print('[+] dismissed fatal dialog', h, flush=True)
        time.sleep(1)

# 2) 杀 Wow 残留
subprocess.run(['powershell', '-NoProfile', '-Command',
                "Get-Process Wow -ErrorAction SilentlyContinue | Stop-Process -Force"],
               capture_output=True)
time.sleep(2)

# 3) 拉起游戏（无 watcher！pin 到选人界面手动挂）
subprocess.Popen(['powershell', '-NoProfile', '-Command',
    "Start-Process -FilePath 'D:\\World of Warcraft\\_forever_\\Wow.exe' -ArgumentList '-launcherlogin','-uid','wowf' -WorkingDirectory 'D:\\World of Warcraft\\_forever_'"],
    creationflags=0x08000000)
print('[+] launched', flush=True)

# 5) 点 Intel 弹窗直到大窗口出现（6 分钟）
t0 = time.time()
pid_seen = None
while time.time() - t0 < 360:
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True,
        creationflags=0x08000000).stdout
    import json as _json
    if out.strip():
        try:
            procs = _json.loads(out)
            if isinstance(procs, dict):
                procs = [procs]
            for p in procs:
                pid_seen = p['Id']
                if p['WorkingSet64'] > 2_500_000_000:
                    print('[+] game loaded pid=%d' % pid_seen, flush=True)
                    subprocess.run(['powershell', '-NoProfile', '-Command',
                        f"(Get-Process -Id {pid_seen}).PriorityClass='High'"],
                        capture_output=True, creationflags=0x08000000)
                    print('[+] priority High set', flush=True)
                    print('=' * 60, flush=True)
                    print('[!] 下一步（关键）：等进到角色选择界面后，手动挂 pin：',
                          flush=True)
                    print(f'    pin.exe --any {pid_seen}', flush=True)
                    print('    （15 分钟窗口内进世界；窗口过了就重挂一次）',
                          flush=True)
                    print('=' * 60, flush=True)
                    sys.exit(0)
        except Exception:
            pass
    if pid_seen:
        for h, t, w, hh in enum_windows(pid_seen):
            if w < 500 and hh < 500:
                if click_button(h, '确定'):
                    print('[+] dismissed Intel dialog', h, flush=True)
    time.sleep(3)
print('[!] timeout waiting for game load', flush=True)
sys.exit(1)
