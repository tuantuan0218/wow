"""目标 DoT 判定器 —— 直读 PBRotate 回执账（pbread 内存只读通道，无截屏）。

用法（游戏内给目标挂 DoT 时跑）：
    python tools/dot_check.py            # 单拍
    python tools/dot_check.py -w 20      # 连续盯 20 秒（观察递减/刷新）

判据来源与边界（2026-11-30 交接）：
  · `_G.PBRDotSecs` = PBRotate dotState 回执账，格式 "PPLLDD" 6 位：
      前 2 位 = 痛(589) 剩余秒，中 2 = 瘟疫(2944)，后 2 = 拥抱(15286)
    记法：SUCCEEDED 回执写 exp，纯减法零 API；脱战 oocVerify 清账。
  · `_G.PBRNextSpellID`：0 = 当前不该打技能（脱战/无目标/目标已死）。
  · `_G.BPState` v9：含 combat / dead / seen，用来给 0 值定性。

★三种全 0 必须区分（勿机械读成"目标没 DoT"）：
    ① 脱战 / 无目标 / 目标已死 → PBRNextSpellID=0，账被清 → 0 是正常的
    ② 战斗且有目标但三 DoT 全掉 → 0 是账无记录，**倾向真缺失但不等于铁证**
    ③ PBRotate 未加载 → PBRDotSecs 不存在（lua:688 置 nil），非 "000000"

★★置信度警告（勿把此工具当铁证）：
  PBRDotSecs 是 PBRotate 的**回执账**（SUCCEEDED 回执写 exp、纯减法），
  宁可说「账里有/无未过期记录」，不等于「目标身上实际有没有」。已知失真源：
    · 刚 /reload、刚接手、刚换目标 → 账是空的，读出来必然三缺（lua:316 换目标清旗标、
      lua:1040 脱战清 dotStateBy）
    · 战斗中 C_UnitAuras 的 spellId 是 secret（铁律一）→ ReadPlayerDebuffs 返回 nil，
      **无法在战斗中取第二来源交叉验证**（lua:902-911）
    · 只有脱战瞬间 oocVerify 能把账与光环真值对齐（lua:941-944 present[]）
  因此本工具在战斗中给出的是「PBRotate 决策视角下的 DoT 状态」——它对"auto 该不该打"
  是权威（这就是 decide 的输入），对"目标身上到底有没有"是**高估缺失**的近似。
  要铁证：脱战后看 oocState（pain/plague/embrace 在/缺）或等下一拍 oocVerify 对账。

退出码：0=可判（战斗且有目标），2=不可判（脱战/无目标），1=通道异常。
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

DOT_BASE = (589, 2944, 15286)
DOT_NAME = ('痛', '瘟疫', '拥抱')
DOT_FULL = {'痛': '暗言术：痛', '瘟疫': '噬灵瘟疫', '拥抱': '吸血鬼拥抱'}


def wow_pid():
    """Toolhelp 直查 Wow.exe（bp_tape 同款）。
    ★2026-12-02 23:5x 实测：psutil 偶发假阴性（同一时刻 Toolhelp/tasklist
    可见、process_iter 空枚举）→ dot_check/bp_tape 已弃用 psutil。"""
    from bp_tape import wow_pid as _tp
    return _tp()


def parse_dotsecs(s):
    """'PPLLDD' → (痛, 瘟疫, 拥抱) 或 None。不足 6 位 = 通道异常。"""
    if not isinstance(s, str) or len(s) != 6 or not s.isdigit():
        return None
    return int(s[0:2]), int(s[2:4]), int(s[4:6])


def bpstate_fields(s):
    """解析 BPState → dict 或 None。
    ★复用 buffprobe_live.parse_bpstate（防两处漂移，仓已踩过此坑：
      pixelbridge.parse_dotsecs 的教训，verify_dot 已归档 archive/tools_probes/retired_20261209/）。
      支持 v9 与 v10；v10 额外带 tseen / tgtdots / has_target。
    """
    try:
        from buffprobe_live import parse_bpstate
    except ImportError:
        return None
    d = parse_bpstate(s)
    if not d:
        return None
    return {'gt': d['gt'], 'mana': d['mana'], 'hp': d['hp'],
            'hpmax': d['hpmax'], 'dead': d['dead'], 'combat': d['combat'],
            'seen': [n for n in (d['seen'] or '').split(';') if n],
            'ver': d.get('ver'), 'tgtdots': d.get('tgtdots'),
            'tseen': d.get('tseen'), 'has_target': d.get('has_target'),
            'tfilter': d.get('tfilter'),
            'atk': d.get('atk'), 'enm': d.get('enm')}  # v11 敌对旗标（旧格式 None）


def sample(gr):
    """读一拍 → dict（含 abort 原因）。
    ★目标 DoT 直接读 BPState 原串解析（不经 buffprobe_state.json 往返），
      避免 json int→str 键序列化陷阱；json 那份保持只服务 keeper 既有字段。
    """
    try:
        nxt = gr.read_number('PBRNextSpellID')
        dts = gr.read_string('PBRDotSecs')
        bp = bpstate_fields(gr.read_string('BPState'))
    except Exception as e:
        return {'err': f'读取异常: {e}'}
    trio = parse_dotsecs(dts)
    r = {'next': nxt, 'dotsecs_raw': dts, 'trio': trio, 'bp': bp, 'err': ''}
    if trio is None:
        # '000000' 是合法值；None 才算异常（不存在/长度不对 = PBRotate 没导出）
        r['err'] = ('PBRDotSecs 不存在（PBRotate 未加载/被禁用）'
                    if dts is None else f'PBRDotSecs 格式异常: {dts!r}')
    return r


def should_judge_target(bp):
    """★用户定案（2026-12-03）：「除了友善 都需要判断」。

    门判据 = 非友善（frd != '1'），**不是** enm=='1'。理由：
      · 友善（队友/NPC/绿名）→ 跳过，不该给队友上 DoT；
      · 其余全部判断：敌对红名、中立黄名、可攻击非敌对、脱战后 enm 掉0 的原怪；
      · 若拿 enm=='1' 当门，脱战瞬间 enm 掉 0 → 误判为「友善」→ 漏补 DoT。

    → (bool 需要判断, str 理由)
    v11 串（无 frd 段）→ 回退 enm 启发式，理由标注 legacy。
    """
    if not bp:
        return False, '无 BPState'
    ht = bp.get('has_target')
    if ht is False:
        return False, '无目标'
    frd = bp.get('frd')
    if frd == '-':
        return False, '无目标（旗标="-"）'
    if frd == '1':
        return False, '友善目标（跳过，不上 DoT）'
    if frd in ('0',):
        return True, '非友善 → 需判断'
    if frd == '?':
        return True, 'frd 读取失败(secret) → 保守判断'
    # v11 串或旧数据：无 frd 段，回退 enm 启发式
    enm = bp.get('enm')
    if enm == '1':
        return True, 'legacy: enm=1 敌对'
    if enm == '0':
        return False, 'legacy: enm=0（无法区分友善/中立，建议 v12）'
    return False, f'legacy: frd/enm 不可用（frd={frd} enm={enm}）'


def target_dots(bp):
    """→ (状态, {589: bool, 2944: bool, 15286: bool} 或 None)
    状态：'no_target' = 无目标（不可判，非全缺）
         'ok'        = 有目标，三位布尔有效
         'no_channel'= v9 插件/无 tgtdots 段（不可判）
    ★区分「无目标」与「有目标但三 DoT 全缺」——两者都是全 0，语义完全不同。
    """
    if not bp:
        return 'no_channel', None
    raw = bp.get('tgtdots')
    if not isinstance(raw, str) or not raw:
        return 'no_channel', None
    try:
        from buffprobe_live import parse_tgtdots
    except ImportError:
        return 'no_channel', None
    m = parse_tgtdots(raw)
    if not m:
        return 'no_channel', None
    ht = bp.get('has_target')
    if ht is False:
        return 'no_target', m
    if ht is None:
        # v10 早期版（15 段，无 has_target）：无法区分，保守当有目标处理
        return 'ok', m
    return 'ok', m


def probe_context(bp):
    """解读 tseen/tfilter 的三义（防把 ERR 当真值、防 tfilter=0 误定性）。
    → ('err', [诊断串])  ：阶梯读 aura 时 pcall 抛错——本次 tgtdots 不可作真值
      ('read', [名], code)：确实读到 N 条 debuff（tfilter=1/2）
      ('empty', None, None)：有目标但两种 filter 均读到 0 条（可能真无 debuff，
                            也可能是本服拒绝 filter；tfilter 仍为 '0'）
      ('unknown', None, None)：无 tseen 段（v9/15 段）或无目标未试
    ★注意：tfilter='1' 不保证成功——阶梯里 pcall ERR 也会写 code=1；
      必须结合 tseen 的 [ERR:] 前缀判断（Lua 侧只设 code 不区分成功/ERR）。
    """
    if not bp:
        return 'unknown', None, None
    tseen = bp.get('tseen')
    # bpstate_fields 直接透传 parse_bpstate 的原始字符串；
    # poll_once 的 list 归一化只存在于 buffprobe_live 主链，不在此路径。
    if isinstance(tseen, str):
        tseen = [s for s in tseen.split(';') if s]
    if not isinstance(tseen, list):
        return 'unknown', None, None
    errs = [s for s in tseen if isinstance(s, str) and s.startswith('[ERR:')]
    if errs:
        return 'err', errs, None
    names = [s for s in tseen if isinstance(s, str) and s and not s.startswith('[ERR:')]
    if names:
        return 'read', names, bp.get('tfilter')
    return 'empty', None, bp.get('tfilter')


def classify(r):
    """→ (状态标签, 是否可判 DoT, 说明)。核心：给三种全 0 定性。"""
    if r['err']:
        return 'CHANNEL_DEAD', False, r['err']
    bp = r['bp']
    if bp is None:
        return 'NO_BPSTATE', False, 'BPState v9 不可用（v8 插件/未 /reload）'
    if bp['dead']:
        return 'DEAD', False, '角色已死——DoT 账无意义'
    if not bp['combat']:
        return 'OOC', False, f"脱战（combat=0）——账被 oocVerify 清空，全 0 属正常"
    if r['next'] == 0:
        return 'NO_TARGET', False, ('战斗中但 PBRNextSpellID=0 → 无目标/目标已死/'
                                    'GCD 中，账不可判')
    return 'JUDGEABLE', True, '战斗且有目标——以下读数可判'


def render(r):
    trio, bp = r['trio'], r['bp']
    line = f"[{time.strftime('%H:%M:%S')}] next={r['next']!s:<6} dotsecs={r['dotsecs_raw']}"
    if bp:
        line += (f"  combat={int(bp['combat'])} dead={int(bp['dead'])} "
                 f"hp={bp['hp']:.0f}/{bp['hpmax']:.0f} mana={bp['mana']:.0f}")
    if trio:
        line += '  → ' + '  '.join(
            f'{n}={v:2d}s' for n, v in zip(DOT_NAME, trio))
    tm_state, tm = target_dots(bp)
    if tm_state == 'ok' and tm:
        line += '  目标DoT[' + ''.join(
            ('1' if tm.get(b) else '0') for b in DOT_BASE) + ']'
    elif tm_state == 'no_target':
        line += '  目标DoT[无目标]'
    return line


def report(r, okay):
    trio = r['trio']
    if not okay:
        print(f'  ⏸ 不可判（{r.get("why", "")}）')
        return
    tm_state, tm = target_dots(r['bp'])
    if tm_state == 'no_target':
        print('  ── 目标 DoT 在场：无目标 ──')
        print('  （没有选中任何目标，Not「目标身上没有 DoT」）\n')
    elif tm_state == 'no_channel':
        print('  ── 目标 DoT 在场：不可判 ──')
        print('  （BPState 无 tgtdots 段 = v9 插件，需 /reload 加载 v10）\n')
    else:
        ctx_state, ctx, tf = probe_context(r['bp'])
        if ctx_state == 'err':
            print('  ── 目标 DoT 在场：不可判（光环读取抛错）──')
            for e in ctx[:4]:
                print(f'  [ERR] {e}')
            print('  （此时 tgtdots 是失败样本，不是「目标无 DoT」）')
            print('  ★2026-12-03 定案：战斗中光环通道全死，真值走回执账（见下）\n')
        else:
            label = '（filter=1 HARMFUL|PLAYER）' if tf == '1' else (
                    '（filter=2 裸 HARMFUL）' if tf == '2' else
                    '（filter=0 两种均读到 0 条）')
            print(f'  ── 目标 DoT 在场（游戏 UnitAura 真值，BPState v10）{label} ──')
            for base, n in zip(DOT_BASE, DOT_NAME):
                mark = '✓ 在场' if tm.get(base) else '✗ 不在身'
                print(f'  {mark}  {DOT_FULL[n]}')
            if ctx_state == 'empty' and tf == '0':
                print('  ⚠ 此样本无法区分「真无 debuff」与「本服拒绝 filter」；'
                      '阶梯定案需带 debuff 样本（tfilter=1/2）')
            print('  （真值通道，无剩余秒：铁律一禁读 expirationTime）\n')
    print('  ── DoT 剩余秒（PBRotate 回执账口径 = 战斗中真值，2026-12-03 定案）──')
    bp = r['bp'] or {}
    atk, enm, frd = bp.get('atk'), bp.get('enm'), bp.get('frd')
    judge, why = should_judge_target(bp)
    if bp.get('has_target'):
        print(f'  目标门：frd={frd} enm={enm} atk={atk} → '
              f'{"✓ " if judge else "✗ "}{why}')
    missing = []
    for n, v in zip(DOT_NAME, trio):
        if v > 0:
            print(f'  ✓ {DOT_FULL[n]:<10} 账有记录，剩 {v:2d}s')
        else:
            print(f'  ✗ {DOT_FULL[n]:<10} 账无未过期记录')
            missing.append(DOT_FULL[n])
    if missing:
        print(f'  → 账缺 {"、".join(missing)}（decide 会据此补；'
              f'≠目标必无，见文件头置信度说明）')
    else:
        print('  → 三 DoT 账内均在身')


def main():
    ap = argparse.ArgumentParser(description='目标 DoT 判定（pbread 只读通道）')
    ap.add_argument('-w', '--watch', type=float, default=0,
                    help='连续观察秒数（默认单拍）')
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    print(f'[INFO] Wow pid={pid}  通道=pbread 只读内存')

    if args.watch <= 0:
        r = sample(gr)
        state, okay, why = classify(r)
        r['why'] = why
        print(render(r))
        print(f'  [状态] {state}')
        report(r, okay)
        return 0 if okay else (1 if state == 'CHANNEL_DEAD' else 2)

    t0 = time.time()
    judgeable = 0
    total = 0
    while time.time() - t0 < args.watch:
        r = sample(gr)
        state, okay, why = classify(r)
        r['why'] = why
        total += 1
        if okay:
            judgeable += 1
        print(render(r) + f'  [{state}]')
        if okay and r['trio']:
            report(r, True)
        time.sleep(1)
    print(f'\n[INFO] 采样 {total} 拍，可判 {judgeable} 拍')
    if judgeable == 0:
        print('[WARN] 全程不可判——先给目标上 DoT（战斗中）再跑，或确认 PBRotate 已加载')
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
