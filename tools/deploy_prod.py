# -*- coding: utf-8 -*-
# deploy_prod.py — 产线进程重启模板（铁律内建：先备份日志，再 Stop，再启动）
# 用法：python deploy_prod.py <进程名片段> ...
#   例：python deploy_prod.py cd_channel auto_rotator
#   每个目标进程：①Copy-Item 日志→.longtask\backups\（时间戳）②Stop ③Start
import subprocess, sys, os, time, shutil

TS = time.strftime('%Y%m%d-%H%M%S')
BK = r'D:\tdsh\wow\.longtask\backups'
# ★2026-12-07 修自杀 bug：Stop 阶段 `Where CommandLine -match '<目标名>'`
#   会匹配到 deploy_prod 自己（命令行里就带着目标名）→ exit 127。
#   排除自身 PID（PowerShell 侧用 -ne <本进程 pid>）。
SELF_PID = os.getpid()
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
    'reader':       [r'D:\tdsh\wow\tools\_prod_logs\reader.log',
                     r'D:\tdsh\wow\tools\_prod_logs\reader.err.log'],
    'dot_autopress': [r'D:\tdsh\wow\tools\_prod_logs\dot_autopress.log',
                     r'D:\tdsh\wow\tools\_prod_logs\dot_autopress.err.log'],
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
    'reader':       (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\aura_reader_v12.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\reader.log', r'D:\tdsh\wow\tools\_prod_logs\reader.err.log'),
    # ★无参数常驻（跟 PBRotate nxt 决策；依赖 probe fresh+BPState）
    'dot_autopress': (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\dot_autopress.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\dot_autopress.log', r'D:\tdsh\wow\tools\_prod_logs\dot_autopress.err.log'),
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
         '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' +
         f"Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
         f"Where-Object {{ $_.CommandLine -match '{t}' -and $_.ProcessId -ne {SELF_PID} }} | "
         f"ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}"],
        capture_output=True, text=True,
        creationflags=0x08000000)  # CREATE_NO_WINDOW 不弹终端
    print(f'[stop] {t}')

time.sleep(2)

# ③ Start
for t in targets:
    args, outp, errp = START[t]
    # ★2026-12-08 用户令「不要弹终端」：DETACHED_PROCESS(0x8) 在部分链路仍会
    #   闪控制台，改 CREATE_NO_WINDOW(0x08000000) + 输出重定向文件（双保险）。
    subprocess.Popen([PY] + args, cwd=WD, creationflags=0x08000000,
                     stdout=open(outp, 'a'), stderr=open(errp, 'a'))
    print(f'[start] {t}')

time.sleep(6)

# ④ 验活
# ★2026-12-07 同款自匹配防护：deploy_prod 自己的命令行里就带着目标名，
#   直接子串匹配会把「已秒退」误报 ALIVE。排除自身 PID 后再匹配。
out = subprocess.run(['powershell', '-NoProfile', '-Command',
                      '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' +
                      "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
                      f"Where-Object {{ $_.ProcessId -ne {SELF_PID} }} | "
                      "ForEach-Object { $_.CommandLine }"],
                     capture_output=True, text=True,
                     encoding='utf-8', errors='replace',   # ★2026-12-08：默认GBK遇UTF-8输出炸成None
                     creationflags=0x08000000).stdout or '' 
for t in targets:
    print(f'[verify] {t}:', 'ALIVE' if t in out else 'DEAD!')

# ⑤ 日志健康（可选，--logs：起后 20s 内出现启动行且 err.log 无内容）
if '--logs' in sys.argv:
    time.sleep(20)
    for t in targets:
        outp, errp = LOGS[t][0], LOGS[t][1]
        tail = ''
        try:
            with open(outp, encoding='utf-8', errors='replace') as f:
                tail = f.readlines()[-1].strip()
        except Exception as e:
            tail = f'<读不到: {e}>'
        errsz = os.path.getsize(errp) if os.path.exists(errp) else 0
        print(f'[log] {t}: err={errsz}B last={tail[:110]}')
