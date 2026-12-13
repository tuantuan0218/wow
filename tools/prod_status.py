# -*- coding: utf-8 -*-
"""prod_status.py — 产线一体检：进程存活 / 无新错误 / 状态产物新鲜（可重复、可进 git）。

为什么存在（2026-12-07）：deploy_prod 的 [verify] 只是 PowerShell 命令行子串匹配，
而 deploy_prod 自己的命令行里就带目标名（自匹配假阳性）——秒退也会报 ALIVE。
产线验收要硬证据，不能靠人眼翻日志。

判定口径（分「硬红」与「提示」）：
  硬红（exit 1）
    · DEAD      = 找不到命令行含该脚本名的 python 进程（排除本进程）
    · ERR       = xxx.err.log 非空 **且** mtime 不早于主日志（起前遗留旧内容不算）
    · 产物不新鲜 = 该组件负责的状态产物龄 > STALE_STATE
    · 不在世界   = 有 Wow 进程但 pbread 读不到 PBVER/PBRVER/PBBOOT（角色选择/掉线）
  提示（不算红）
    · CPU 增量：3~5s 窗口只有 ~15.6ms 时钟粒度，低负载循环会读到 0
      （实测 cd_channel/keeper 大量 0）→ 只作参考列，不判死

状态产物归属（谁写谁负责）：
  buffprobe_state.json ← buffprobe    bp_tape.jsonl  ← bp_tape
  cd_mem.json          ← cd_channel
  keeper / auto_rotator / dot_autopress 不落状态文件 → 只判存活+无错（日志静默属正常）

★2026-12-13 新增「世界态」判据：进程全 ALIVE 但角色停在角色选择/掉线时，Lua 全局表为空
  → 各产物停更、dot_autopress 每拍 [SLOW]——只看进程列会误判成「组件还活着」。故在有 Wow
  进程时用 pbread 读 PBVER（插件全局，只在世界态存在）作为世界态真值：读不到 = 角色不在
  世界，直接报红，不必再靠截图才发现（12-13 10:4x/12:0x 两次实证）。

用法：
    python -X utf8 tools/prod_status.py            # 全表，exit 0=绿
    python -X utf8 tools/prod_status.py keeper     # 只看指定组件
"""
from __future__ import annotations

import json
import os
import sys
import time

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, '_prod_logs')
STALE_STATE = 5.0     # 状态产物龄上限（秒）
STALE_BY_COMP = {'dot_autopress': 46.0}   # 按组件覆盖产物龄上限（秒）
                    #   dot_autopress 心跳每拍写在主循环内，慢读一拍可达 8-10s
                    #   （[SLOW] read_cd_globals 实锤）→ 阈值对齐其自杀线 45s+1s 裕量，
                    #   否则慢拍期间 prod_status 假红。
STALE_LOG = 300.0     # 日志静默提示线（秒）——静默产线长期不写属正常
SELF = os.getpid()

# 组件 → (脚本名, 日志前缀, 负责的状态产物, 产物新鲜判据字段)
PROCS = {
    'buffprobe':     ('buffprobe_live.py', 'probe',          'buffprobe_state.json', 'wall_ts'),
    'bp_tape':       ('bp_tape.py',        'bp_tape',        'bp_tape.jsonl',        None),
    'cd_channel':    ('cd_channel.py',     'cd_channel',     'cd_mem.json',          'ts'),
    'auto_rotator':  ('auto_rotator.py',   'auto_rotator',   None,                   None),
    'keeper':        ('buff_keeper.py',    'keeper',         None,                   None),
    # ★2026-12-11 reader 退役（档2-2）：aura_reader_v12 移出体检表
    # ★2026-12-13：查询采样器（latency_probe）只压在测量窗口，不是常驻产线组件。
    #   但「current.md 记着 pid=49628、进程其实 12:58 后就死了」正是无人核对的老坑
    #   → 入表，未运行只提示不判红（见 missing_is_red / SOFT_COMPONENTS）。
    'latency_probe': ('latency_probe.py',  'latency_probe',  None,                   None),
    # ★2026-12-08 22:xx：反和谐链路此前完全不在监控里 → 死了只能等用户肉眼
    #   发现「怎么又掉了」（21:12 裸启实锤）。uncensor_watch 每拍落 uncensor_state.json。
    # ★2026-12-13 判定口径改：不再查 watcher 进程/state（本机 watcher 已不可用，
    #   现行链=launch_uncensor_suspended 句柄继承）→ 真值见 uncensor_truth.read()。
    'uncensor':      (None,                'uncensor',      None,                   None),
    # ★2026-12-13 16:2x：核心战斗组件此前不在体检表（prod_status.PROCS 缺项），
    #   死了也 PASS——入表硬红；产物=心跳文件（每拍写），阈值见 STALE_BY_COMP。
    'dot_autopress': ('dot_autopress.py','dot_autopress','dot_autopress.hb', None),
}
# ★2026-12-13：无常驻进程/只在特定窗口运行的组件——缺进程不算硬红。
#   uncensor = 句柄继承 pin 随游戏生灭；latency_probe = 只在量延迟时才 -w 开窗。
SOFT_COMPONENTS = frozenset({'latency_probe'})


