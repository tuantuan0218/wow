# -*- coding: utf-8 -*-
# selftest_buff_keeper.py — buff_keeper 回归自测（不需要游戏进程、不读真实内存）
#
# 为什么有这个文件（2026-11-29 复盘）：
#   2026-11-27~29 三天里 buff_keeper 被修改 21 次，其中 4 个 bug 是「本可离线发现」的：
#     1. read_state 返回值元组漏改 → ValueError 崩死 keeper（改了 2 次都没改全）
#     2. INPUT 结构体 32B（应 40B）→ SendInput 返回 0 静默失败，被误判「客户端拦截」
#     3. GCD 设成 50ms → 第二三个 buff 施法被游戏 1.5s 全局冷却吞掉
#     4. 调度固定优先级 → 排尾的韧 25 分钟没被补过（饿死）
#   这些都能在零进程下用断言守住。本文件就是那道护栏——每次改完先跑它。
#
# 用法: python selftest_buff_keeper.py     # 全过打印 ALL PASS
import sys, os, time, json, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PASS = 0
FAIL = 0


def ok(cond, msg):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f'  [PASS] {msg}')
    else:
        FAIL += 1
        print(f'  [FAIL] {msg}')


# ══ 1. wininput：INPUT 尺寸（x64=40B）——直接把 2026-11-28 血泪坑钉死 ══
print('\n[1] wininput INPUT 结构体尺寸')
import wininput
try:
    n = wininput.ensure_input_size()
    ok(ctypes_size := (__import__('ctypes').sizeof(wininput.INPUT)), f'sizeof(INPUT)={n}')
    if __import__('ctypes').sizeof(__import__('ctypes').c_void_p) == 8:
        ok(n == 40, f'x64 下必须 40B，实际 {n}B')
    # 键位：keybd part 至少 24B（wVk2+wScan2+dwFlags4+time4+dwExtraInfo8）
    ok(__import__('ctypes').sizeof(wininput._KEYBDINPUT) == 24,
       f'sizeof(KEYBDINPUT)={__import__("ctypes").sizeof(wininput._KEYBDINPUT)}（应 24）')
except Exception as e:
    ok(False, f'wininput 自检异常: {e}')

# ══ 2. buff_keeper：GCD 必须 ≥ 1.5s（游戏全局冷却） ══
print('\n[2] GCD 硬约束（≥1.5s 全局冷却）')
import importlib.util

# 不直接 import buff_keeper（它会探进程/开 hwnd）。用 AST 抽常量。
import ast
src = open(os.path.join(HERE, 'buff_keeper.py'), encoding='utf-8').read()
tree = ast.parse(src)
consts = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        try:
            consts[node.targets[0].id] = ast.literal_eval(node.value)
        except Exception:
            pass
ok(consts.get('GCD', 0) >= 1.5, f'GCD={consts.get("GCD")} 必须 ≥1.5（游戏全局冷却）')
ok(consts.get('SCAN_INTERVAL', 1) <= 0.1, f'SCAN_INTERVAL={consts.get("SCAN_INTERVAL")} 应 ≤0.1s')
ok(0 < consts.get('URGENT_RATIO', 0) < 1, f'URGENT_RATIO={consts.get("URGENT_RATIO")} ∈ (0,1)（快到期续期阈值）')
ok('REFRESH_RATIO' not in consts and 'REFRESH_AT' not in consts,
   '20% 例行刷新已删（REFRESH_RATIO/REFRESH_AT 不再存在）')

# ══ 3. read_state 返回具名结构（防元组漏改） ══
print('\n[3] read_state 返回 NamedTuple（防解包漏改）')
ok('class State(NamedTuple)' in src, 'read_state 返回具名 State，而非裸元组')
_calls = src.count('= read_state()')          # 只数赋值调用，不含 def 定义行
ok(_calls == 2, f'read_state 赋值调用点应 2 处（主循环+确认窗），实际 {_calls}')
ok('st.missing' in src and 'st2.missing' in src, '两个调用点都按 .missing 属性取，不再位置解包')

