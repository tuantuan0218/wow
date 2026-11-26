# -*- coding: utf-8 -*-
# unlocker.py — 解锁器产线 CLI：一次会话 arm → 多次 call → 会话尾 disarm
#
# ══ 定位 ══
# 把 2026-11-25/26 的活体实验链（flash_tap.py arm → call → disarm）封装成
# 一条命令可用的施法 API。**不重写 flash_tap.py**——它的单命令流程是实战验证过的
# （v4.5 壳四连零崩溃 + 1006 落地实锤），本脚本只用 subprocess 编排它，
# state 通过 flash_tap_state.json 交接（flash_tap.py 的既有设计）。
#
# ══ 施法原理（一句话）══
# 偷梁换柱：把 strfind 闭包的 c.f 闪改成 shellcode 页，游戏自己 precallC 分发命中
# 哨兵帧（FlashTapDriver v2.9 每帧 pcall(strfind, SENT, SENT)）时，shellcode 改写
# 本次已盖章 CallInfo 的 func 槽为 CastSpellByID 闭包、栈上重写参数，直调其 c.f，
# eax 原样返回 precall，poscall 正常收算。窗口 ~21ms，每次 call 后立即还原。
#
# ══ 三条安全纪律（血泪教训，勿省）══
# 1) 靶必须先过 wowtap_precheck 且判 OK（实测白名单）：
#    GetGameTime 是禁飞靶——体内 div-trap @rva 0x1D61CF9（70959 实测；71139 上
#    该 rva 作废）在混淆控制流里，静态顺序解码看不见，实测必炸（SECURITY-CODE 340）。
#    ★2026-11-26：客户端已自动更新 70959→71139，全部硬编码 rva 作废，
#    本文件所有 rva 改从 tools/build_anchors.json 按当前 build 动态取，缺项=拒写。
# 战斗态门禁：fail-closed（读不到 = 未知 = 拒施法，除非 --force）
#   数据源：pixelbridge.py once 解出的 COMBAT 色块（CONTRACT.md 第 4 格）
#   实测限制：CAL_MISSING（钟点被飞行/UI 遮挡、游戏不在前台用 mss 抳不到）
#   → values=null → 判「未知」→ 拒绝施法。绝不允许 fail-open：
#   最需要门禁的时刻（玩家在打）恰恰是色块最可能读不到的時刻。
#   已知事故：2026-11-25 在用户 40% 血打 41 精英时施法插 GCD（用户随后阵亡）。
# 3) 每次 call 成功 → keymux.stamp()，让 pixelbridge 的 gcdleft 门知道这个真 GCD。
#
# ══ 页泄漏说明（刻意取舍）══
# 每次 arm 在游戏内 VirtualAllocEx 一页 4KB 存放 shellcode + cmd block，会话结束
# **不 VirtualFreeEx**：call 窗口内该页上有正在执行的帧与返回地址，释放即踩页 AV。
# 泄漏量 = 4KB/会话，进程生命周期内随游戏重启自然回收。接受该代价。
#
# ══ 用法 ══
#   python unlocker.py <pid> check                     # 环境体检（L/驱动/白名单/state）
#   python unlocker.py <pid> arm                       # 开 patch 窗口（会话开始）
#   python unlocker.py <pid> cast <spellId>            # 施法一次（内部确保已 arm）
#   python unlocker.py <pid> cast-d <spellId>          # 决策驱动施法（跳过战斗门禁，
#                                                      #   仅限 PBRotate 决策源路径）
#   python unlocker.py <pid> buff                      # 脱战补 buff（心火/韧/神圣）
#   python unlocker.py <pid> verify                    # 零副作用验证靶 strlen --keep
#   python unlocker.py <pid> run "<lua_code>"         # RunScript 万能执行器（v4.6
#                                                      string 通道，任意 Lua 游戏内执行）
#   python unlocker.py <pid> disarm                    # 关窗口（会话结束）
#   python unlocker.py <pid> session --spells 1006 2791 # 一次会话批量施法后自动 disarm
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
FT = os.path.join(HERE, 'flash_tap.py')
STATE = os.path.join(HERE, 'flash_tap_state.json')
PRECHECK = os.path.join(HERE, 'wowtap_precheck.py')
sys.path.insert(0, HERE)

# 脱战补给清单（spellId, 名字）——顺序即优先级
BUFF_PLAN = [(1006, '心灵之火'), (2791, '真言术：韧'), (14818, '神圣之灵')]

