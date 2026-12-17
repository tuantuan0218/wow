# -*- coding: utf-8 -*-
# buffprobe_live.py — BuffProbe 真值通道（UnitAura → 内存只读 → json）
#
# ══ 为什么存在（2026-11-30 定案）══
# 内存 aura reader 的剩余时间/在场判定系统性失真（实测 pid 39988：
# 心火 reader 590s vs 真值 597s、神圣之灵 2332s vs 真值 1438s——残留/镜像记录
# 混入 max-remaining）。BuffProbe 插件（UnitAura 真值）今晚已随 auto_recover
# 重启自动加载，SavedVariables 表经 pbread 内存只读可实时读（免 /reload）。
#
# ══ 与 reader 的关系（交叉验证，非替代）══
#  - probe 健康（err=='' 且 seen 非空且 ts 推进）→ probe 赢：在场/剩余以它为准
#  - probe 降级（err=='noAPI'/stale）→ 只说明「当下无光环/读图/死亡」，不说明
#    通道坏 → 退回 reader；两源打架（probe 全缺 vs reader 4/4 present）→ keeper 静默
#  - BuffProbeDB.dead 是历史脏数据（v8 无写入方，恒 True）——**绝不读取**；
#    dead 只认 v9 BPState 版本门内字段
#
# ══ 通道 ══
# v8（当前在跑）：BuffProbeDB 表字段 fire/spirit/fort/seen/ts/err
# v9（下次 /reload 或游戏重启生效）：_G.BPState 打包字符串（版本门 v9|），
#   增 加 防护暗影剩余/mana/manamax/hp/hpmax/dead/combat
#
# 输出：tools/buffprobe_state.json（原子写）
#   {wall_ts, gt, healthy, fresh, src, fire, spirit, fort, shadow,
#    mana, manamax, hp, hpmax, dead, combat, seen[], err}
import ctypes, json, os, sys, time, struct

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

OUT = os.path.join(HERE, 'buffprobe_state.json')
LOG = os.path.join(HERE, 'buffprobe_live.log')
_LOG_MAX = 2 * 1024 * 1024
POLL = 0.5            # 轮询周期（插件 0.5s 一拍，对齐）
FRESH_TTL = 4.0       # ts 不推进超过此秒数 → fresh=False
WALL_TTL = 3.0        # json 落后墙钟超过此秒数 → keeper 视为 stale

# v8 buff 字段 → keeper 的 buff id
V8_FIELDS = {8914: 'fire', 2791: 'spirit', 19852: 'fort'}
# seen 名字 → buff id（v8 无 shadow 字段时用 seen 判在场；v9 也有字段，双保险）
SEEN_NAMES = {8914: '心灵之火', 2791: '神圣之灵', 19852: '真言术', 976: '防护暗影'}


def log(msg):
    t = time.time()
    line = f"{time.strftime('%H:%M:%S', time.localtime(t))}.{int(t % 1 * 1000):03d} {msg}"
    print(line, flush=True)
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > _LOG_MAX:
            os.replace(LOG, LOG + '.1')
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def find_wow_pid():
    """Toolhelp 直查（复用 bp_tape）。
    ★2026-12-02 23:5x 实测：psutil 偶发假阴性（同一时刻 Toolhelp/tasklist
    可见、process_iter 空枚举；非提权问题）→ 统一走 Toolhelp。
    ★旧注「ctypes Toolhelp 在 x64 Py3.14 结构错位已证伪」已被 bp_tape
    实跑推翻（I:\\Python314 x64 上枚举正常，wow_pid 命中 21996）。"""
    from bp_tape import wow_pid as _tp
    return _tp()


