"""战斗 / 目标 / 痛 —— 三行输出，只回答「在不在」。

用法：
    python tools/pain_now.py          # 单次
    python tools/pain_now.py -w 20    # 连看 20 秒

输出只有三个判定：
    战斗中？   有目标？   痛在身？

判据来源（全部 pbread 只读内存，不依赖插件 reload）：
  · 战斗中   ← BPState v9/v10 第 12 段 combat（Lua: pcall(UnitAffectingCombat,"player")）
  · 有目标   ← BPState v10 第 16 段 hasTarget（Lua: pcall(UnitExists,"target")）
               v9 旧串无此段 → 回退用 PBRNextSpellID!=0 作旁证
  · 痛在身   ← PBRDotSecs 前 2 位（PBRotate 的 dotState 回执账）> 0

为什么痛用回执账：战斗游戏中 C_UnitAuras 对 target 的 debuff 封读
（2026-12-01 实测：账 22→19→16→13s 稳定递减，同期 UnitAura 读 0 条），
内存直扫目标 debuff 需先定位目标 AuraContainer（另一工程），且全堆扫
67s >> 痛 23s，实时不可行。脱战时游戏放开读取，可用 oocVerify 校正。

退出码：0=痛在身  2=痛不在  3=无法判定（脱战/无目标/通道坏）
"""
import argparse
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')

# PBRDotSecs 三位段：00-99 秒
SEG = (('痛', 0, 2), ('瘟疫', 2, 4), ('拥抱', 4, 6))


def wow_pid():
    try:
        import psutil
    except ImportError:
        return 0
    for p in psutil.process_iter(['name']):
        try:
            if (p.info['name'] or '').lower() == 'wow.exe':
                return p.pid
        except Exception:
            continue
    return 0


def parse_bpstate(s):
    """→ dict 或 None。兼容 v9(13段) / v10(15段) / v10.1(16段) / v10.2(17段)。"""
    if not isinstance(s, str):
        return None
    p = s.split('|')
    if len(p) < 13 or p[0] not in ('v9', 'v10'):
        return None
    try:
        f = [float(x) for x in p[1:12]]
    except ValueError:
        return None
    d = {'ver': 9 if p[0] == 'v9' else 10,
         'gt': f[0], 'dead': bool(f[9]), 'combat': bool(f[10]),
         'hp': f[7], 'hpmax': f[8], 'mana': f[5],
         'has_target': None}
    if d['ver'] >= 10 and len(p) >= 16:
        # ★健全性校验：hasTarget 只可能是 '0'/'1'。中间 reload 过不同版本
        # 插件时段位可能错开（p[15] 可能是别的字段）——宁可不可判（None）
        # 也不要误判成「有目标」，后者会让人相信一个假的 DoT 判定。
        raw = p[15]
        if raw in ('0', '1'):
            d['has_target'] = (raw == '1')
        else:
            d['has_target'] = None      # 段位不明 → 不可判
    return d


def parse_dotsecs(s):
    """'PPLLDD' → (痛, 瘟疫, 拥抱) 或 None。"""
    if not isinstance(s, str) or len(s) != 6 or not s.isdigit():
        return None
    return int(s[0:2]), int(s[2:4]), int(s[4:6])


def snap(gr):
    try:
        bp = parse_bpstate(gr.read_string('BPState'))
        dts = parse_dotsecs(gr.read_string('PBRDotSecs'))
        nxt = gr.read_number('PBRNextSpellID')
    except Exception as e:
        return {'err': f'读取异常: {e}'}
    return {'bp': bp, 'trio': dts, 'next': nxt, 'err': ''}


def judge(r):
    """→ (状态字符串, 战斗, 有目标, 痛在身或None, 说明)"""
    if r.get('err'):
        return 'CHANNEL_ERR', None, None, None, r['err']
    bp, trio = r['bp'], r['trio']
    if bp is None:
        return 'NO_BPSTATE', None, None, None, 'BPState 不可用（插件未加载）'
    if bp['dead']:
        return 'DEAD', bp['combat'], bp.get('has_target'), None, '角色已死亡'
    # 有目标：v10 用 hasTarget；v9 回退用 next!=0 旁证
    if bp.get('has_target') is not None:
        has_t = bp['has_target']
        has_t_src = 'BPState.hasTarget'
    else:
        has_t = (r['next'] not in (0, None))
        has_t_src = 'PBRNextSpellID 旁证（v9 无 hasTarget 段）'
    pain = None
    if trio is not None:
        pain = trio[0] > 0
    note = ''
    # ★2026-12-01 修 bug：脱战/无目标时必须把 pain 置 None（不可判）。
    # 原实现只加 note 不置 None，脱战时拿 oocVerify 清账前的残留值当结论
    # → 假阳性（实测：combat=0 却报「痛: 在身」）。
    if not bp['combat']:
        pain = None
        note = ('脱战：痛账被 oocVerify 清空/残留，不可信——'
                '此时应看 UnitAura（脱战可读）')
    elif not has_t:
        pain = None
        note = '战斗中但无目标 → 痛判定无意义'
    elif trio is None:
        pain = None
        note = 'PBRDotSecs 读不到（PBRotate 未加载）'
    return 'OK', bp['combat'], has_t, pain, note + f'  [目标判定源: {has_t_src}]'


def show(r, st, combat, has_t, pain, note):
    def yn(v, yes='是', no='否'):
        return '?' if v is None else (yes if v else no)
    print(f"[{time.strftime('%H:%M:%S')}] "
          f"战斗中: {yn(combat, '是', '否'):<3} "
          f"有目标: {yn(has_t, '有', '无'):<3} "
          f"痛: {yn(pain, '在身', '不在')}")
    if r.get('bp'):
        bp = r['bp']
        extra = f"  hp={bp['hp']:.0f}/{bp['hpmax']:.0f} mana={bp['mana']:.0f}"
        if r['trio']:
            t = r['trio']
            extra += f"  账: 痛{t[0]}s 瘟{t[1]}s 拥{t[2]}s"
        print('        ' + extra)
    if note:
        print('        ' + note)


def main():
    ap = argparse.ArgumentParser(description='战斗中 / 有目标 / 痛在身')
    ap.add_argument('-w', '--watch', type=float, default=0)
    ap.add_argument('-i', '--interval', type=float, default=2.0)
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 3
    from pbread import GlobalReader
    gr = GlobalReader(pid)
    print(f'[INFO] Wow pid={pid}（pbread 只读内存）')

    def once():
        r = snap(gr)
        st, combat, has_t, pain, note = judge(r)
        show(r, st, combat, has_t, pain, note)
        return st, combat, has_t, pain

    if args.watch <= 0:
        st, combat, has_t, pain = once()
        if st != 'OK':
            return 3
        if not combat or not has_t:
            return 3
        return 0 if pain else 2

    t0 = time.time()
    while time.time() - t0 < args.watch:
        once()
        time.sleep(args.interval)
    return 0


if __name__ == '__main__':
    sys.exit(main())