# ══ 锚点动态来源（71139 事件后：禁止硬编码 rva）══
# 所有 cf rva 从 tools/build_anchors.json 当前 build 条目取；缺项 = None = 拒写。
# build 变更需重派生锚点——见 HANDOFF 增量 38。
_ANCHORS_CACHE = None


def current_build():
    """当前 Wow.exe FileVersion；读不到返回 None（勿猜）"""
    try:
        import check_build
        return check_build.exe_version()
    except Exception as ee:
        print(f'[!!] 当前 build 读取失败: {ee}')
        return None


def current_anchors():
    """当前 build 的锚点档案条目 dict；未知 build / 读取失败 = {}（一切 rva 缺失）"""
    global _ANCHORS_CACHE
    if _ANCHORS_CACHE is None:
        try:
            ver = current_build()
            prof = json.load(open(os.path.join(HERE, 'build_anchors.json'), encoding='utf-8'))
            _ANCHORS_CACHE = (prof.get(ver) or {}) if ver else {}
        except Exception as ee:
            print(f'[!!] 锚点档案读取失败: {ee}')
            _ANCHORS_CACHE = {}
    return _ANCHORS_CACHE


def anchor_rva(key):
    """取锚点 rva（int）；未派生/未知 build 返回 None（调用方必须拒写）"""
    v = current_anchors().get(key)
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        try:
            return int(v, 16)
        except ValueError:
            return None
    return None


def precheck_json(pid, name):
    """跑 wowtap_precheck --json <name>，返回结构化 rows（list[dict]）。

    只读 @@JSON@@ 字段，不解析人类可读文本——杜绝「白名单按旧 rva 命中、
    匹配串按新 rva 拼」的两层文本耦合。quiet=True（不把 @@JSON@@ 打给用户）。
    解析失败 = precheck 输出格式异常，返回 [] 并打印区分性报错（勿与 NOT-FOUND 混淆）。
    precheck 退出码语义：0=OK 可产线 / 2=RISK或UNVERIFIED / 3=NOT-FOUND（非致命）。
    """
    r = py(PRECHECK, str(pid), name, '--json', quiet=True)
    raw = (r.stdout or '')
    for line in raw.splitlines():
        if line.startswith('@@JSON@@'):
            try:
                return json.loads(line[len('@@JSON@@'):])
            except Exception:
                break
    print('[!!] precheck --json 输出格式异常（未找到 @@JSON@@ 行）——'
          'precheck 可能崩了，勿当 NOT-FOUND 处理')
    print(raw[-800:])
    return []


def run(cmd, timeout=180, quiet=False):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                       encoding='utf-8', errors='replace', cwd=HERE)
    if not quiet:
        out = (r.stdout or '').strip()
        if out:
            print(out)
        if r.returncode != 0 and (r.stderr or '').strip():
            print('[stderr]', (r.stderr or '').strip()[-800:])
    return r


def py(*args, **kw):
    return run([sys.executable, *args], **kw)


def load_state():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except Exception:
        return None


def stale_state(pid):
    """按 HANDOFF 规矩处理 stale state：pid 不匹配 → 直接删（旧地址写新进程=灾难）；
    同一 pid 不同 build 也删（pid 可能被复用且 build 已变——71139 事件同款灾难）"""
    st = load_state()
    if not st:
        return None
    if st.get('pid') != pid:
        print(f'[!] state 属于旧 pid {st.get("pid")}（当前 {pid}）——直接删除'
              f'（地址已失效，勿对新进程 disarm）')
        os.remove(STATE)
        return None
    ver = current_build()
    if ver and st.get('build') != ver:
        print(f'[!] state 属于旧 build {st.get("build")}（当前 {ver}）——直接删除'
              f'（rva/L 全部随 build 作废）')
        os.remove(STATE)
        return None
    return st


def proc_alive(pid):
    import ctypes, ctypes.wintypes as wt
    k32 = ctypes.WinDLL('kernel32')
    k32.OpenProcess.restype = ctypes.c_void_p
    h = k32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = wt.DWORD(0)
    k32.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
    return code.value == 259


def latest_dump():
    """alive 判据 = Errors/ 最新 dump（GetExitCodeProcess/截图/Responding 三次误读教训）"""
    d = r'D:\World of Warcraft\_forever_\Errors'
    try:
        files = [f for f in os.listdir(d) if f.endswith('.txt')]
        if not files:
            return None
        files.sort(key=lambda f: os.path.getmtime(os.path.join(d, f)), reverse=True)
        f = files[0]
        return f, os.path.getmtime(os.path.join(d, f))
    except Exception:
        return None