# ══ 4. 调度公平轮转（防饿死） ══
print('\n[4] 调度公平轮转')
ok('_start = (ORDER.index(last_target)' in src, '存在「从上次的下一个开始」的游标轮转')
ok('last_target' in src, '维护 last_target 游标')

# ══ 5. 发键走共享层，且检查返回值 ══
print('\n[5] 发键路径')
ok('import wininput' in src, 'buff_keeper 走共享 wininput，不再各写结构体')
ok('_wi.send_vk' in src, '_send_vk 委托给 wininput.send_vk')
ok('== 1' in src or 'ensure_input_size' in src, '检查 SendInput 返回值/尺寸')

# ══ 5b. 未定义名字静态检查（2026-11-29 亲历：重构把 missing_detect 改名后漏改 4 处引用，
#        preflight 全绿但运行即 NameError 崩——AST 名字分析能抓，运行时才能抓就太晚）══
print('\n[5b] 未定义名字静态检查（NameError 预演）')
try:
    import ast as _ast
    _tree = _ast.parse(src)
    # 收集所有被绑定的名字：赋值/import/函数/类/参数/for/with/comprehension
    _defined = set(dir(__builtins__)) if not isinstance(__builtins__, dict) else set(__builtins__)
    _defined |= {'__name__', '__file__', 'self'}
    for _n in _ast.walk(_tree):
        if isinstance(_n, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
            _defined.add(_n.name)
            if hasattr(_n, 'args'):
                for _a in getattr(_n.args, 'args', []) + getattr(_n.args, 'posonlyargs', []) + \
                        getattr(_n.args, 'kwonlyargs', []):
                    _defined.add(_a.arg)
                for _a in (_n.args.vararg, _n.args.kwarg):
                    if _a:
                        _defined.add(_a.arg)
        elif isinstance(_n, _ast.Name) and isinstance(_n.ctx, (_ast.Store, _ast.Del)):
            _defined.add(_n.id)
        elif isinstance(_n, _ast.arg):
            _defined.add(_n.arg)
        elif isinstance(_n, _ast.Import):
            for _al in _n.names:
                _defined.add((_al.asname or _al.name).split('.')[0])
        elif isinstance(_n, _ast.ImportFrom):
            for _al in _n.names:
                _defined.add(_al.asname or _al.name)
        elif isinstance(_n, _ast.ExceptHandler) and _n.name:
            _defined.add(_n.name)
        elif isinstance(_n, (ast.AnnAssign,)) and isinstance(_n.target, _ast.Name):
            _defined.add(_n.target.id)
    _undefined = sorted({n.id for n in _ast.walk(_tree)
                         if isinstance(n, _ast.Name) and isinstance(n.ctx, _ast.Load)
                         and n.id not in _defined and not n.id.startswith('_ct')})
    ok(not _undefined, f'无未定义名字引用' + (f' —— 可疑: {_undefined[:8]}' if _undefined else ''))
except Exception as e:
    ok(False, f'AST 检查异常: {e}')

# ══ 5c. 续期确认判据（2026-11-29：给尸体补 buff 的根因）══
# 旧判据「target not in missing」：快到期续期本就在 present，死亡残留也在 present
# → 按键没生效也判「成功」，实测神圣之灵 5 秒补 40 次剩余却没涨。
print('\n[5c] 续期确认判据')
ok('_left_before' in src, '记录按键前剩余时间 _left_before')
ok('_now_left > _left_before + 0.5' in src, '续期成功要求剩余确实增加（而非仅 present）')
ok('if _left_before is None' in src, '真缺失与续期分别判定')
# 不该再有裸「present 即成功」的旧判据
ok("if st2.missing is not None and target not in st2.missing:\n                ok = True" not in src,
   '旧的无条件 present 即成功判据已移除')

# ══ 5d. 退避不得整体停摆（2026-11-29：6次→全员停300秒 是基于已证伪假设的遗留）══
print('\n[5d] 退避封顶')
ok('wait = 300' not in src, '无「连续6次→停300秒」的整体熔断')
ok(src.count('backoff_until[target] = time.time() + wait') >= 2, '失败只退避单个键，不冻结全部')
ok('ALL_KEYS_STOP' not in src and 'for s in ORDER:\n                    backoff_until[s]' not in src,
   '不把退避施加到所有键')
ok('min(0.3 * (2 ** (min(fail_streak, 6) - 1)), 8)' in src, '退避快重试：0.3s起、封顶8s（前台投递失败时快速重试）')
# ★2026-11-30：确认窗 0.8→1.2s。体检 §2.3 实证 0.8s 漏判真落地
# （07:12:00 心火真落地却判未确认、连打 21 次）。用常量而非裸字面量。
ok('CONFIRM_TIMEOUT = 1.2' in src, '确认窗常量 CONFIRM_TIMEOUT=1.2s（0.8s 有漏判实证，见体检 §2.3）')
ok('while time.time() - t_ok0 < 0.8' not in src, '旧 0.8s 裸字面量已移除')

# ══ 5f. 只在游戏前台才补（2026-12-01 用户定案）══
print('\n[5f] 前台门禁（只在游戏前台时补 buff，绝不抢前台）')
_pc = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'press_char')
_urgent_refs = [n for n in ast.walk(_pc) if isinstance(n, ast.Name) and n.id == 'urgent']
ok(len(_urgent_refs) == 0, f'press_char 已无 urgent 参数/引用（AST 实测 {len(_urgent_refs)} 处）')
ok('if not urgent' not in src, '旧 urgent 分流已删')
ok('sent = press_char(ch)' in src, '调用点不传 urgent（前台门禁唯一口径）')
ok('press_char(ch, urgent' not in src, '全项目无任何 urgent= 调用点（后台不再抢前台）')
_funcnames = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
ok(not ({'_focus_game', '_restore_focus'} & _funcnames),
   f'抢前台函数已整体删除（AST 函数表 {len(_funcnames)} 个，无 _focus_game/_restore_focus）')
