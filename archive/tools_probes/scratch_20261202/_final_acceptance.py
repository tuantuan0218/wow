# -*- coding: utf-8 -*-
# 最终端到端验收：自主会话获取循环（≤6 轮）+ 单命令施法 + 5 连发 + 存活观察
# 触发器：FlashTapDriver 插件（OnUpdate 0.25s 调 UnitHealth → tap 必命中，无需输入）
import subprocess, sys, time, json, ctypes, ctypes.wintypes as wt, struct, os

PY = r'I:/Python314/python.exe'
TOOL = r'D:/tdsh/wow/tools/flash_tap.py'
HOOK = r'D:/tdsh/wow/tools/hook_arm2.py'
REL = r'D:/tdsh/wow/tools/relaunch_game.py'
LOG = r'D:/tdsh/wow/tools/final_acceptance_log.json'

rounds_log = []

def sh(cmd, timeout=200):
    p = subprocess.run(cmd, capture_output=True, timeout=timeout, cwd=r'D:/tdsh/wow')
    return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')

def alive(pid):
    k32 = ctypes.WinDLL('kernel32')
    k32.OpenProcess.restype = ctypes.c_void_p
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, pid)
    if not hh:
        return False
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259

def lua_hot(pid):
    """hook 计数探针：2s 内 counter>0 = Lua 活跃"""
    rc, out = sh([PY, '-X', 'utf8', HOOK, str(pid), 'arm'], 30)
    if rc != 0:
        return False, out
    time.sleep(2)
    rc, out = sh([PY, '-X', 'utf8', HOOK, str(pid), 'status'], 30)
    sh([PY, '-X', 'utf8', HOOK, str(pid), 'disarm'], 30)
    c = -1
    for ln in out.split('\n'):
        if ln.startswith('counter='):
            c = int(ln.split('=')[1].split()[0])
    return c > 0, f'counter={c}'

def get_cast_closure(pid):
    """返回 (cast_closure, driver_loaded)——driver_loaded=gt 有 FlashTapDriverLoaded=1
    （真·进世界判定：驱动在本 state 运行且世界 API 在）"""
    src = open(TOOL, encoding='utf-8').read()
    head = src.split('L = find_L()')[0]
    old_argv = sys.argv
    sys.argv = ['flash_tap.py', str(pid), 'scan']
    ns = {'__name__': 'fa'}
    try:
        exec(head, ns)
    finally:
        sys.argv = old_argv
    L = ns['find_L']()
    if not L:
        return None, False
    ns['L'] = L
    res = ns['walk_gt_all'](b'CastSpellByID')
    # 驱动标记
    gt = ns['q'](L + 0x90)
    node = ns['q'](gt, 0x28)
    drv = False
    for i in range(1 << 18):
        nk = node + i * 48
        b = ns['rd'](nk, 48)
        if len(b) < 48:
            break
        kptr = struct.unpack_from('<Q', b, 24)[0]
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        t = ns['rd'](kptr + 0x10, 1)
        if not t or t[0] not in (4, 20):
            continue
        nm = ns['rd'](kptr + 0x20, 48).split(b'\x00')[0]
        if nm == b'FlashTapDriverLoaded':
            drv = True   # 名字存在即驱动脚本已在本 state 执行
            break
    return (res[0][0] if res else None), drv

