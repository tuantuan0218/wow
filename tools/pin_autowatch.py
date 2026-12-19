# -*- coding: utf-8 -*-
# pin_autowatch.py — 反和谐 pin 链自动盯守（判定/影子记录/单实例锁；写动作 --active 默认关）
#
# 背景（2026-12-19，71542 重标后销账失败取证）：
#   71542 重标机器侧全绿，但用户画面仍和谐；pin 日志显示 violence 槽 t+30s 被
#   「钳回再补写」——写环与客户端在互相覆盖，静态「字节读数=0」不足以定案。
#   现有 uncensor_watch.py 负责挂链/补链，本工具是它上层的**判读与记账层**：
#   ①单实例锁（防多实例重复判定/重复补链）；
#   ②轮询活体读（复用 uncensor_watch.uncensor_truth 纯读口径：byte+0x08/0x50 槽+0x10 三元组）；
#   ③判定（GREEN / COVER_UNKNOWN / PIN_MISSING / HARMONIZED / CLAMPED / NO_WOW / READ_FAIL），
#     CLAMPED=影子史显示刚才还全绿、现在翻红且 pin 仍在跑 ⇒ 客户端钳回了写环（销账失败同款）；
#   ④影子记录：每拍一行 JSONL 追加（ts/pid/byte/slots/pin/state/age），钳回时间线可回放；
#   ⑤--active 默认关：默认只观测+判定+记账（零写动作、不 spawn/不杀进程）；
#     --active 才允许对 PIN_MISSING/PIN_DEAD/CLAMPED 调 uncensor_watch.spawn_pin 补链。
#   ⑥--selftest：纯合成样本自测（锁/判定表/影子落盘轮转/pid_reused 回归），不碰游戏。
#
# 口径遵守 uncensor_watch.py 顶注定案：
#   · 读侧判定只看 +0x08/+0x50 串槽 + +0x10 三元组（判定口径≠写集口径）；
#   · 覆盖判据用 startup_covered（LoadGameCVars 真证据优先，gx 仅 OR 回退，不假绿）；
#   · 健康链路下「无 DOWN」不是证据——判健康必须有活体读全绿，读不到一律不假绿。
#
# 用法：
#   python pin_autowatch.py                 # 默认观测模式（锁+轮询+判定+影子），不写
#   python pin_autowatch.py --active        # 允许补链（调 spawn_pin，含 --handle 继承句柄路径）
#   python pin_autowatch.py --once          # 单拍后退出（巡检/人工复核用）
#   python pin_autowatch.py --interval 20   # 轮询间隔秒（默认 20）
#   python pin_autowatch.py --selftest      # 自测，rc=0 即全绿

import argparse
import ctypes
import json
import os
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import uncensor_watch as uw  # noqa: E402  （复用枚举/活体读/覆盖判据/spawn_pin，只读函数优先）

LOCK_PATH = os.path.join(HERE, 'pin_autowatch.lock')
STATE_PATH = os.path.join(HERE, 'pin_autowatch_state.json')
# ★2026-12-19 修：产线日志目录=仓根 _prod_logs（tools/_prod_logs 是误置——首跑落点
#   偏离仓内惯例，巡检/prod_status 只看仓根 _prod_logs）
SHADOW_PATH = os.path.join(os.path.dirname(HERE), '_prod_logs', 'pin_autowatch_shadow.jsonl')
SHADOW_MAX_BYTES = 5 * 1024 * 1024        # 影子日志 5MB 轮转 → .1
CLAMP_WINDOW_S = 120.0                    # 「刚才全绿→现在翻红」判钳回的窗口
DEFAULT_INTERVAL_S = 20.0
PIN_STALE_S = 30.0                        # 连续无活体读多久后放弃沿用旧判定


# ---------------------------------------------------------------- 单实例锁

