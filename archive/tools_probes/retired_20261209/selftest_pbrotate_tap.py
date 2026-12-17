# -*- coding: utf-8 -*-
# selftest_pbrotate_tap.py — pbrotate_tap 门禁逻辑离线自测（不需要游戏进程）
#
# 覆盖目标要求里的每一条可离线验证项：
#   · 决策源 == 0           → idle，不施法
#   · 决策源 != 0 + GCD 未到 → skip，不施法（1.6s 节流）
#   · 决策源 != 0 + GCD 已到 + 色块 combat   → cast
#   · 决策源 != 0 + GCD 已到 + 色块 unknown  → cast（以决策源为准，不阻塞）
#   · 决策源 != 0 + GCD 已到 + 色块 ooc      → skip（反向否决，防决策源陈旧）
#   · 进程死                → dead
#   · 出现新 dump           → dead 且不施法
#   · 决策源读不到          → dead（插件掉了，不盲打）
#   · dry 模式              → 永不调 cast_once
#
# 手法：注入 stub GlobalReader + monkeypatch unlocker.read_combat / cast_once，
#       不触碰真实进程、不 arm、不写内存。
#
# 用法: python selftest_pbrotate_tap.py [pid]   # pid 仅用于 latest_dump 路径
import sys, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import unlocker
import pbrotate_tap as P

FAILED = []


def check(name, cond, detail=''):
    if cond:
        print(f'  [PASS] {name}')
    else:
        print(f'  [FAIL] {name}  {detail}')
        FAILED.append(name)


class StubGR:
    """stub GlobalReader：控制 alive / L / 变量值 / 变量存在性"""

    def __init__(self, spell=None, alive=True, has_L=True):
        self.spell = spell
        self._alive = alive
        self.L = 0x1000 if has_L else None
        self.refresh_calls = 0

    def alive(self):
        return self._alive

    def refresh(self):
        self.refresh_calls += 1
        return self.L is not None

    def read(self, name):
        if name == 'PBRNextSpellID' and self.spell is not None:
            return (3, 0)
        return (None, 0)

    def read_number(self, name):
        return self.spell

    def read_string(self, name):
        return None


def make_loop(gr, dry=False, combat='combat', dump=None):
    loop = P.TapLoop(0, dry=dry, gr=gr)
    loop._dump_t = None if dump is None else dump
    loop.cast_clo = 0xDEAD0000        # 跳过闭包解析
    calls = []
    unlocker.read_combat = lambda pid=None: combat
    unlocker.cast_once = lambda pid, spell, **kw: (calls.append((spell, kw)), True)[1]
    unlocker.latest_dump = lambda: None
    return loop, calls


def main():
    print('=== pbrotate_tap 门禁自测 ===')

    # 1. 决策 0 → idle
    gr = StubGR(spell=0.0)
    loop, calls = make_loop(gr)
    check('决策 0 → idle', loop.tick() == 'idle' and not calls, f'calls={calls}')

    # 2. 决策非 0 但 GCD 未到 → skip
    gr = StubGR(spell=589.0)
    loop, calls = make_loop(gr)
    loop.last_cast_t = time.time()          # 刚施过法
    check('GCD 未到 → skip', loop.tick() == 'skip' and not calls, f'calls={calls}')
    check('GCD 拒绝计数 +1', loop.n_reject_gcd == 1)

    # 3. GCD 已到 + combat → cast
    gr = StubGR(spell=589.0)
    loop, calls = make_loop(gr, combat='combat')
    loop.last_cast_t = 0.0
    check('combat + GCD 到 → cast', loop.tick() == 'cast' and len(calls) == 1,
          f'calls={calls}')
    check('cast 传 gate=False（不走色块 fail-closed）',
          calls and calls[0][1].get('gate') is False, f'kw={calls}')

    # 4. GCD 已到 + unknown → cast（不阻塞，关键回归项）
    gr = StubGR(spell=2944.0)
    loop, calls = make_loop(gr, combat='unknown')
    loop.last_cast_t = 0.0
    check('unknown + GCD 到 → cast（不因 CAL_MISSING 停摆）',
          loop.tick() == 'cast' and len(calls) == 1, f'calls={calls}')

    # 5. GCD 已到 + ooc → skip（反向否决）
    gr = StubGR(spell=15286.0)
    loop, calls = make_loop(gr, combat='ooc')
    loop.last_cast_t = 0.0
    check('色块明确脱战 → skip（反向否决陈旧决策）',
          loop.tick() == 'skip' and not calls, f'calls={calls}')
    check('色块反否计数 +1', loop.n_reject_contra == 1)

    # 6. 进程死 → dead
    gr = StubGR(spell=589.0, alive=False)
    loop, calls = make_loop(gr)
    check('进程死 → dead', loop.tick() == 'dead' and not calls)

    # 7. 新 dump → dead 且不施法
    gr = StubGR(spell=589.0)
    loop, calls = make_loop(gr)
    loop._dump_t = (0, 1000.0)
    unlocker.latest_dump = lambda: ('Crash_new.txt', 2000.0)
    check('新 dump → dead', loop.tick() == 'dead' and not calls, f'calls={calls}')

    # 8. 决策源读不到 → dead（不盲打）
    gr = StubGR(spell=None)
    loop, calls = make_loop(gr)
    check('决策源消失 → dead（不盲打）', loop.tick() == 'dead' and not calls,
          f'calls={calls}')

    # 9. dry 永不施法
    gr = StubGR(spell=8092.0)
    loop, calls = make_loop(gr, dry=True)
    loop.last_cast_t = 0.0
    st = loop.tick()
    check('dry 模式 → 不调 cast_once', st == 'cast' and not calls, f'calls={calls}')

    # 10. GCD 阈值口径 = 1.6s
    check('GCD_THROTTLE_S == 1.6', P.GCD_THROTTLE_S == 1.6, P.GCD_THROTTLE_S)

    # 11. 节流实测：1.0s 内第二拍必须 skip，1.7s 后放行
    gr = StubGR(spell=589.0)
    loop, calls = make_loop(gr, combat='combat')
    loop.last_cast_t = 0.0
    loop.tick()
    n1 = len(calls)
    loop.last_cast_t = time.time() - 1.0        # 距上次 1.0s
    r = loop.tick()
    check('距上次 1.0s → skip（<1.6s）', r == 'skip' and len(calls) == n1,
          f'r={r} calls={calls}')
    loop.last_cast_t = time.time() - 1.7        # 距上次 1.7s
    r = loop.tick()
    check('距上次 1.7s → cast（>1.6s）', r == 'cast' and len(calls) == n1 + 1,
          f'r={r} calls={calls}')

    print()
    if FAILED:
        print(f'=== FAIL {len(FAILED)} 项: {FAILED} ===')
        return 1
    print('=== ALL PASS (11 项门禁断言) ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