def parse_bpstate(s):
    """解析 BPState 打包串 → dict 或 None（版本门：v9| 或 v10|）。
    v9 格式：v9|gt|fire|spirit|fort|shadow|mana|manamax|hp|hpmax|dead|combat|seen
    v10 追加：|tseen|tgtdots（目标光环名 + DoT 三族在场位）
      tgtdots 格式 "589=1;2944=0;15286=1;"（1=在场，0=不在）
    ★向后兼容：v9 串仍然解析，tseen/tgtdots 为 None。
    """
    if not isinstance(s, str):
        return None
    if s.startswith('v12|'):
        ver = 12
    elif s.startswith('v11|'):
        ver = 11
    elif s.startswith('v10|'):
        ver = 10
    elif s.startswith('v9|'):
        ver = 9
    else:
        return None
    parts = s.split('|')
    if len(parts) < 13:
        return None
    try:
        f = [float(x) for x in parts[1:12]]
    except ValueError:
        return None
    d = {'gt': f[0], 'fire': f[1], 'spirit': f[2], 'fort': f[3],
         'shadow': f[4], 'mana': f[5], 'manamax': f[6], 'hp': f[7],
         'hpmax': f[8], 'dead': bool(f[9]), 'combat': bool(f[10]),
         'seen': parts[12], 'ver': ver,
         'tseen': None, 'tgtdots': None, 'has_target': None, 'tfilter': None}
    if ver >= 10 and len(parts) >= 15:
        d['tseen'] = parts[13]
        d['tgtdots'] = parts[14]
        # ★v10 扩展：第 16 段 hasTarget（'1'/'0'）——用于区分
        #   「无目标」与「有目标但三 DoT 全缺」（否则两者都是全 0，语义混淆）
        if len(parts) >= 16:
            d['has_target'] = (parts[15] == '1')
        # 第 17 段 tfilter：实际生效的 filter（诊断，确认哪个能读到）
        if len(parts) >= 17:
            d['tfilter'] = parts[16]
    if ver >= 11 and len(parts) >= 19:
        # ★v11 扩展：第 18/19 段敌对旗标（'1'/'0'/'?'/'-'）
        #   atk = UnitCanAttack("player","target")
        #   enm = UnitIsEnemy("player","target")
        #   '?' = pcall 失败/秘密值不可比；'-' = 无目标
        d['atk'] = parts[17]
        d['enm'] = parts[18]
    if ver >= 12 and len(parts) >= 20:
        # ★v12：第 20 段 frd = UnitIsFriend("player","target")
        #   「除了友善都需要判断」的门判据：frd!='1' → 需要判断 DoT
        d['frd'] = parts[19]
    return d


def parse_tgtdots(s):
    """'589=1;2944=0;15286=1;' → {589: True, 2944: False, 15286: True}；异常→None"""
    if not isinstance(s, str) or not s:
        return None
    out = {}
    for seg in s.split(';'):
        if not seg:
            continue
        k, sep, v = seg.partition('=')
        if not sep:
            return None
        try:
            out[int(k)] = (v == '1')
        except ValueError:
            return None
    return out or None


def normalize(rec, last_gt):
    """归一化一拍数据 → 输出 dict；附 fresh/healthy 判定。
    last_gt: 上一拍的 gt（ts）；None=首拍。"""
    now = time.time()
    out = {'wall_ts': now, 'src': rec['src'], 'gt': rec.get('gt', 0.0),
           'err': rec.get('err', ''), 'seen': rec.get('seen_list', []),
           'mana': rec.get('mana'), 'manamax': rec.get('manamax'),
           'hp': rec.get('hp'), 'hpmax': rec.get('hpmax'),
           'dead': rec.get('dead'), 'combat': rec.get('combat'),
           'fire': rec.get('fire'), 'spirit': rec.get('spirit'),
           'fort': rec.get('fort'), 'shadow': rec.get('shadow'),
           # ★2026-12-01 目标 DoT 通道（v10；v9 串下两者为 None）
           # tgtdots 的 key 统一成 str（json 会把手 int 键转 str，
           # 如果同时存在两种形态，下游 "589" vs 589 索引必错）
           'tseen': rec.get('tseen_list'),
           'tgtdots': ({str(k): v for k, v in rec['tgtdots_map'].items()}
                       if rec.get('tgtdots_map') else None),
           'has_target': rec.get('has_target'),
           'tfilter': rec.get('tfilter'),
           'atk': rec.get('atk'), 'enm': rec.get('enm'),   # ★v11 敌对旗标（v9/v10 串下 None）
           'frd': rec.get('frd'),                          # ★v12 友善旗标（旧串 None）
           'ver': rec.get('ver')}
    gt = out['gt']
    advanced = last_gt is None or gt > last_gt + 0.05   # 至少推 50ms
    out['fresh'] = bool(advanced)
    # 健康 = 扫描确实工作过：err 空且 seen 非空且 gt 在推进。
    # ★2026-12-02 回滚定案（本人当日误改，引入回归）：
    #   我曾把 len(seen)>0 去掉，理由是「无光环是合法业务状态，
    #   gt 在推进就说明插件活着」。**这个判断错了**：seen 为空有两种
    #   完全不同的含义——①玩家身上真的一个 buff 都没有（合法）；
    #   ②过地图/读图/刚复活/池重建，此刻根本读不到光环（不是合法状态，
    #   是「暂时失明」）。probe 无法区分这两者，keeper 也不能。
    #   去掉这个条件后，②场景被当成「四个 buff 全没了」→ keeper 盲补
    #   → 连续未确认风暴（05:24 实测：4 个 buff 同时缺失 → 连补连失败）。
    #   原判据是**安全护栏**：读不到就静默，代价是 keeper 日志会刷
    #   ⏸/▶（纯噪音，无害）。**噪音换安全，这个交易必须做。**
    #   若日后要消除噪音，正确位置在 keeper 的日志去重，不是拆这里的护栏。
    out['healthy'] = (out['err'] == '' and len(out['seen']) > 0 and out['fresh'])
    return out, gt