ok('SetForegroundWindow' not in src and 'AttachThreadInput' not in src,
   '无 SetForegroundWindow/AttachThreadInput（绝不抢焦点）')
ok('main._bg_logged' in src and '游戏不在前台——暂停补挂' in src,
   '主循环前台门禁 + 进后台/回前台各打一次日志（episode 去重）')
ok('SKIP_RETRY' not in src, '例行刷新后台跳过已删（SKIP_RETRY 不再存在）')

# ══ 5g. 确认判据统一（删 20% 后只剩真缺失/续期两条路径，同一确认窗同一判据）══
print('\n[5g] 确认判据（真缺失/续期统一）')
ok('例行刷新完成' not in src, '旧的「例行刷新完成」发完即✓短路已删')
ok('续期确认（剩余' in src, '续期走确认：✓ 需读到剩余真涨')
ok('已补上' in src, '真缺失补挂确认日志（与续期分流）')
# 确认循环不得再区分 is_refresh：两种路径同一窗同一判据
ok(src.count('while time.time() - t_ok0 < CONFIRM_TIMEOUT') == 1, '确认窗统一（无例行/紧急分叉）')

# ══ 5i. 第 4 buff：暗影防护（2026-11-30 实弹探针认出 caster=976, dur=600s）══
print('\n[5i] 暗影防护接入')
_apos = chr(39)                                    # 键位是单引号，避免引号嵌套地狱
ok(('976: ("' + _apos) in src, 'KEYMAP 含暗影防护（键=单引号）')
_rsrc = open(os.path.join(HERE, 'aura_reader_v12.py'), encoding='utf-8').read()
ok('976: ' in _rsrc and '暗影防护' in _rsrc,
   'reader CASTER 表含 976（实弹探针：dur=600s，三记录同款分布）')
for _coll in ('ORDER', 'BUFF_DUR'):
    _v = consts.get(_coll)
    ok(_v is not None and 976 in _v, f'{_coll} 含 976')
ok('URGENT_LEFT = {sid: BUFF_DUR[sid] * URGENT_RATIO for sid in ORDER}' in src,
   'URGENT_LEFT 按 ORDER 推导式在位（运行时必含 976，字面量无法 AST 捕获）')
ok(('"' + _apos + '": 0xDE') in src, "键 ' 的 VK=0xDE（VK_OEM_7）")