def check(pid):
    print(f'=== 环境体检 pid={pid} ===')
    alive = proc_alive(pid)
    print(f'进程存活: {alive}')
    if not alive:
        return False
    d = latest_dump()
    if d:
        print(f'最新 crash report: {d[0]}  ({time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(d[1]))})')
    st = load_state()
    if st:
        print(f'state: pid={st.get("pid")} L={st.get("L", 0):#x} '
              f'tap={st.get("tap_closure", 0):#x} '
              f'{"（属于旧 pid，需删）" if st.get("pid") != pid else ""}')
    else:
        print('state: 无（未 arm）')
    r = py(PRECHECK, str(pid), 'CastSpellByID', quiet=True)
    wrap = anchor_rva('castspellbyid_wrapper')
    ok = wrap is not None and f'cf_rva={wrap:#x}' in (r.stdout or '') and '→ OK' in (r.stdout or '')
    if wrap is None:
        print('[!] 当前 build 未派生 castspellbyid_wrapper 锚点——build 变更需重派生，见 HANDOFF 增量 38')
    print(f'施法靶预检: {"OK（白名单实测过）" if ok else "未通过——见 wowtap_precheck 输出"}')
    if not ok:
        print((r.stdout or '')[-1500:])
    return ok


def ensure_arm(pid):
    """会话内 arm 一次；已有有效 state 则复用（不重复 arm：每次 arm 泄 4KB 页 + 多开探测窗）"""
    st = stale_state(pid)
    if st:
        print(f'[=] 复用现有 state（L={st.get("L", 0):#x}）')
        return st
    print('[+] arm 开始（探测哨兵活跃帧 + 挂 tap，约 10~40s）')
    r = py(FT, str(pid), 'arm', timeout=200)
    if 'arm 完成' not in (r.stdout or ''):
        raise SystemExit('[!!] arm 失败——见上方输出')
    st = load_state()
    # flash_tap 不写 build 字段——由 unlocker 补写（不改产线 flash_tap）
    if st and not st.get('build'):
        ver = current_build()
        if ver:
            st['build'] = ver
            json.dump(st, open(STATE, 'w', encoding='utf-8'), indent=1)
    return st


def cast_once(pid, spell_id, argmode=None, force=False, cast_clo=None, gate=True):
    """施法一次。返回 True=通道干净返回。

    cast_clo: 可传入已解析的闭包地址，避免重复 gt 走查（78 万次内存读，重活）。
    若为 None 则本次自行解析一次（门禁预检 + 闭包解析合并为一次调用）。

    gate: True=走战斗门禁（fail-closed，盲补 buff 等无决策路径必须用）
          False=跳过战斗门禁 —— **仅限决策驱动路径**（pbrotate_tap）：
                决策源 _G.PBRNextSpellID != 0 已由 PBRotate 在游戏内用
                UnitAffectingCombat 判定过（PBRotate.lua:726：脱战/无目标/
                目标死则导出 0），比外部截屏判战斗更准。色块读不到
                （CAL_MISSING）也不再是阻塞。
    """
    if cast_clo is None:
        # 一次预检同时完成「白名单门禁」与「闭包地址解析」，不跑两遍 gt 走查
        wrap = anchor_rva('castspellbyid_wrapper')
        if wrap is None:
            raise SystemExit('[!!] 当前 build 未派生 castspellbyid_wrapper 锚点——'
                             'build 变更需重派生锚点，见 HANDOFF 增量 38')
        r = py(PRECHECK, str(pid), 'CastSpellByID', quiet=True)
        out = r.stdout or ''
        if '→ OK' not in out:
            raise SystemExit('[!!] CastSpellByID 靶未过预检，拒绝施法（见 wowtap_precheck.py）')
        cast_clo = None
        for line in out.splitlines():
            if f'cf_rva={wrap:#x}' in line and 'clo=0x' in line:
                cast_clo = int(line.split('clo=')[1].split()[0], 16)
                break
        if not cast_clo:
            raise SystemExit(f'[!!] 找不到 CastSpellByID 包装器闭包（期望 c.f rva={wrap:#x}）')
    if gate:
        # 战斗门禁（fail-closed）：读不到色块 = 未知 = 拒
        state = read_combat(pid)
        if state == 'combat' and not force:
            print('[!] COMBAT=1（战斗中）——拒绝施法。真需强行插队请加 --force')
            return False
        if state == 'unknown' and not force:
            print('[!] 战斗态未知（色块读不到：CAL_MISSING / 游戏不在前台）——fail-closed 拒绝施法。')
            print('    确认已脱战后可加 --force 放行')
            return False
        print(f'[=] 战斗门禁: {state}')
    else:
        print('[=] 战斗门禁: 跳过（决策驱动，PBRotate 内部已判 inCombat）')
    ensure_arm(pid)
    print(f'[+] cast {spell_id} → closure={cast_clo:#x}')
    r = py(FT, str(pid), 'call', str(spell_id), hex(cast_clo), timeout=60)
    out = r.stdout or ''
    ok = 'stage=0x21' in out and 'errcode=0x0' in out
    # 每次 cast 后确认进程还在 + 无新 dump（真 GCD 已进去，必须让 keymux 知情）
    if ok:
        try:
            import keymux
            keymux.stamp()
        except Exception:
            pass
    if not proc_alive(pid):
        print('[!!] 进程已死——读最新 dump 定因')
        d = latest_dump()
        if d:
            print(f'     {d[0]}')
        return False
    if ok:
        print(f'[OK] cast {spell_id} 干净返回')
    else:
        print(f'[!] cast {spell_id} 未干净返回（stage 见上）')
    return ok