def _pid_alive(pid):
    """Windows 句柄探活（锁陈旧判定用）。"""
    try:
        k32 = ctypes.WinDLL('kernel32')
    except Exception:
        return os.path.exists(f'/proc/{pid}') if os.name == 'posix' else True
    if not pid or pid <= 0:
        return False
    h = k32.OpenProcess(0x0400, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        k32.CloseHandle(h)
        return True
    return False


def acquire_lock(path=LOCK_PATH):
    """O_CREAT|O_EXCL 文件锁；锁内写 pid+ts。陈旧锁（持有人已死/超 6h）抢占。

    返回 (ok, holder_pid)。第二次启动拒绝 —— dot_autopress 同款纪律。
    """
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f'{os.getpid()}|{time.time()}'.encode())
        os.close(fd)
        return True, None
    except FileExistsError:
        pass
    except OSError:
        return False, None
    try:
        with open(path, encoding='utf-8') as f:
            raw = f.read()
        holder = int(raw.split('|')[0]) if raw.split('|')[0].strip().isdigit() else None
    except Exception:
        holder = None
    age = 0.0
    try:
        age = time.time() - os.path.getmtime(path)
    except Exception:
        pass
    stale = (holder is not None and not _pid_alive(holder)) or age > 6 * 3600
    if stale:
        try:
            os.remove(path)   # 陈旧锁抢占（持有人已死）
        except OSError:
            return False, holder
        return acquire_lock(path)
    return False, holder


def release_lock(path=LOCK_PATH):
    try:
        with open(path, encoding='utf-8') as f:
            holder = f.read().split('|')[0]
        if holder.strip() == str(os.getpid()):
            os.remove(path)
    except OSError:
        pass


# ---------------------------------------------------------------- 影子记录

def append_shadow(path, rec, max_bytes=SHADOW_MAX_BYTES):
    """追加一行 JSONL；超 5MB 轮转到 .1（保最近史，不删档）。"""
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    try:
        if os.path.exists(path) and os.path.getsize(path) > max_bytes:
            os.replace(path, path + '.1')
    except OSError:
        pass
    line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def read_shadow_tail(path, n=50):
    """读影子尾部 n 行（判定回放用）；不存在 → []。"""
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            lines = f.readlines()[-n:]
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


