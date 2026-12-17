# -*- coding: utf-8 -*-
# _ensure_uncensor_watch.py — 一键入口配套：启动成功后确保 watcher 盯住新 Wow
# ①清掉盯旧/死 pid 的 uncensor_watch（含部署残留），②按当前最年轻 Wow 起新
#   --attach watcher（写环换代/pin 死亡的自动补链全靠它），③打印状态。
# 幂等：重复执行结果一致；无 Wow 时仅提示不报错（启动器失败分支不会走到这）。
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = r'I:\Python314\python.exe'
LOG = os.path.join(HERE, '_prod_logs', 'uncensor.log')
ERR = os.path.join(HERE, '_prod_logs', 'uncensor.err.log')

sys.path.insert(0, HERE)
import uncensor_watch as uw  # noqa: E402


def main():
    pids = uw.find_wow_pids()
    if not pids:
        print('[ensure] 没有 Wow 在跑，跳过 watcher')
        return 0
    pid = pids[0]
    # ①清旧 watcher（它们盯的是旧 pid，留着只会给死进程补链/刷屏）
    # ★自排除：本脚本名 _ensure_uncensor_watch 也含子串 uncensor_watch，
    #   不排除会 taskkill 自己（18:5x 实测静默 exit 1 无输出的根因）。
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Where-Object { $_.CommandLine -match 'uncensor_watch' "
          "-and $_.ProcessId -ne SELF_PID "
          "-and $_.CommandLine -notmatch '_ensure_uncensor_watch' } | "
          "ForEach-Object { $_.ProcessId }").replace('SELF_PID', str(os.getpid()))
    r = subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       capture_output=True, text=True, timeout=30,
                       creationflags=0x08000000)
    for line in (r.stdout or '').splitlines():
        line = line.strip()
        if line.isdigit():
            subprocess.run(['taskkill', '/PID', line, '/F'],
                           capture_output=True, creationflags=0x08000000)
            print(f'[ensure] 旧 watcher {line} 已清')
    time.sleep(0.3)
    # ②起新 watcher（单实例互斥量防重；日志追加不覆盖历史）
    cmd = (f'"{PY}" -X utf8 "{os.path.join(HERE, "uncensor_watch.py")}" '
           f'--attach {pid} >> "{LOG}" 2>> "{ERR}"')
    subprocess.Popen(['cmd', '/c', cmd], cwd=HERE,
                     creationflags=0x08000000, close_fds=False)
    print(f'[ensure] watcher --attach {pid} 已启动（pin 死亡/换代自动补链）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
