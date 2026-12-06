# -*- coding: utf-8 -*-
# deploy_prod.py — 产线进程重启模板（铁律内建：先备份日志，再 Stop，再启动）
# 用法：python deploy_prod.py <进程名片段> ...
#   例：python deploy_prod.py cd_channel auto_rotator
#   每个目标进程：①Copy-Item 日志→.longtask\backups\（时间戳）②Stop ③Start
import subprocess, sys, os, time, shutil

TS = time.strftime('%Y%m%d-%H%M%S')
BK = r'D:\tdsh\wow\.longtask\backups'
# ★LOGS 与 START 的 outp 严格对应（错映射=备份假安全感）
LOGS = {
    'cd_channel':   [r'D:\tdsh\wow\tools\_prod_logs\cd_channel.log',
                     r'D:\tdsh\wow\tools\_prod_logs\cd_channel.err.log'],
    'auto_rotator': [r'D:\tdsh\wow\tools\_prod_logs\auto_rotator.log',
                     r'D:\tdsh\wow\tools\_prod_logs\auto_rotator.err.log'],
    'bp_tape':      [r'D:\tdsh\wow\tools\_prod_logs\bp_tape.log',
                     r'D:\tdsh\wow\tools\_prod_logs\bp_tape.err.log'],
    'buffprobe':    [r'D:\tdsh\wow\tools\_prod_logs\probe.log',
                     r'D:\tdsh\wow\tools\_prod_logs\probe.err.log'],
    'keeper':       [r'D:\tdsh\wow\tools\_prod_logs\keeper.log',
                     r'D:\tdsh\wow\tools\_prod_logs\keeper.err.log'],
}
START = {
    'cd_channel':   (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\cd_channel.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\cd_channel.log', r'D:\tdsh\wow\tools\_prod_logs\cd_channel.err.log'),
    'auto_rotator': (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\auto_rotator.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\auto_rotator.log', r'D:\tdsh\wow\tools\_prod_logs\auto_rotator.err.log'),
    'bp_tape':      (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\bp_tape.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\bp_tape.log', r'D:\tdsh\wow\tools\_prod_logs\bp_tape.err.log'),
    'buffprobe':    (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\buffprobe_live.py', '1e18'],
                     r'D:\tdsh\wow\tools\_prod_logs\probe.log', r'D:\tdsh\wow\tools\_prod_logs\probe.err.log'),
    'keeper':       (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\buff_keeper.py', '1e18'],
                     r'D:\tdsh\wow\tools\_prod_logs\keeper.log', r'D:\tdsh\wow\tools\_prod_logs\keeper.err.log'),
}
PY = r'I:\Python314\python.exe'
WD = r'D:\tdsh\wow\tools'

targets = [a for a in sys.argv[1:] if a in START]
if not targets:
    print('用法: deploy_prod.py ' + ' '.join(START))
    sys.exit(1)

# ① 备份（铁律第一步，永不省略）
for t in targets:
    for lp in LOGS.get(t, []):
        if os.path.exists(lp):
            dst = os.path.join(BK, os.path.basename(lp) + f'.bak-{TS}')
            shutil.copy2(lp, dst)
            print(f'[backup] {os.path.basename(lp)} → {os.path.basename(dst)}')

# ② Stop
for t in targets:
    out = subprocess.run(
        ['powershell', '-NoProfile', '-Command',
         f"Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
         f"Where-Object {{ $_.CommandLine -match '{t}' }} | "
         f"ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}"],
        capture_output=True, text=True)
    print(f'[stop] {t}')

time.sleep(2)

# ③ Start
for t in targets:
    args, outp, errp = START[t]
    subprocess.Popen([PY] + args, cwd=WD, creationflags=0x00000008,
                     stdout=open(outp, 'a'), stderr=open(errp, 'a'))
    print(f'[start] {t}')

time.sleep(6)

# ④ 验活
out = subprocess.run(['powershell', '-NoProfile', '-Command',
                      "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
                      "ForEach-Object { $_.CommandLine }"],
                     capture_output=True, text=True).stdout
for t in targets:
    print(f'[verify] {t}:', 'ALIVE' if t in out else 'DEAD!')