def find_cast_closure(pid, st=None):
    """走 gt 找 CastSpellByID 包装器闭包。以 precheck 实际输出为准（clo + → OK），
    锚点 rva 只作交叉校验：漂移时打警告（提示更新 build_anchors.json），不硬匹配。

    注意：这是一次全 gt 走查（重活）。调用方应优先复用 cast_once 的合并预检结果。
    """
    r = py(PRECHECK, str(pid), 'CastSpellByID', quiet=True)
    wrap = anchor_rva('castspellbyid_wrapper')
    best = None
    for line in (r.stdout or '').splitlines():
        if 'clo=0x' not in line or 'cf_rva=' not in line:
            continue
        clo = int(line.split('clo=')[1].split()[0], 16)
        try:
            rva = int(line.split('cf_rva=')[1].split()[0], 16)
        except (ValueError, IndexError):
            continue
        if '→ OK' in line:
            if wrap is None or rva == wrap:
                return clo
            best = clo
    if best is not None:
        print(f'[!] 预检 OK 闭包的 c.f rva 与档案不符（漂移）——请核实后更新 '
              f'build_anchors.json（档案 {wrap}）')
        return best
    if wrap is None:
        print('[!] 当前 build 未派生 castspellbyid_wrapper 锚点——见 HANDOFF 增量 38')
    return None


def read_combat(pid=None):
    """读 COMBAT 色块。→ 'combat' / 'ooc' / 'unknown'

    fail-closed 设计：任何读不到/解析失败一律 'unknown'（调用方应拒施法）。
    数据源：pixelbridge.py once（PrintWindow 截屏 → CAL 校准 → 4x3 格解码）。
    """
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'pixelbridge.py'), 'once'],
                           capture_output=True, text=True, timeout=30,
                           encoding='utf-8', errors='replace',
                           cwd=os.path.dirname(HERE))
        out = (r.stdout or '').strip()
        # 取最后一行 JSON（前面可能有 DeprecationWarning）
        js = None
        for line in reversed(out.splitlines()):
            line = line.strip()
            if line.startswith('{') and line.endswith('}'):
                js = json.loads(line)
                break
        if not js:
            return 'unknown'
        vals = js.get('values')
        if not vals:
            return 'unknown'          # CAL_MISSING 等：不猜
        v = vals.get('COMBAT')
        if v == '1':
            return 'combat'
        if v == '0':
            return 'ooc'
        return 'unknown'
    except Exception:
        return 'unknown'


def op_buff(pid, force=False):
    """脱战补 buff：会话内 arm 一次，逐个 cast，**结束必 disarm**（try/finally）"""
    print('=== 补 buff ===')
    print('[!] 战斗门禁 fail-closed：色块读不到即拒施法（需 --force 才放行）')
    ok_count = 0
    try:
        # 一次性解析闭包，所有 buff 复用（不重复 gt 走查）
        cast_clo = find_cast_closure(pid)
        if not cast_clo:
            raise SystemExit('[!!] CastSpellByID 闭包未找到（角色未进世界？）')
        for sid, nm in BUFF_PLAN:
            print(f'--- {nm} ({sid}) ---')
            try:
                if cast_once(pid, sid, force=force, cast_clo=cast_clo):
                    ok_count += 1
            except SystemExit as e:
                print(str(e))
                break
            time.sleep(1.2)     # 给 GCD 留余量，避免连插
    finally:
        print('--- 会话收尾：disarm ---')
        op_disarm(pid)
    print(f'=== 补 buff 完成 {ok_count}/{len(BUFF_PLAN)} ===')
    return ok_count