# ══ 5h. 地图门禁 + 未确认风暴熔断（2026-11-30：跨地图反复挂 buff，00:19 实测 21 连按）══
print('\n[5h] 地图门禁 + 未确认风暴熔断')
ok('map_gate_until' in src and '疑似过地图' in src, '地图门禁：≥2 同时真缺失 → 10s 不发键等复核/sweep')
ok('map_gate_armed' in src, '门禁一次性武装（防「到期仍缺→再门禁」死循环）')
ok('if fail_streak >= 4:' in src and 'wait = 60.0' in src, '未确认风暴熔断：连续4次→60s（治从未确认成功的空按风暴）')
# ★2026-12-08 误诊修复：probe 健康（fresh+healthy）时非读图盲区，60s 长退避
#   前提不成立 → 分支回退 ≤8s 短退避（02:02:19 韧误诊实锤：probe 两次自证
#   复活，真因是友善目标吃走韧，用户裸奔 2.5min）。公式出现 3 处：投递失败、
#   未确认前 3 次、熔断分支的 probe 健康回退。
ok(src.count('wait = min(0.3 * (2 ** (min(fail_streak, 6) - 1)), 8)') == 3,
   '短退避公式三处（投递失败+未确认前3次+熔断分支 probe 健康回退）')
ok('probe 健康非读图盲区' in src, '熔断分支 probe 健康回退分支在（不再无条件 60s）')

# ══ 5e. PostMessage 发键通道（2026-11-29 后台补挂突破）══
print('\n[5e] PostMessage 发键')
ok('def post_char' in src, '有 post_char（PostMessage 通道）')
ok('PostMessageW' in src, '用 PostMessageW 直接投递按键')
ok('user32.PostMessageW.argtypes' in src, 'PostMessageW 声明 argtypes（防 HWND 截断）')
# ★2026-11-29 修正：PostMessage 后台无效（实测连发5次心火不涨）。
# ★2026-12-01 用户定案：既然如此，后台一律不发（不抢前台），只在已前台时投递。
ok('GetForegroundWindow() != hwnd' in src,
   'press_char 后台直接返回 False（只在已前台时发键）')
ok('_WM_KEYDOWN' in src and '_WM_KEYUP' in src, 'WM_KEYDOWN/UP 常量')

# ══ 5h. 风暴熔断（2026-11-30：00:08-00:25 心火 32 次连补——「确认补上」→1.6s 后
#        reader 又报缺失→真缺失路径绕过一切冷却→循环。补键治不了 reader 失明，
#        必须按节奏熔断等 sweep 重建。══
print('\n[5h] 风暴熔断（震荡检测）')
ok('OSCTT = ' in src and 'OSCHIT = ' in src and 'OSC_COOL = ' in src, '震荡熔断常量存在（OSCTT/OSCHIT/OSC_COOL）')
_osc_v = {k: v for k, v in consts.items() if k in ('OSCTT', 'OSCHIT', 'OSC_COOL')}
ok(_osc_v.get('OSCTT', 0) >= 5, f'OSCTT={_osc_v.get("OSCTT")} ≥5s（太短会把正常补挂误判为震荡）')
ok(_osc_v.get('OSC_COOL', 0) >= 90, f'OSC_COOL={_osc_v.get("OSC_COOL")} ≥90s（sweep 全堆扫约 90s，熔断必须盖过一轮）')
ok('_osc[sid] = _osc.get(sid, 0) + 1' in src, '真缺失分支有震荡计数')
ok('判 reader 失明' in src and 'OSC_COOL:.0f}s 等 sweep 重建' in src, '熔断有日志（可事后审计风暴）')
ok('_osc = {sid: 0 for sid in ORDER}' in src, '震荡计数器初始化')

# ══ 6. stdout 编码模板 ══
print('\n[6] 子进程 stdout 编码')
ok('reconfigure(encoding' in src, 'buff_keeper 有 stdout utf-8 reconfigure（GBK 崩溃坑）')
_rsrc = open(os.path.join(HERE, 'aura_reader_v12.py'), encoding='utf-8').read()
ok('reconfigure(encoding' in _rsrc, 'reader 也有（体检 §2.7：sweep/reopen 中文日志乱码）')