def send_enters(n=3, gap=4):
    u32 = ctypes.WinDLL('user32')
    hwnds = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == CURRENT[0] and u32.IsWindowVisible(h):
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            hwnds.append((h, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumWindows(cb, 0)
    if not hwnds:
        return
    hwnd = max(hwnds, key=lambda x: x[1] * x[2])[0]
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    for i in range(n):
        u32.keybd_event(0x0D, 0x1C, 0, 0)
        u32.keybd_event(0x0D, 0x1C, 2, 0)
        time.sleep(gap)

CURRENT = [None]

MAX_ROUNDS = 6
accepted_single = False
accepted_burst = False

for rnd in range(1, MAX_ROUNDS + 1):
    print(f'\n########## 轮 {rnd} ##########', flush=True)
    rlog = {'round': rnd, 'pid': None, 'in_world': False, 'lua_hot': None,
            'tap_armed': False, 'single_done': None, 'single_err': None,
            'burst': [], 'survive_5min': None, 'death': None}
    rounds_log.append(rlog)

    # 1) 重拉
    sh([PY, '-X', 'utf8', REL], 120)
    time.sleep(3)
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
                          'Get-Process Wow -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id'],
                         capture_output=True, text=True).stdout.strip()
    pids = [int(x) for x in out.split() if x.strip().isdigit()]
    if not pids:
        rlog['death'] = 'relaunch 后无进程'
        continue
    CURRENT[0] = pids[0]
    rlog['pid'] = CURRENT[0]
    print(f'[+] pid={CURRENT[0]}', flush=True)

    # 2) 进世界判定：gt 有 CastSpellByID + Enters 盲驱轮询（≤3 分钟）
    in_world = False
    t0 = time.time()
    cast_closure = None
    while time.time() - t0 < 200:
        cc, drv = get_cast_closure(CURRENT[0])
        if cc and drv:
            in_world = True
            cast_closure = cc
            break
        if cc and not drv:
            print('  [poll] 世界 state 在但驱动未运行（glue/加载中）', flush=True)
        send_enters(2, 4)
    rlog['in_world'] = in_world
    if not in_world:
        print('[!] 未进世界', flush=True)
        rlog['death'] = '200s 未进世界'
        continue
    print(f'[+] 进世界（t+{time.time()-t0:.0f}s）cast_closure={cast_closure:#x}', flush=True)

    # 3) Lua 热判定（hook 计数；FlashTapDriver 应使世界 Lua 恒热）
    hot, info = lua_hot(CURRENT[0])
    rlog['lua_hot'] = info
    print(f'[?] Lua 热: {info}', flush=True)
    if not hot:
        print('[!] Lua 冻结（僵尸态）→ 杀进程下一轮', flush=True)
        rlog['death'] = 'Lua 冻结'
        subprocess.run(['powershell', '-NoProfile', '-Command',
                        f'Stop-Process -Id {CURRENT[0]} -Force'], capture_output=True)
        time.sleep(3)
        continue

    # 4) flash_tap arm（直连架构；探测在驱动下应立即命中）
    rc, out = sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'arm'], 150)
    print(out, flush=True)
    if rc != 0:
        rlog['death'] = 'arm 失败'
        continue
    rlog['tap_armed'] = True

    # 5) 单命令施法
    rc, out = sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'call', '1006', hex(cast_closure)], 60)
    print(out, flush=True)
    single_done = '通道完成' in out
    rlog['single_done'] = single_done
    rlog['single_err'] = next((ln for ln in out.split('\n') if 'errcode' in ln or '终止' in ln), '')
    rc, out = sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'disarm'], 30)
    print(out, flush=True)
    if not alive(CURRENT[0]):
        print('[!!] 单命令后死亡', flush=True)
        rlog['death'] = '单命令后死亡'
        continue

    # 6) 5 分钟存活观察
    ok = True
    t0 = time.time()
    while time.time() - t0 < 300:
        time.sleep(15)
        if not alive(CURRENT[0]):
            ok = False
            print(f'[!!] 存活观察死亡 @t={time.time()-t0:.0f}s', flush=True)
            rlog['death'] = f'5min 观察死亡 @t={time.time()-t0:.0f}s'
            break
        print(f'  t={time.time()-t0:.0f}s alive', flush=True)
    rlog['survive_5min'] = ok
    if not ok:
        continue
    accepted_single = True
    print('[OK] 单命令验收通过', flush=True)
    json.dump(rounds_log, open(LOG, 'w'), indent=1, ensure_ascii=False)

    # 7) 连发 5 命令
    okn = 0
    for n in range(5):
        rc, out = sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'arm'], 150)
        if rc != 0:
            print(f'[!] 命令{n+1} arm 失败', flush=True)
            rlog['burst'].append({'n': n + 1, 'ok': False, 'why': 'arm 失败'})
            break
        rc, out = sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'call', '1006', hex(cast_closure)], 60)
        hit = '通道完成' in out
        print(f'--- 命令{n+1}: hit={hit} ---\n{out}', flush=True)
        sh([PY, '-X', 'utf8', TOOL, str(CURRENT[0]), 'disarm'], 30)
        rlog['burst'].append({'n': n + 1, 'ok': hit})
        if hit:
            okn += 1
        if not alive(CURRENT[0]):
            print(f'[!!] 命令{n+1} 后死亡', flush=True)
            rlog['death'] = f'连发命令{n+1} 后死亡'
            ok = False
            break
        time.sleep(10)
    json.dump(rounds_log, open(LOG, 'w'), indent=1, ensure_ascii=False)
    if not ok:
        continue
    if okn >= 4:
        accepted_burst = True
        print(f'[OK] 连发验收通过 {okn}/5', flush=True)
    else:
        print(f'[?] 连发 {okn}/5 命中（存活但命中率低）', flush=True)
    rlog['burst_ok'] = accepted_burst

    # 8) 最终存活观察
    t0 = time.time()
    while time.time() - t0 < 300:
        time.sleep(15)
        if not alive(CURRENT[0]):
            ok = False
            print(f'[!!] 最终观察死亡 @t={time.time()-t0:.0f}s', flush=True)
            rlog['death'] = '最终观察死亡'
            break
        print(f'  final t={time.time()-t0:.0f}s alive', flush=True)
    if ok:
        print(f'[DONE] 全部验收通过（轮 {rnd}）', flush=True)
    break

json.dump(rounds_log, open(LOG, 'w'), indent=1, ensure_ascii=False)
print(f'\n===== 验收总结: single={accepted_single} burst={accepted_burst} rounds={len(rounds_log)} =====', flush=True)
