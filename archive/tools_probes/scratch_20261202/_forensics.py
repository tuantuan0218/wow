# -*- coding: utf-8 -*-
# _forensics.py — 全自动施法取证链（后台）：
#   等进世界 → 40s 取证窗（驱动自动 10Hz 施法）→ /reload 落盘 → 读 DB → 判定
# 用法: python _forensics.py [pid]（缺省自动发现 Wow 进程，重启自愈）
import sys, time, os, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = sys.argv[1] if len(sys.argv) > 1 else None

def find_pid():
    if PID:
        return PID
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-Process Wow -ErrorAction SilentlyContinue | Select-Object -First 1).Id'],
                       capture_output=True, text=True)
    return r.stdout.strip()

src = open('flash_tap.py', encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}

def in_world():
    """每次重开进程句柄（游戏可能重启），L 锚定+世界判定"""
    global ns, PID
    pid = find_pid()
    if not pid or not pid.isdigit():
        return False
    if pid != PID:
        PID = pid
        print(f'[pid] Wow={PID}', flush=True)
        sys.argv = ['x', pid, 'status']
        ns = {'__name__': 'ftx'}
        exec(head, ns)  # 重新 OpenProcess
    try:
        L = ns['find_L']()
        if not L:
            return False
        ns['L'] = L
        return bool(ns['walk_gt_all'](b'CastSpellByID'))
    except Exception:
        return False

print('[1] 等进世界…', flush=True)
deadline = time.time() + 3600
while time.time() < deadline and not in_world():
    time.sleep(15)
if not in_world():
    print('[超时] 1 小时未进世界'); sys.exit(1)
print(f'[2] 已进世界 pid={PID}，驱动自动加载 v2.6，等 15s 稳定后开 40s 取证窗…', flush=True)
time.sleep(55)

print('[3] 发 /reload 落盘…', flush=True)
subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-Clipboard -Value "/reload"'],
               capture_output=True)
subprocess.run([sys.executable, '_chat_drive.py', PID, 'x'], capture_output=True)
time.sleep(20)

dbp = r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\FlashTapDriverDB.lua"
print('[4] 读取证结果:', dbp, flush=True)
for _ in range(6):
    if os.path.exists(dbp):
        break
    time.sleep(5)
if not os.path.exists(dbp):
    print('[!] DB 未落盘——/reload 粘贴可能未执行，或驱动未加载'); sys.exit(2)
txt = open(dbp, encoding='utf-8', errors='replace').read()
print('=== FlashTapDriverDB ===')
print(txt)
print('=== 判定 ===')
if 'cd_start = 0' in txt or 'cd_start = -1' in txt or 'cd_start' not in txt:
    if 'last_err = "Usage' in txt or 'last_err' in txt:
        print('有报错——见 last_err 内容')
    else:
        print('cd 无值 + 无报错 → 门1 静默拦截（施法未发生）')
else:
    print('cd_start > 0 → GCD 常亮 → 施法真发生（解锁器闭环）')