# ══ 7. 日志轮转 + pid 文件 + auto_recover 看护（2026-11-30，体检 §2.7/§2.8）══
print('\n[7] 日志轮转/看门狗')
ok('_RLOG_MAX' in _rsrc and 'os.replace(RLOG, RLOG' in _rsrc, 'reader 诊断日志 4MB 轮转（beat 是体量大头，只进旋转文件）')
ok("os.replace(LOG, LOG + '.1')" in src, 'keeper log() 4MB 轮转')
ok('reader.pid' in _rsrc, 'reader 写 pid 文件（auto_recover 看护用，免 cmdline 解析）')
ok('keeper.pid' in src, 'keeper 写 pid 文件')
_acsrc = open(os.path.join(HERE, 'auto_recover.py'), encoding='utf-8').read()
ok('_ensure_helpers' in _acsrc and 'reader.pid' in _acsrc, 'auto_recover 看护 reader/keeper（补盲区）')
ok('CreateToolhelp32Snapshot' in _acsrc, 'auto_recover ctypes 枚举进程（废 powershell 30s 一发）')
ok('_alive' in _acsrc, 'pid 活性检查带进程名校验（防 pid 复用误判）')

# ══ 8. reader sweep 节能改造（2026-11-30：实测 99% 单核 → 目标 <15%）══
print('\n[8] reader sweep 节能')
ok('SWEEP_KEEPALIVE = 600.0' in _rsrc, '周期保鲜 600s（原 90s 背靠背死循环）')
ok('time.sleep(2)' in _rsrc, 'worker 2s 轮询 need（按需延迟 ≤45s→≤2s）')
ok('time.sleep(SWEEP_EVERY / 2)' not in _rsrc, '旧背靠背 sleep 已删')
ok("last_done = sweep_out['done']" in _rsrc, '保鲜锄点=扫完时刻（首轮 last_done=0 立即首扫）')
ac = open(os.path.join(HERE, 'auto_recover.py'), encoding='utf-8').read() if os.path.exists(os.path.join(HERE, 'auto_recover.py')) else ''
ok('reconfigure(encoding' in ac, 'auto_recover 也有（同款坑曾二次踩）')

# ══ 5j. 死亡门禁（2026-11-30：UnitHealth/UnitIsDead 直调双双拒外，
#        唯一活路=色块网格 hp==0；fail-open 语义见 grid_dead_check docstring）══
print('\n[5j] 死亡门禁（网格 hp==0 才拦，unknown fail-open）')
ok('def grid_dead_check' in src, '有 grid_dead_check（色块死亡判据，子进程 pixelbridge once）')
_gdc = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'grid_dead_check')
_nones = [n for n in ast.walk(_gdc) if isinstance(n, ast.Return) and
          (n.value is None or (isinstance(n.value, ast.Constant) and n.value.value is None))]
ok(len(_nones) >= 2, f'grid_dead_check 内 return None ≥2 处（实测 {len(_nones)}；读不到/异常均放行）')
ok('hp == 0' in src, '死亡判据精确为 hp == 0（非 <=0/模糊）')
ok('timeout=20' in src, '子进程调用带 timeout=20（防挂死拖垮 50ms 主环）')
_mainf = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'main')
_mainsrc = ast.get_source_segment(src, _mainf) or ''
_ok_at = _mainsrc.find('grid_dead_check(_dead_cache)')
_press_at = _mainsrc.find('press_char(ch')
ok(0 < _ok_at < _press_at, f'门禁调用在按键之前（{_ok_at} < {_press_at}）')
ok('_dead_cache = {}' in _mainsrc, 'main 局部缓存 dict（死亡 10s/存活 5s 双 TTL）')
ok("os.path.join(here, '..', 'pixelbridge.py')" in src, '子进程路径指向仓库根 pixelbridge.py')

# ══ 9. 三层真值：BuffProbe 优先 + 冲突静默 + blind 整份置疑（2026-11-30 定案）══
print('\n[9] 三层真值合并（probe 赢 / 冲突静默 / blind 置疑）')
import buff_keeper as BK
import tempfile