def op_verify(pid):
    """零副作用验证靶：strlen --keep（哨兵自己的 (SENT,SENT)，返回 8）。结束必 disarm。"""
    print('=== 验证靶 strlen --keep（零游戏副作用）===')
    ok = False
    try:
        ensure_arm(pid)
        r = py(PRECHECK, str(pid), 'strlen', quiet=True)
        if '→ OK' not in (r.stdout or ''):
            print('[!!] strlen 未过预检')
            return False
        sl = anchor_rva('strlen_cf')
        clo, rva_hit = None, None
        for line in (r.stdout or '').splitlines():
            if '→ OK' in line and 'clo=0x' in line and 'cf_rva=' in line:
                clo = int(line.split('clo=')[1].split()[0], 16)
                rva_hit = int(line.split('cf_rva=')[1].split()[0], 16)
                break
        if clo and sl is not None and rva_hit != sl:
            print(f'[!] strlen c.f rva 漂移：实测 {rva_hit:#x} vs 档案 {sl:#x}——'
                  f'请核实后更新 build_anchors.json')
        if not clo:
            print('[!!] strlen 闭包未找到或未过预检'
                  + ('（rva 漂移=需重派生，勿误读为机制坏）' if sl is None else ''))
            return False
        r = py(FT, str(pid), 'call', '0', hex(clo), '--keep', timeout=60)
        out = r.stdout or ''
        ok = 'stage=0x21' in out and 'res0=8' in out
        print(f'[{"OK" if ok else "FAIL"}] strlen 验证 '
              f'{"通过（全链：swap→直调→poscall→回读→还原）" if ok else "未通过"}')
    finally:
        print('--- 会话收尾：disarm ---')
        op_disarm(pid)
    return ok


def op_run(pid, lua_code, force=False):
    """RunScript 万能执行器（v4.6 string 通道）：在游戏内执行任意 Lua。

    RunScript 内部 loadstring+pcall 自带保护（HANDOFF 增量 6），抛错不炸进程。
    施法仍走 cast（白名单直调更快更稳）；run 用于施法之外的一切控制：
    写全局 / 读状态导出 / 移动 / 目标 / 界面操作。
    通道：flash_tap call --str → shellcode argmode=3 → RunScript(源码 TString)。
    """
    print(f'=== RunScript: {lua_code[:80]!r} ===')
    rs = anchor_rva('runscript_cf')
    # 门2 封禁（2026-11-27，两个登录窗口的代价）：RunScript 是带门2 的受保护靶
    # ——入口校验「调用者返回地址 ∈ .text」，shellcode 直 call 必炸 Security
    # Crash 340（同点复现 ×2：0x12fdfce，HANDOFF 增量 39）。--force 也不放行；
    # 破解方案（cave trampoline）设计验证完备前此靶禁触。
    _ba = json.load(open(os.path.join(HERE, 'build_anchors.json'), encoding='utf-8'))
    import check_build as _ckb
    _ver = _ckb.exe_version() or ''
    _prot = (_ba.get(_ver, {}).get('door2_protected') or [])
    _hit = {hex(int(x, 16)) for x in _prot}
    if rs is not None and hex(rs) in _hit:
        raise SystemExit(
            f'[!!] RunScript (c.f rva {rs:#x}) 在 door2_protected 封禁名单——\n'
            f'     shellcode 直调 = Security Crash 340（两次实测，勿再裸打）。\n'
            f'     解锁路径 = cave trampoline 设计（HANDOFF 增量 39）+ 施法走 cast。')
    r = py(PRECHECK, str(pid), 'RunScript', quiet=True)
    out = r.stdout or ''
    clo, rva_hit = None, None
    for line in out.splitlines():
        if 'clo=0x' in line and 'cf_rva=' in line:
            clo = int(line.split('clo=')[1].split()[0], 16)
            try:
                rva_hit = int(line.split('cf_rva=')[1].split()[0], 16)
            except (ValueError, IndexError):
                rva_hit = None
            break
    if clo and rs is not None and rva_hit is not None and rva_hit != rs:
        print(f'[!] RunScript c.f rva 漂移：实测 {rva_hit:#x} vs 档案 {rs:#x}——'
              f'请核实后更新 build_anchors.json')
    if not clo:
        raise SystemExit('[!!] RunScript 闭包未找到（未进世界 / rva 漂移——看预检输出；'
                         'build 变更需重派生，见 HANDOFF 增量 38）')
    if '→ OK' not in out and not force:
        print('[!!] RunScript 靶未入实测白名单（UNVERIFIED）。')
        print('     首次活体验证请加 --force（RunScript 自带 pcall 保护）')
        print('     建议首验代码: FTD_TEST=42 → 成功后 pbread 读 FTD_TEST 应=42 → 入册')
        raise SystemExit(1)
    ensure_arm(pid)
    print(f'[+] run → RunScript closure={clo:#x}')
    r = py(FT, str(pid), 'call', lua_code, hex(clo), '--str', timeout=60)
    out = r.stdout or ''
    ok = 'stage=0x21' in out and 'errcode=0x0' in out
    if not proc_alive(pid):
        print('[!!] 进程已死——读最新 dump 定因')
        d = latest_dump()
        if d:
            print(f'     {d[0]}')
        return False
    print(f'[{"OK" if ok else "!"}] RunScript {"干净返回" if ok else "未干净返回（stage 见上）"}')
    return ok


