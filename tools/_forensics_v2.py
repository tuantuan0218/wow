# -*- coding: utf-8 -*-
# _forensics_v2.py — 全自动施法取证链（改进版，输出到文件+终端）
# 等进世界 → arm → 等驱动 55s → call 1006 → 等 40s → /reload → 读 DB → 判定
import sys, time, os, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

LOG = open('_forensics_v2.log', 'w', encoding='utf-8')
def log(msg):
    print(msg, flush=True)
    LOG.write(msg + '\n')
    LOG.flush()

PID = sys.argv[1] if len(sys.argv) > 1 else None

def find_pid():
    if PID:
        return PID
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-Process Wow -ErrorAction SilentlyContinue | Select-Object -First 1).Id'],
                       capture_output=True, text=True)
    return r.stdout.strip()

# --- 阶段 1：等进世界 ---
log('[1] 等进世界（CastSpellByID 闭包出现）…')
deadline = time.time() + 1800  # 30 分钟
while time.time() < deadline:
    pid = find_pid()
    if not pid or not pid.isdigit():
        time.sleep(10)
        continue
    PID = pid
    try:
        src = open('flash_tap.py', encoding='utf-8').read()
        head = src.split('L = find_L()')[0]
        ns = {'__name__': 'ftx'}
        old_argv = sys.argv
        sys.argv = ['flash_tap.py', PID, 'scan']
        exec(head, ns)
        L = ns['find_L']()
        if L:
            ns['L'] = L
            found = ns['walk_gt_all'](b'CastSpellByID')
            if len(found) > 0:
                log(f'[+] 已进世界！pid={PID} L={L:#x} closures={len(found)}')
                break
    except Exception as e:
        log(f'  检查失败: {e}')
    finally:
        sys.argv = old_argv
    time.sleep(15)
else:
    log('[超时] 30 分钟未进世界')
    sys.exit(1)

# --- 阶段 2：arm ---
log('[2] arm flash_tap…')
r = subprocess.run([sys.executable, 'flash_tap.py', PID, 'arm'],
                   capture_output=True, text=True, timeout=180)
log(r.stdout)
if r.returncode != 0:
    log(f'[!] arm 失败: {r.stderr}')
    sys.exit(2)
log('[+] arm 成功')

# --- 阶段 3：等驱动加载并自动施法 ---
log('[3] 等 55s（驱动加载+10Hz 施法）…')
time.sleep(55)

# --- 阶段 4：/reload 落盘 ---
log('[4] 发 /reload…')
subprocess.run(['powershell', '-NoProfile', '-Command', 'Set-Clipboard -Value "/reload"'],
               capture_output=True)
subprocess.run([sys.executable, '_chat_drive.py', PID, 'x'], capture_output=True)
time.sleep(20)

# --- 阶段 5：读 DB 判定 ---
dbp = r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\FlashTapDriverDB.lua"
log('[5] 读 DB…')
for _ in range(6):
    if os.path.exists(dbp):
        break
    time.sleep(5)
if not os.path.exists(dbp):
    log('[!] DB 未落盘——/reload 粘贴可能未执行，或驱动未加载')
    sys.exit(3)
txt = open(dbp, encoding='utf-8', errors='replace').read()
log('=== FlashTapDriverDB ===')
log(txt)
log('=== 判定 ===')
if 'cd_start = 0' in txt or 'cd_start = -1' in txt or 'cd_start' not in txt:
    if 'last_err = "Usage' in txt or 'last_err' in txt:
        log('有报错——见 last_err 内容')
    else:
        log('cd 无值 + 无报错 → 门1 静默拦截（施法未发生）')
        log('→ 下一步：挖硬件事件标志位')
else:
    log('cd_start > 0 → GCD 常亮 → 施法真发生（解锁器闭环！）')
    log('→ 下一步：产线化（接入 PBRotate）')
log('[完成]')
LOG.close()