_tdir = tempfile.mkdtemp(prefix='bk_selftest_')
_probe_path = os.path.join(_tdir, 'probe.json')
_aura_path = os.path.join(_tdir, 'aura.json')
_BK_PROBE, _BK_AURA = BK.PROBE, BK.AURA
BK.PROBE, BK.AURA = _probe_path, _aura_path

def _write_probe(d):
    json.dump(d, open(_probe_path, 'w', encoding='utf-8'), ensure_ascii=False)

def _write_aura(d):
    json.dump(d, open(_aura_path, 'w', encoding='utf-8'), ensure_ascii=False)

_now = time.time()
# ① probe 健康 → probe 赢：reader 说在身，probe 说缺 → 缺失（真被点掉）
_write_probe({'wall_ts': _now, 'fresh': True, 'healthy': True, 'err': '',
              'seen': ['真言术：韧', '神圣之灵'], 'fire': 0.0, 'spirit': 1400.0,
              'fort': 1300.0, 'shadow': 0.0, 'mana': None, 'dead': None})  # v8 语义:shadow 恒数值
_write_aura({'ts': _now, 'stale': False, 'auras': [
    {'spellId': 8914, 'end_left_ms': 500000}, {'spellId': 2791, 'end_left_ms': 1400000}],
    'present': [8914, 2791]})
BK._conflict_since.clear()
BK._conflict_since[8914] = _now - BK.PROBE_WINS_GRACE - 1   # 宽限已过
st = BK.read_state()
ok(st.missing == [8914, 976], f'probe 健康时赢：missing={st.missing}（心火真缺+shadow经seen缺）')
ok(8914 not in BK._conflict_since or time.time() - BK._conflict_since.get(8914, 0) >= BK.PROBE_WINS_GRACE,
   '宽限已过的冲突不再放行')

# ② 冲突宽限：probe 刚报缺（宽限期内）→ 按在身处理，不抢按
BK._conflict_since.clear()
BK._conflict_since[8914] = time.time()      # 刚开始冲突
st = BK.read_state()
ok(8914 not in (st.missing or []), f'宽限期内按在身处理（missing={st.missing}）')

# ③ probe fresh 但不健康（noAPI=无光环/读图/死亡）→ 静默
_write_probe({'wall_ts': _now, 'fresh': True, 'healthy': False, 'err': 'noAPI',
              'seen': [], 'fire': 0.0, 'spirit': 0.0, 'fort': 0.0, 'shadow': None,
              'mana': None, 'dead': None})
BK._unhealthy_since[0] = time.time()
st = BK.read_state()
ok(st.missing is None and BK._last_reason[0] == 'probe_unhealthy',
   f'probe 不健康 → 静默（reason={BK._last_reason[0]}）')

# ④ probe 过期 → 退回 reader
_write_probe({'wall_ts': _now - 99, 'fresh': True, 'healthy': True, 'err': '',
              'seen': [], 'fire': 0, 'spirit': 0, 'fort': 0, 'shadow': None})
st = BK.read_state()
ok(st.missing is not None and BK._last_reason[0] == 'reader', f'probe 过期 → reader（reason={BK._last_reason[0]}）')

# ⑤ reader blind → 整份置疑静默
_write_aura({'ts': _now, 'stale': False, 'blind': True, 'auras': [], 'present': []})
st = BK.read_state()
ok(st.missing is None and BK._last_reason[0] == 'reader_blind', 'reader blind → 整份置疑静默')

# ⑥ BuffProbeDB.dead 脏数据永不采用：probe 带 dead=True 但 src 无版本门 → 不置 dead
_write_probe({'wall_ts': _now, 'fresh': True, 'healthy': True, 'err': '',
              'seen': ['心灵之火'], 'fire': 500.0, 'spirit': 0.0, 'fort': 0.0,
              'shadow': None, 'mana': None, 'dead': True})
BK._conflict_since.clear()
st = BK.read_state()
ok(st.dead is False and st.missing is not None, f'无版本门的 dead=True 不生效（dead={st.dead}）')