def missing_is_red(comp, pids):
    """该组件「没有进程」是否构成硬红。"""
    if pids:
        return False
    return comp != 'uncensor' and comp not in SOFT_COMPONENTS


def latency_sample_note():
    """latency_probe 的「进程在但在不在采」提示（只提示不判红）。

    ★2026-12-13：samples 只在 PBRNextSpellID **值变化**时落盘（脱战 nxt 恒 0 →
    可能几十分钟零行），所以不能按 mtime 新鲜度判红；只报条数 + 最后一次变化时刻，
    让「进程在、文件却半天不动」在表里看得见（12:58 那个坑的补齐面）。
    """
    p = os.path.join(HERE, 'latency_samples.jsonl')
    try:
        n = 0
        last = None
        with open(p, encoding='utf-8') as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                n += 1
                try:
                    last = json.loads(ln).get('wall')
                except json.JSONDecodeError:
                    pass
    except OSError:
        return '无 samples 文件'
    if not last:
        return f'样本 {n} 条'
    return f'样本 {n} 条，最后变化 {time.time() - last:.0f}s 前'


def enum_pys():
    """→ {pid: 命令行}（只 python*）。

    ★先按 Name 过滤（输出 ~1MB → 几 KB）；编码显式 UTF8，解歪则退回 GBK。
    ★分隔符用 '|'：PowerShell 单引号串里 `` `t `` 是字面反引号+t，不是 TAB。
    """
    import subprocess

    ps = ('[Console]::OutputEncoding=[Text.Encoding]::UTF8; '
          "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          "ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.CommandLine }")
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                           capture_output=True, timeout=90,
                           creationflags=0x08000000)  # CREATE_NO_WINDOW 不弹终端
        raw = r.stdout or b''
        out = raw.decode('utf-8', 'replace')
        if '\ufffd' in out:
            out = raw.decode('gbk', 'replace')
    except Exception:
        return {}

    res = {}
    for line in out.splitlines():
        if '|' not in line:
            continue
        pid_s, cl = line.split('|', 1)
        pid_s, cl = pid_s.strip(), (cl or '').strip()
        if not pid_s.isdigit() or 'python' not in cl.lower():
            continue
        pid = int(pid_s)
        if pid != SELF:
            res[pid] = cl
    return res


def world_state():
    """有 Wow 进程时的「是否在世界」真值 → (pid, in_world, detail)。

    ★2026-12-13：进程 ALIVE ≠ 角色在世界。角色停在角色选择/掉线时 Lua 全局表为空，
      插件全局（PBVER/PBRVER/PBBOOT）全「表中不存在」，各产物停更、dot_autopress
      刷 SLOW——旧口径只查进程会报全绿（10:4x、12:0x 两次实证，都是靠截图才发现）。
      这里用 pbread 读三个插件全局之一命中即算在世界。无 Wow → (0, None, '无游戏')。
    """
    import ctypes

    try:
        import uncensor_truth as _ut
        pid = _ut.wow_pid()
    except Exception:
        pid = 0
    if not pid:
        return 0, None, '无游戏'
    try:
        import pbread
        gr = pbread.GlobalReader(pid)
    except Exception as e:
        return pid, False, f'GlobalReader 失败: {type(e).__name__}'
    try:
        for k in ('PBVER', 'PBRVER', 'PBBOOT'):
            try:
                if gr.read_string(k):
                    return pid, True, k
            except Exception:
                continue
        return pid, False, 'PBVER/PBRVER/PBBOOT 均不可读'
    finally:
        try:
            gr.k32.CloseHandle(ctypes.c_void_p(gr.h))
        except Exception:
            pass