def poll_once(gr, last_gt=None):
    """读一拍 → (归一化 dict 或 None, 原始gt)。gr 为 GlobalReader。
    last_gt：上一拍 gt，用于 fresh 判定（None=首拍，视为新鲜）。"""
    # ① BPState 优先：打包串（一个 TString 读，最稳）；v9/v10 均支持
    try:
        bp = gr.read_string('BPState')
        if bp:
            d = parse_bpstate(bp)
            if d:
                names = [n for n in d['seen'].split(';') if n]
                tnames = ([n for n in d['tseen'].split(';') if n]
                          if d.get('tseen') else None)
                tgtdots = parse_tgtdots(d.get('tgtdots'))
                rec = {'src': 'BPState', 'gt': d['gt'], 'err': '',
                       'seen_list': names, 'fire': d['fire'], 'spirit': d['spirit'],
                       'fort': d['fort'], 'shadow': d['shadow'], 'mana': d['mana'],
                       'manamax': d['manamax'], 'hp': d['hp'], 'hpmax': d['hpmax'],
                       'dead': d['dead'], 'combat': d['combat'],
                       'ver': d.get('ver'), 'tseen_list': tnames,
                       'tgtdots_map': tgtdots,
                       'has_target': d.get('has_target'),
                       'tfilter': d.get('tfilter'),
                       'atk': d.get('atk'), 'enm': d.get('enm'),
                       'frd': d.get('frd')}
                return normalize(rec, last_gt)
    except Exception:
        pass
    # ② v8 兜底：BuffProbeDB 表字段（shadow 只能经 seen 判在场，无剩余）
    try:
        d = gr.read_table_fields('BuffProbeDB')
        if d is None:
            return None, None
        names = [n for n in (d.get('seen') or '').split(';') if n]
        rec = {'src': 'BuffProbeDB', 'gt': float(d.get('ts') or 0.0),
               'err': d.get('err') if isinstance(d.get('err'), str) else 'bad',
               'seen_list': names,
               'fire': d.get('fire') if isinstance(d.get('fire'), float) else 0.0,
               'spirit': d.get('spirit') if isinstance(d.get('spirit'), float) else 0.0,
               'fort': d.get('fort') if isinstance(d.get('fort'), float) else 0.0,
               # ★dead 只认 BPState；BuffProbeDB.dead 是脏数据，恒置 None
               'shadow': 600.0 if '防护暗影' in names else 0.0,
               'mana': None, 'manamax': None, 'hp': None, 'hpmax': None,
               'dead': None, 'combat': None}
        return normalize(rec, last_gt)
    except Exception:
        return None, None


def write_atomic(obj):
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)
    for _ in range(10):
        try:
            os.replace(tmp, OUT)
            return True
        except OSError:
            time.sleep(0.02)
    return False