def write_state(path, **kw):
    kw['ts'] = time.time()
    try:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(kw, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        pass


# ---------------------------------------------------------------- 判定

def _truth_ok(truth):
    return bool(truth) and truth.get('ok') is True


def judge(prev, cur, pin_alive, now=None, clamp_window=CLAMP_WINDOW_S):
    """单拍判定。prev/cur=影子观测 dict（byte/slots/ok/age），pin_alive=bool。

    返回 (state, reason)。state ∈
      NO_WOW / READ_FAIL / GREEN / COVER_UNKNOWN / PIN_MISSING / HARMONIZED / CLAMPED
    铁律：读不到/证据不足一律不假绿（uncensor_watch 顶注口径）。
    """
    now = now if now is not None else time.time()
    if cur is None or cur.get('present') is False:
        return 'NO_WOW', '无 Wow 进程（用户关游戏=正常态，不告警）'
    truth = cur.get('truth')
    if not truth or truth.get('byte') is None:
        return 'READ_FAIL', '活体读失败（OpenProcess/RPM 失败）——不假绿，下拍复查'
    age = cur.get('age')
    if _truth_ok(truth):
        # 全绿：还需 pin 在守（relog 会重读，没写环=下次登录必和谐）
        if not pin_alive:
            return 'PIN_MISSING', ('读数全绿但写环已死——本次登录暂安，'
                                   '用户再 relog 即读走和谐值（覆盖缺口）')
        covered = cur.get('covered')
        if covered is True:
            return 'GREEN', '读数全绿 + 写环在守 + LoadGameCVars 读点已覆盖'
        if covered is None:
            return 'COVER_UNKNOWN', ('读数全绿 + 写环在守，但登录覆盖证据不足'
                                     '（General.log 停更且无 gx 佐证）——不假绿，盯下拍')
        return 'GREEN', '读数全绿 + 写环在守（覆盖证据为负但读数为零，以活体读为准）'
    # 读数翻红。钳回对照必须同 pid（跨进程/换代不构成钳回时间线）；
    # tick 侧已按 pid 分段，这里再自守一层（judge 可独立调用，不依赖调用方约定）。
    if (prev is not None and _truth_ok(prev.get('truth'))
            and pin_alive and prev.get('ts') is not None
            and now - prev['ts'] <= clamp_window
            and not (prev.get('pid') and cur.get('pid')
                     and prev['pid'] != cur['pid'])):
        return 'CLAMPED', ('钳回实锤：%.0fs 前活体读全绿、现在翻红且写环仍在跑'
                           ' ⇒ 客户端反写覆盖了写环（71542 销账失败同款时间线）'
                           % (now - prev['ts']))
    if not pin_alive:
        return 'HARMONIZED', '读数红 + 写环死（pin 断链后无人覆盖）'
    return 'HARMONIZED', '读数红（写环在跑但被压住/写集未生效）——需人工判读'


# ---------------------------------------------------------------- 巡拍

def _pin_running_hint(pid):
    """pin 是否在守：优先收养查询（10s 退避内缓存），供判定与 --active 决策。"""
    return bool(uw.external_pins(pid))


def observe(pid):
    """单 pid 活体观测 → 影子观测 dict（纯读，零写）。"""
    truth = uw.uncensor_truth(pid)
    age = uw.proc_age_s(pid)
    obs = {'ts': round(time.time(), 3), 'pid': pid, 'truth': truth,
           'age': round(age, 1) if age is not None else None}
    if truth is not None:
        obs['covered'] = uw.startup_covered(pid)
    return obs


def tick(history, shadow_path=SHADOW_PATH, active=False, now=None):
    """一拍：观测→判定→影子落盘→(active 时)补链。返回 (state, reason, obs)。"""
    now = now if now is not None else time.time()
    pids = uw.find_wow_pids()
    if not pids:
        obs = {'ts': round(now, 3), 'present': False, 'truth': None}
        state, reason = 'NO_WOW', '无 Wow 进程（用户关游戏=正常态，不告警）'
        append_shadow(shadow_path, {'ts': obs['ts'], 'pid': None, 'state': state})
        return state, reason, obs
    pid = pids[0]                      # 与 uncensor_watch 同口径：最前一个活的
    obs = observe(pid)
    pin_alive = _pin_running_hint(pid)
    prev = history[-1] if history else None
    # pid 换代：影子史按 pid 分段，旧 pid 观测不作钳回对照
    if prev is not None and prev.get('pid') != pid:
        prev = None
    state, reason = judge(prev, obs, pin_alive, now=now)
    obs['pin'] = pin_alive
    obs['state'] = state
    obs['reason'] = reason
    append_shadow(shadow_path, obs)
    history.append(obs)
    print('%s [%s] pid=%s byte=%s slots=%s pin=%s → %s | %s'
          % (time.strftime('%H:%M:%S'), state, pid,
             obs['truth'].get('byte') if obs.get('truth') else None,
             obs['truth'].get('slots') if obs.get('truth') else None,
             pin_alive, state, reason), flush=True)
    if active and state in ('PIN_MISSING', 'HARMONIZED', 'CLAMPED'):
        age = uw.proc_age_s(pid)
        if age is not None and age >= uw.SAFE_AGE_S:
            print('%s [active] 补链 spawn pin --any %d（age=%.0fs）'
                  % (time.strftime('%H:%M:%S'), pid, age), flush=True)
            uw.spawn_pin(pid, why='[autowatch:%s] ' % state)
        else:
            print('%s [active] 跳过补链：age<SAFE_AGE_S（出生崩溃区）'
                  % time.strftime('%H:%M:%S'), flush=True)
    return state, reason, obs


def run(interval, once, shadow_path, active):
    history = deque(maxlen=64)
    last_ok_read = time.time()
    while True:
        try:
            state, reason, obs = tick(history, shadow_path, active)
            if obs.get('truth'):
                last_ok_read = time.time()
            write_state(STATE_PATH, state=state, reason=reason,
                        pid=obs.get('pid'), pin=obs.get('pin'),
                        truth=obs.get('truth'), active=active)
        except Exception as e:                     # 巡拍循环绝不带崩守护
            print('%s [tick] EXC %r' % (time.strftime('%H:%M:%S'), e), flush=True)
        if once:
            return 0
        if time.time() - last_ok_read > PIN_STALE_S + interval * 5:
            print('[watch] 长时间无活体读，仅记 NO 信号（不假绿）', flush=True)
        time.sleep(interval)


# ---------------------------------------------------------------- selftest

def selftest():
    """纯合成样本自测，不碰游戏/不写生产路径（全部走 tmp）。rc=0 即全绿。"""
    import tempfile
    fails = []

    def check(name, cond, detail=''):
        print('%-4s %s %s' % ('PASS' if cond else 'FAIL', name, detail))
        if not cond:
            fails.append(name)

    tmpd = tempfile.mkdtemp(prefix='pin_autowatch_t_')

    # 1) 锁：获取 / 二次拒绝 / 陈旧抢占
    lk = os.path.join(tmpd, 't.lock')
    ok1, _ = acquire_lock(lk)
    ok2, holder = acquire_lock(lk)
    check('lock.acquire', ok1)
    check('lock.second_refuse', not ok2 and holder == os.getpid(),
          'holder=%r' % holder)
    # 陈旧锁（持有人为必死 pid + 老时间戳）
    release_lock(lk)
    dead_pid = 999999
    with open(lk, 'w') as f:
        f.write(f'{dead_pid}|{time.time() - 7 * 3600}')
    os.utime(lk, (time.time() - 7 * 3600, time.time() - 7 * 3600))
    ok3, _ = acquire_lock(lk)
    check('lock.stale_steal', ok3)
    release_lock(lk)
    check('lock.release', not os.path.exists(lk))

    # 2) 判定表
    g = {'ts': 1000.0, 'truth': {'byte': 0, 'slots': ['0', '0'], 'ok': True}}
    r = {'ts': 1000.0, 'truth': {'byte': 1, 'slots': ['1', '1'], 'ok': False}}
    cases = [
        ('no_wow', judge(None, {'present': False}, False),
         ('NO_WOW',)),
        ('read_fail', judge(None, {'truth': None}, True), ('READ_FAIL',)),
        ('green', judge(None, dict(g, covered=True), True, now=1001.0), ('GREEN',)),
        ('green_uncovered_neg', judge(None, dict(g, covered=False), True, now=1001.0),
         ('GREEN',)),
        ('cover_unknown', judge(None, dict(g, covered=None), True, now=1001.0),
         ('COVER_UNKNOWN',)),
        ('pin_missing', judge(None, g, False, now=1001.0), ('PIN_MISSING',)),
        ('harmonized_pin_dead', judge(None, r, False, now=1001.0), ('HARMONIZED',)),
        ('harmonized_pressed', judge(None, r, True, now=1001.0), ('HARMONIZED',)),
        ('clamped', judge(g, r, True, now=1030.0), ('CLAMPED',)),
        ('no_clamp_across_pids',
         judge(dict(g, pid=111, covered=True), dict(r, pid=222), True, now=1030.0),
         ('HARMONIZED',)),
        ('no_clamp_old', judge(g, r, True, now=1000.0 + CLAMP_WINDOW_S * 3),
         ('HARMONIZED',)),
    ]
    for name, got, want in cases:
        check('judge.' + name, got[0] in want, 'got=%r' % (got[0],))

    # 3) pid_reused 回归（uncensor_watch 语义：age 变大绝不是复用）
    check('pid_reused.grow_no', uw.pid_reused(100.0, 130.0) is False)
    check('pid_reused.shrink_yes', uw.pid_reused(100.0, 40.0) is True)

    # 4) 影子落盘/回读/轮转
    sp = os.path.join(tmpd, 'shadow.jsonl')
    for i in range(3):
        append_shadow(sp, {'i': i})
    check('shadow.append', len(read_shadow_tail(sp)) == 3)
    append_shadow(sp, {'i': 3}, max_bytes=10)   # 强制轮转
    check('shadow.rotate', os.path.exists(sp + '.1')
          and len(read_shadow_tail(sp)) == 1)
    check('shadow.json_roundtrip',
          all('i' in rec for rec in read_shadow_tail(sp)))

    # 5) state 落盘
    stp = os.path.join(tmpd, 'state.json')
    write_state(stp, state='GREEN', reason='t')
    with open(stp, encoding='utf-8') as f:
        st = json.load(f)
    check('state.write', st.get('state') == 'GREEN' and 'ts' in st)

    print('selftest: %d/%d passed' % (len(cases) + 8 - len(fails),
                                      len(cases) + 8))
    if fails:
        print('FAILURES:', fails)
        return 1
    print('ALL GREEN')
    return 0


def main():
    ap = argparse.ArgumentParser(description='pin 链自动盯守（默认只观测，--active 才补链）')
    ap.add_argument('--active', action='store_true',
                    help='允许补链动作（spawn pin）；默认关=纯观测+记账')
    ap.add_argument('--once', action='store_true', help='单拍后退出')
    ap.add_argument('--interval', type=float, default=DEFAULT_INTERVAL_S)
    ap.add_argument('--shadow', default=SHADOW_PATH, help='影子 JSONL 路径')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    ok, holder = acquire_lock()
    if not ok:
        print('[lock] 已有实例在跑（holder pid=%s），拒绝第二实例' % holder)
        return 2
    try:
        print('[autowatch] start mode=%s interval=%.0fs shadow=%s'
              % ('ACTIVE' if a.active else 'observe-only', a.interval, a.shadow),
              flush=True)
        return run(a.interval, a.once, a.shadow, a.active)
    finally:
        release_lock()


if __name__ == '__main__':
    sys.exit(main())