def _cpu_times(pids):
    """{pid: 内核+用户 CPU 累计秒}（权限不足/进程已死直接缺项）。"""
    import ctypes
    import ctypes.wintypes as wt

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.OpenProcess.restype = ctypes.c_void_p
    out = {}
    for pid in pids:
        h = k32.OpenProcess(0x0400, False, pid)      # PROCESS_QUERY_INFORMATION
        if not h:
            continue
        try:
            c, e, kt, ut = (wt.FILETIME() for _ in range(4))
            if k32.GetProcessTimes(ctypes.c_void_p(h), ctypes.byref(c), ctypes.byref(e),
                                   ctypes.byref(kt), ctypes.byref(ut)):
                def _s(ft):
                    return ((ft.dwHighDateTime << 32) | ft.dwLowDateTime) / 1e7
                out[pid] = _s(kt) + _s(ut)
        finally:
            k32.CloseHandle(h)
    return out


def _age(path, key=None):
    """文件龄（秒）；有 key 时读 json 取该时间字段。读不到 → None。"""
    try:
        if key:
            with open(path, encoding='utf-8') as f:
                return time.time() - float(json.load(f).get(key) or 0)
        return time.time() - os.path.getmtime(path)
    except Exception:
        return None


def _load_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def main():
    want = [a for a in sys.argv[1:] if a in PROCS] or list(PROCS)
    pys = enum_pys()
    # ★世界态先判：进程 ALIVE ≠ 角色在世界（12-13 两次实证）。无游戏 = 维护期，不算红。
    wpid, in_world, wdetail = world_state()
    rows = []
    for comp in want:
        script, pfx, art, key = PROCS[comp]
        hits = [pid for pid, cl in pys.items() if script and script in cl]
        logp = os.path.join(LOGS, pfx + '.log')
        errp = os.path.join(LOGS, pfx + '.err.log')
        lage = _age(logp)
        esz = os.path.getsize(errp) if os.path.exists(errp) else 0
        eage = _age(errp)
        new_err = bool(esz and eage is not None and lage is not None and eage <= lage + 1)
        aage = _age(os.path.join(HERE, art), key) if art else None
        rows.append({'comp': comp, 'pids': hits, 'lage': lage, 'esz': esz,
                     'new_err': new_err, 'art': art, 'aage': aage})

    first = _cpu_times([p for r in rows for p in r['pids']])
    time.sleep(3.0)
    second = _cpu_times([p for r in rows for p in r['pids']])
    for r in rows:
        r['cpu'] = sum(max(0.0, second[p] - first.get(p, second[p]))
                       for p in r['pids'] if p in second)
    bad = 0

    # 世界态：进程 ALIVE ≠ 角色在世界。不在世界=硬红（下面各行「不新鲜」全是果不是因）。
    if in_world is False:
        bad += 1
        print(f'世界态 ✗ 角色不在世界（Wow pid={wpid}，{wdetail}）'
              f'——处置：WM_CLOSE → launch_uncensor_suspended → _drive_login；别改组件代码')
    elif in_world:
        print(f'世界态 ✓ 在世界（Wow pid={wpid}，{wdetail} 可读）')
    else:
        print('世界态 - 无游戏（维护期，不算红）')
    print(f'{"组件":<15}{"进程":<6}{"CPU/3s":>8}{"日志龄":>8}{"err":>6}  产物龄   判定')
    for r in rows:
        flags = []
        # ★2026-12-13 未赋值即引用的 NameError（pin 在时的路径才写它）：
        #   每行先重置，避免行为「第一个 uncensor 行之后全部继承旧笔记」。
        notes_unc = None
        # ★2026-12-13 uncensor 无常驻进程（句柄继承 pin 随游戏生灭）→ 不按 DEAD 判；
        #   latency_probe 只在测量窗口开 → SOFT_COMPONENTS 也不判红（见 missing_is_red）。
        if missing_is_red(r['comp'], r['pids']):
            flags.append('DEAD')
        if r['new_err']:
            flags.append(f'新错误 {r["esz"]}B')
        if r['art']:
            _stale = STALE_BY_COMP.get(r['comp'], STALE_STATE)
            if r['aage'] is None or r['aage'] > _stale:
                flags.append(f'{r["art"]} 不新鲜')
        if flags:
            bad += 1
        # ★反和谐专项：状态产物新鲜 ≠ 画面正常。真值要看 byte/slots/screen_ok。
        #   （下面用 r['comp']——本循环变量名是 r，写成 comp 会拿上一轮残值/NameError）
        if r['comp'] == 'uncensor':
            # ★2026-12-13：真值现场读内存（watcher 已退役，见 uncensor_truth 头注）。
            #   无游戏 = 无从判定（维护期本就没游戏，pin 自然不在）→ 不算红。
            try:
                import uncensor_truth as _ut
                st = _ut.read()
            except Exception:
                st = None
            if st is None:
                notes_unc = '反和谐：无游戏或偏移不可判（不算红）'
                r['utruth'] = None
            else:
                r['utruth'] = bool(st.get('ok'))
                # ★2026-12-13 写环存活信号：内存 0 只证明「目前未被重设」。
                #   生效读点在登录/重登的 LoadGameCVars；若 pin 窗口已到期，
                #   下一次重登会静默变回和谐——必须在表格里看得见。
                import subprocess as _sp
                try:
                    _out = _sp.run(['powershell', '-NoProfile', '-Command',
                                    "(Get-Process pin -ErrorAction SilentlyContinue | Measure-Object).Count"],
                                   capture_output=True, text=True, timeout=20,
                                   creationflags=0x08000000).stdout.strip()
                    _pins = int(_out) if _out.isdigit() else 0
                except Exception:
                    _pins = 0
                if not _pins and st.get('ok'):
                    notes_unc = (f'反和谐存在（pid={st["pid"]} byte=0 slots=0）；'
                                 '⚠ 写环已停（无 pin）——重登前需 python tools/launch_uncensor_suspended.py')
        notes = []
        if r['comp'] == 'uncensor' and notes_unc:
            notes.append(notes_unc)
        # ★2026-12-13：latency_probe 进程在也不代表在掉样本（脱战 nxt 恒 0 不落盘）→
        #   活着时补一条样本条数/最后变化时刻（只提示，不判红）。
        if r['comp'] == 'latency_probe' and r['pids']:
            notes.append(latency_sample_note())
        # ★CPU 增量在轻量轮询进程上天然失真（0.25s/拍、0.05s/拍的空闲循环 3s 内可低于
        #   一个调度 tick）→ CPU 永远不是红项；CPU 读 0 但产物新鲜 = 活着的静默循环，备注即可。
        if r['pids'] and r['cpu'] < 0.005 and r['art'] and r['aage'] is not None \
                and r['aage'] <= STALE_BY_COMP.get(r['comp'], STALE_STATE):
            notes.append('CPU 低但产物新鲜（静默循环，正常）')
        if r['lage'] is None:
            notes.append('无日志')
        elif r['lage'] > STALE_LOG:
            notes.append(f'日志静默 {r["lage"] / 60:.1f}min（不刷日志属正常）')
        verdict = ' | '.join(flags) if flags else 'ok'
        if notes:
            verdict += ' · ' + '；'.join(notes)
        # ★2026-12-13 uncensor 真值存在时显示 TRUTH（它本来就没常驻进程，DEAD 会误导）；
        #   latency_probe 未运行显示 NOT-RUN（软组件，不是故障）
        if r['comp'] == 'uncensor':
            _pstat = {True: 'TRUTH', False: 'HARMED'}.get(r.get('utruth'), 'N/A')
        elif not r['pids'] and r['comp'] in SOFT_COMPONENTS:
            _pstat = 'NOT-RUN'
        else:
            _pstat = 'ALIVE' if r['pids'] else 'DEAD'
        print(f'{r["comp"]:<15}{_pstat:<6}'
              f'{(f"{r[chr(99) + chr(112) + chr(117)]:.2f}s" if r["pids"] else "-"):>8}'
              f'{(f"{r[chr(108) + chr(97) + chr(103) + chr(101)]:.0f}s" if r["lage"] is not None else "-"):>8}'
              f'{str(r["esz"]) + "B":>6}'
              f'{("  " + str(round(r["aage"], 1)) + "s") if r["aage"] is not None else "       -":<9}'
              f'  {verdict}  {",".join(str(p) for p in r["pids"])}')

    print('\nSTATUS:', 'PASS（全绿）' if bad == 0 else f'FAIL（{bad} 项红）')
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