# ⑦ BPState 解析器（版本门 v9|）
from buffprobe_live import parse_bpstate
_good = parse_bpstate('v9|12345.6|597.0|1437.9|1428.9|300.0|8600|10000|15570|16000|0|1|心灵之火;真言术：韧;')
ok(_good is not None and _good['fire'] == 597.0 and _good['dead'] is False
   and _good['combat'] is True and _good['mana'] == 8600, f'v9 串解析正确（{_good is not None}）')
ok(parse_bpstate('v8|x') is None and parse_bpstate(None) is None
   and parse_bpstate('v9|bad') is None, '坏串/旧版本串拒收')

# ⑧ 蓝量门禁：State.mana 低于 MANA_MIN 时主环不发键（源静态检查）
ok('MANA_MIN = ' in src and 'isinstance(_mana, (int, float)) and _mana < MANA_MIN' in src,
   '蓝量门禁在按键路径前（双数据源，None=dormant fail-open）')

# ⑨ pbread stride 定案：NODE_STRIDE=56，不再有裸 48 步长
_psrc = open(os.path.join(HERE, 'pbread.py'), encoding='utf-8').read()
ok('NODE_STRIDE = 56' in _psrc, 'pbread NODE_STRIDE=56（pid 39988 双表实证，48 会系统性漏读）')
ok('i * 48' not in _psrc, '旧裸 48 步长已清（PBRNextSpellID 曾因此读不到）')

# ⑩ reader 盲区/复核梯（源静态检查）
ok('for rng in (16, 64, 192)' in _rsrc, '复核梯 ±16→±64→±192MB（缺失事件低频，最坏~3s）')
ok("'blind': bool(blind_start[0])" in _rsrc, 'reader 写 blind 旗标（keeper 整份置疑）')
ok('sweep_out[\'done\'] > blind_start[0]' in _rsrc, 'blind 清除=sweep 重建完成后首轮')
ok('BLIND_FALLBACK = 180.0' in _rsrc, 'blind 180s 兕底（防 sweep 异常永久哑火）')
ok('regions_all(private_only=True)' in _rsrc, 'sweep 只扫 MEM_PRIVATE（提速，不动 41cca2c CPU 妥协）')

# ⑪b 聋 reader 静默（2026-11-30 04:25 实测：sweep 5s/0 热点，形状判据失效；
#     probe 掉线>120s 回退 reader 时不得拿 pool_empty 当真空身盲按）
ok("'swept_done': sweep_out.get('done', 0.0)" in _rsrc, 'reader 写 swept_done 时间戳')
ok("'reader_deaf'" in src and 'time.time() - _sd < 300.0' in src,
   'keeper：最近全堆扫 0 记录 → 聋静默（不盲按）')

# ⑪c 蓝量门禁双数据源（2026-11-30 增量 48：v9 BPState + 网格 MANA 格）
ok("cache['mana'] = float(m)" in src and "cache['mana_ts'] = now" in src,
   'grid_dead_check 顺手带回 MANA 格读数（10s 缓存）')
ok('_mana = st.mana' in src and "_dead_cache.get('mana')" in src,
   '蓝量门禁双源回退：BPState 优先，网格 MANA 兑底')
ok("isinstance(_mana, (int, float)) and _mana < MANA_MIN" in src,
   '蓝量门禁仅在读到数值时拦（None=dormant fail-open，/reload 前旧布局不误拦）')
ok('("MANA", (60, 120, 60))' in open(os.path.join(HERE, '..', 'pixelbridge.py'),
   encoding='utf-8').read(), 'pixelbridge CELLS 含 MANA 格（bg 与 Lua 侧 contract 同步）')

# ⑪ auto_recover 看护 probe
ok("'probe': {'pid_file': os.path.join(TOOLS, 'buffprobe.pid')" in _acsrc,
   'auto_recover 看护 buffprobe_live（同口径 pid 文件+防抖）')

# 还原路径（防后续测试读到临时文件）
BK.PROBE, BK.AURA = _BK_PROBE, _BK_AURA
BK._conflict_since.clear()
BK._unhealthy_since[0] = 0.0

print(f'\n{"="*50}')
if FAIL == 0:
    print(f'ALL PASS ({PASS} 项断言)')
    sys.exit(0)
else:
    print(f'FAILED: {FAIL} 失败 / {PASS} 通过')
    sys.exit(1)