def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    t0 = time.time()
    from pbread import GlobalReader
    gr = None
    pid = 0
    last_gt = None
    fail_streak = 0
    bp_none_streak = 0
    bp_rebuild_rounds = 0
    log(f'buffprobe_live start')
    try:
        with open(os.path.join(HERE, 'buffprobe.pid'), 'w') as f:
            f.write(str(os.getpid()))
    except Exception:
        pass
    while time.time() - t0 < dur:
        try:
            cur = find_wow_pid()
            if not cur:
                # 游戏不在：写 fresh=False 的空拍（消费方会视为不可用）
                write_atomic({'wall_ts': time.time(), 'src': 'none', 'gt': 0.0,
                              'fresh': False, 'healthy': False, 'err': 'no_game',
                              'seen': [], 'fire': 0, 'spirit': 0, 'fort': 0,
                              'shadow': 0, 'mana': None, 'manamax': None,
                              'hp': None, 'hpmax': None, 'dead': None,
                              'combat': None})
                last_gt = None
                time.sleep(2)
                continue
            if gr is None or cur != pid:
                pid = cur
                gr = GlobalReader(pid)
                last_gt = None
                # ★2026-12-13：L=None 守卫（同 cd_channel main 的处理）——
                #   登录竞速期 GlobalReader 可能建在 L=None 上，poll_once 会
                #   抛 TypeError 且 fail_streak 永久累计刷屏。不缓存这个
                #   reader，下一拍重新 attach，恢复后自愈。
                if not gr.L:
                    log(f'GlobalReader pid={pid} L=None → 丢弃，下拍重 attach')
                    gr = None
                    time.sleep(POLL)
                    continue
                # ★2026-12-03 诊断：首建后立刻试读 BPState，区分「建时就读不到」
                try:
                    _probe = gr.read_string('BPState')
                    log(f'首读 BPState = {(_probe or "<None>")[:40]!r}')
                except Exception as _e:
                    log(f'首读 BPState 异常 {_e!r}')
            rec, gt = poll_once(gr, last_gt)
            if rec is None:
                fail_streak += 1
                if fail_streak == 1 or fail_streak % 20 == 0:
                    log(f'× 读取失败（连续{fail_streak}）——L 变化/读图？')
                # ★2026-12-10：pbread.find_L 修复缓存泄漏后，refresh 恢复
                #   「L 变才清缓存」语义；此处读失败必须显式清缓存，不能
                #   再依赖旧的 refresh=恒清空（/reload 同 L 会卡 nil）。
                try:
                    gr._cache.clear()
                except Exception:
                    pass
                gr.refresh()          # reload/换角色后 L 换槽，重定位
                time.sleep(POLL)
                continue
            fail_streak = 0
            last_gt = gt
            write_atomic(rec)
            # ★换代盲区修复（2026-12-03）：/reload 后旧 reader 的 BPState 路径
            # 读 nil（不算异常→ poll_once 落 BuffProbeDB 兜底→ rec 非 None→
            # 永不 refresh）。连 5 拍非 BPState 源 → 强制重定位 L 槽。
            # （BuffProbe 未加载的老 v8 环境会周期性 refresh，幂等无害）
            if rec.get('src') != 'BPState':
                bp_none_streak += 1
                if bp_none_streak >= 5:
                    # ★2026-12-03 实战：/reload 后 refresh() 往往救不回来
                    # （find_L 可能仍返回旧死 Lua state）。升级为：连续 2 轮
                    # 清缓存+refresh 仍非 BPState → gr=None，下拍整轮重建。
                    if bp_rebuild_rounds >= 2:
                        log('BPState 重建2轮仍不读回 → gr=None 整轮重建')
                        gr = None
                        bp_rebuild_rounds = 0
                    else:
                        log('BPState 连续5拍不可读（/reload 换代？）→ 清缓存+refresh')
                        try:
                            gr._cache.clear()
                        except Exception:
                            pass
                        gr.refresh()
                        bp_rebuild_rounds += 1
                    bp_none_streak = 0
            else:
                bp_none_streak = 0
                bp_rebuild_rounds = 0
        except Exception as e:
            log(f'loop-err {e!r}')
            gr = None
            time.sleep(2)
        time.sleep(POLL)
    log('buffprobe_live exit')


if __name__ == '__main__':
    main()