def op_disarm(pid):
    st = load_state()
    if not st:
        print('[=] 无 state，无需 disarm')
        return True
    if st.get('pid') != pid:
        print(f'[!] state 属于旧 pid {st.get("pid")}——只删文件，不对当前进程写内存')
        os.remove(STATE)
        return True
    r = py(FT, str(pid), 'disarm', timeout=60)
    return '已还原' in (r.stdout or '')


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    pid = int(sys.argv[1])
    cmd = sys.argv[2]
    rest = sys.argv[3:]
    raw = rest                   # run 需要原始 argv（Lua 代码可含 -- 注释片段）
    force = '--force' in rest
    rest = [a for a in rest if not a.startswith('--')]

    # ══ build 门禁（2026-11-26 71139 事件后新增）══
    # 写入路径全部过门禁；check（预检本就该在未知 build 上跑）与 disarm
    # （build 变了也必须允许收尾还原，否则残留 patch 没人清）例外。
    # fail-closed：锚点未派生齐 = 拒写，宁拦勿炸。
    _WRITE_CMDS = {'arm', 'cast', 'cast-d', 'buff', 'run', 'verify', 'session'}
    if cmd in _WRITE_CMDS:
        import check_build
        _rc = check_build.main()
        if _rc != 0:
            print('[!!] build 门禁未通过 → 拒绝写入类命令（check/disarm 仍可用）')
            print('     处置：见 tools/build_anchors.json 与 HANDOFF 增量 38 重派生清单')
            return _rc

    if cmd == 'check':
        return 0 if check(pid) else 1
    if cmd == 'arm':
        ensure_arm(pid)
        return 0
    if cmd == 'cast':
        assert rest, 'cast 需要 spellId'
        try:
            return 0 if cast_once(pid, int(rest[0], 0), force=force) else 1
        finally:
            print('--- 会话收尾：disarm ---')
            op_disarm(pid)
    if cmd == 'cast-d':
        # 决策驱动施法：跳过战斗门禁（PBRotate 已判 inCombat），供 pbrotate_tap 复用
        assert rest, 'cast-d 需要 spellId'
        try:
            return 0 if cast_once(pid, int(rest[0], 0), force=force,
                                  gate=False) else 1
        finally:
            print('--- 会话收尾：disarm ---')
            op_disarm(pid)
    if cmd == 'buff':
        op_buff(pid, force=force)
        return 0
    if cmd == 'verify':
        return 0 if op_verify(pid) else 1
    if cmd == 'run':
        # 万能执行器：Lua 代码为单个 argv（raw 保留 -- 片段，不过滤）
        assert raw, 'run 需要 Lua 代码'
        try:
            return 0 if op_run(pid, raw[0], force=force) else 1
        finally:
            print('--- 会话收尾：disarm ---')
            op_disarm(pid)
    if cmd == 'disarm':
        return 0 if op_disarm(pid) else 1
    if cmd == 'session':
        spells = [int(x, 0) for x in rest]
        print(f'=== 会话: arm → cast {spells} → disarm ===')
        try:
            ensure_arm(pid)
            for s in spells:
                cast_once(pid, s, force=force)
                time.sleep(1.2)
        finally:
            op_disarm(pid)
        return 0
    print(f'未知命令 {cmd}')
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main())
