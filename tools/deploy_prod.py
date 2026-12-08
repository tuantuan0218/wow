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
    # ★2026-12-08：反和谐链路入产线（此前无监控、死了靠用户肉眼发现）
    'uncensor':     [r'D:\tdsh\wow\tools\_prod_logs\uncensor.log',
                     r'D:\tdsh\wow\tools\_prod_logs\uncensor.err.log'],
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
    # ★2026-12-08：反和谐守护。无参数=等新进程（启动窗口期才有效）；
    #   游戏已在跑时走 --attach（参数在文件末尾按当前 Wow pid 解析后回填）。
    'uncensor':     (['-X', 'utf8', '-u', r'D:\tdsh\wow\tools\uncensor_watch.py'],
                     r'D:\tdsh\wow\tools\_prod_logs\uncensor.log', r'D:\tdsh\wow\tools\_prod_logs\uncensor.err.log'),
}
PY = r'I:\Python314\python.exe'
WD = r'D:\tdsh\wow\tools'


# ★uncensor 的启动参数取决于「游戏是否已在跑」：
#   启动窗口期（进程年龄<=5s）必须靠无参模式的秒级发现；已在跑则只能 --attach
#   （事后盲写救不回本局画面，但能守住用户的重登/登录重设，并在 pin 到期时重挂）。
#   用 UNCENSOR_PID 环境变量显式指定，否则自动取当前活着且最年轻的 Wow pid。
#
#   ★2026-12-08 出生挂载保险（删 relaunch_game 后的再武装点封堵）：
#   游戏未在跑时，无参模式=「等启动窗口期新进程（出生即挂 pin）」
#   = 12-08 21:03 / 12-07 22:19 两次确定性崩溃（栈偏移 0x3904046）的机制。
#   现改为：取不到 pid 时【拒绝启动】并大声提示，除非显式设
#   UNCENSOR_ALLOW_BIRTH=1（明知风险仍要窗口期抢挂时才开）。
def _uncensor_attach_args():
    import os as _os
    pid = _os.environ.get('UNCENSOR_PID', '').strip()
    if not pid:
        out = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "Get-Process Wow -ErrorAction SilentlyContinue | "
                              "Sort-Object StartTime -Descending | "
                              "Select-Object -First 1 -ExpandProperty Id"],
                             capture_output=True, text=True, timeout=30,
                             creationflags=0x08000000).stdout.strip()
        pid = out if out.isdigit() else ''
    if not pid and _os.environ.get('UNCENSOR_ALLOW_BIRTH', '').strip() != '1':
        print('=' * 62)
        print('[uncensor 拒绝启动] 当前无 Wow 进程，无参模式=出生即挂 pin；')
        print('  该时机已实证导致客户端 6 秒内确定性崩溃（0x3904046）。')
        print('  正确流程：先 launch_game_safe.py 拉起游戏，到【选人界面】')
        print('  手动 pin.exe --any <pid>（15 分钟窗口内进世界）。')
        print('  若确要窗口期抢挂：设 UNCENSOR_ALLOW_BIRTH=1 显式放行。')
        print('=' * 62)
        sys.exit(3)
    return ['--attach', pid] if pid else []


ATTACH_ARGS = _uncensor_attach_args() if 'uncensor' in sys.argv else []
# ★回填（START 已建好 dict，直接改元组）：--attach 只在游戏已在跑时才加；
#   启动窗口期场景必须留空，让无参模式去秒级发现新进程。
if ATTACH_ARGS:
    _a, _o, _e = START['uncensor']
    START['uncensor'] = (_a + ATTACH_ARGS, _o, _e)
    print(f'[uncensor] 游戏已在跑 → 用 {ATTACH_ARGS[0]} {ATTACH_ARGS[1]}')
else:
    print('[uncensor] 当前无 Wow → 无参模式（等启动窗口期新进程）')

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
