# -*- coding: utf-8 -*-
# cd_channel.py — CD 真值 provider（2026-12-06 71309 定案）
# 数据源 = 插件成品串（pbread GT 直读，每拍微秒级）：
#   PBSWDCD(灭) / PBSTARCD(星辰碎片) / PBMBCD(震爆)：3 位十进制剩余秒
#     000=可放  999=机密不可判  "--"/"-"=未解析  NNN=剩余秒（998=封顶）
#     边沿实证（_cdv_sample 2026-12-06）：001→000 落地并停留，事件不吞。
#   PBRDotSecs：6 位 = 痛(589)|瘟疫(2944)|拥抱(15286) 各 2 位剩余秒
#     （PBRotate.lua:842 权威段序，回执账纯减法；插件禁用时全局为 nil）
# 输出 = tools/cd_mem.json（spells 形状兼容 auto_rotator：只依赖 left）。
# ★取代 cd_mem_dbl：堆扫描/冷扫/纪元/rep≥2 整链退役——FPS 卡顿源消失，
#   纪元问题连根消失（不再需要 GetTime 换算，left 就是插件算好的剩余秒）。
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from pbread import GlobalReader

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'cd_mem.json')
STOP = os.path.join(HERE, 'cd_channel.stop')
PROBE = os.path.join(HERE, 'buffprobe_state.json')

CD_STRS = {'灭': 'PBSWDCD', '星辰碎片': 'PBSTARCD', '震爆': 'PBMBCD'}

# ★2026-12-07 真值锚：当前页 pos7 槽位 → 技能（SLOTDUMP 实证）。
#   PBCT v2（castts-28）导出 "slot=N;st=..;dur=..;rem=.."，翻到哪页报谁；
#   槽位+剩余同串原子导出，不会跨 tick 错位记错人。
SLOT_TO_SPELL = {7: '灭', 19: '瘟疫', 31: '拥抱', 43: '震爆', 55: '星辰碎片'}


def parse_pbct(raw):
    """PBCT v2（castts-28）"slot=N;st=..;dur=..;rem=.." → (slot, rem_ms) / None。
    旧格式 "dur=X,rem=Y"（无槽位）→ (None, rem)。不可解析 → None。"""
    if not raw:
        return None
    if 'slot=' in raw:
        d = {}
        for kv in raw.split(';'):
            if '=' in kv:
                k, v = kv.split('=', 1)
                try:
                    d[k] = float(v)
                except ValueError:
                    return None
        if 'rem' not in d:
            return None
        return int(d.get('slot', 0)), int(d['rem'])
    # 旧格式兼容（castts-27 及以前）：第二值当 rem（只做 veto 语义，不进真值锚）
    if raw.startswith('dur='):
        try:
            parts = raw.replace('dur=', '').replace('rem=', '').split(',')
            _du, _rem = float(parts[0]), float(parts[1])
            if _du > 0 and _rem > 0:
                return None, int(_rem)
        except Exception:
            return None
    return None


def parse_cd3(v):
    """3 位 CD 串 → left 秒 / None（不可判）。
    ★2026-12-07：998 从「当 left」改为 None——实测它是封顶哨兵（PixelBridge
    `if sec > 998 then sec = 998 end`），战斗中 998↔000 抖动会让 rotator 把
    998→000 当「CD 刚转好」疯狂假翻页（用户实测：技能早冷却好了还在按）。
    真 CD 倒数永不超 31s，998 必非真实剩余——归入不可判，与 999 同类。"""
    if v is None:
        return None
    v = str(v)
    if v in ('999', '998', '--', '-'):
        return None
    if v.isdigit() and len(v) == 3:
        return int(v)
    return None


def parse_dotsecs(v):
    """PBRDotSecs 6 位 → (痛, 瘟疫, 拥抱) left 秒 / None。"""
    if v is None:
        return None, None, None
    v = str(v)
    if not (v.isdigit() and len(v) == 6):
        return None, None, None
    return int(v[0:2]), int(v[2:4]), int(v[4:6])


def probe_combat():
    try:
        with open(PROBE, encoding='utf-8') as f:
            st = json.load(f)
        if time.time() - st.get('wall_ts', 0) > 5:
            return None
        return bool(st.get('combat'))
    except Exception:
        return None

# 缺失键负缓存窗口（秒），★按战斗态分档（2026-12-13 实测两次迭代）：
#   脱战：5 键（PBRGCDLEFT/PBMBFAIL/PBUIERR/PBRMBCAST/PBRMBCD_LEARN）恒 None，
#     且每次都是 2.1-2.4s 全表走查（不是只慢首次）→ 合计 ~11s/拍。固定短 TTL
#     （3s）撑不住：单拍 11s > TTL，每拍全部重新走查，cd_mem 龄仍 10.1s。
#   战斗：这些键会陆续出现（PBRMBCAST 在首次心爆后才有），缓存太久会丢回执增量
#     并让缺键重新出现时滞后 → 战斗期用短 TTL（10s）把对账延迟上限压住。
#   另配两处 _MISS_CACHE.clear()：战斗边沿 False→True、GlobalReader 重建。
_MISS_TTL_IDLE = 60.0
_MISS_TTL_COMBAT = 10.0
_MISS_TTL = _MISS_TTL_IDLE      # 当前生效值（main 按战斗态切换；测试读它）
_MISS_CACHE = {}    # key -> ts（只记 None；非 None 命中走 pbread 自身缓存）


# 只对这些「实测确认脱战恒 None」的键启用负缓存。其余键（PBCT/PBRDotSecs/
# PBCDPROBE/PBAPINAMES/PBSLOTMAP/PBRNextSpellID/PBRWhy/PBVER/CD_STRS）战斗中
# 必须每拍读真值：它们单读 0.05-0.6s 且能命中 pbread 缓存，若因一次瞬时失败
# 被锁进负缓存，会让 CD 真值整段空白（比慢更糟）。
_NEG_KEYS = frozenset({'PBRGCDLEFT', 'PBMBFAIL', 'PBUIERR',
                       'PBRMBCAST', 'PBRMBCD_LEARN'})
LOG_PATH = os.path.join(HERE, '_prod_logs', 'cd_channel.log')
_LOG_MAX = 20 * 1024 * 1024   # 超过 20MB 轮转（保留一份 .1，不累积）


def _maybe_rotate_log():
    """★2026-12-13：日志体积上限。>20MB 时把 cd_channel.log 换名为 .1
    （覆盖旧 .1，不无限累积）。可生效的前提=本文件句柄不被长持：
    _StdoutToLog 每次写入都 open/append/close，deploy_prod 对本组件的
    stdout 重定向指向 console.log（见 START 表），不持有本文件。"""
    if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > _LOG_MAX:
        os.replace(LOG_PATH, LOG_PATH + '.1')


class _StdoutToLog:
    """★2026-12-13：cd_channel 自持日志文件（替代 deploy stdout 重定向）。
    每次写入 open-append-close：无长持句柄 → 轮转改名可行；写频 0.25s/拍
    （且仅变化时打印），开关文件开销可忽略。print(..., flush=True) 原样兼容。"""

    def write(self, s):
        try:
            with open(LOG_PATH, 'a', encoding='utf-8', errors='replace') as f:
                f.write(s)
            _maybe_rotate_log()
        except OSError:
            pass   # 磁盘/权限异常不打日志（打了也没去处），下拍再试

    def flush(self):
        pass


def _brief(v, n=80):
    """★2026-12-13 日志瘦身：PBAPINAMES（几 KB API 名单）/PBSLOTMAP（长
    slot 映射串）只截断入日志。取截断而非剔除：前 80 字符保留内容指纹，
    能判断「键是否变化/是否为 None/空串」，又不吃掉几 KB/拍。"""
    if not isinstance(v, str) or len(v) <= n:
        return v
    return f'{v[:n]}…(len={len(v)})'


def _rs(gr, key):
    """read_string + 缺失键负缓存。

    脱战实测（2026-12-13 pid 37192）：PBRGCDLEFT/PBMBFAIL/PBUIERR/PBRMBCAST/
    PBRMBCD_LEARN 五键每次都是 None 且单读 2.1-2.4s（miss→全表走查），
    合计 11s+ → cd_channel 拍 20s → cd_mem 超 dot_autopress 新鲜门 →
    全链回退 pbread 慢路径（SLOW-decomp 20s 根因）。None 负缓存 60s 后
    脱战每拍 ~0.6s；键从无到有最多延迟一个 TTL（战斗边沿清缓存兜住）。"""
    if key not in _NEG_KEYS:
        return gr.read_string(key)
    now = time.time()
    if _MISS_CACHE.get(key, 0) and now - _MISS_CACHE[key] < _MISS_TTL:
        return None
    v = gr.read_string(key)
    if v is None:
        _MISS_CACHE[key] = now
    else:
        _MISS_CACHE.pop(key, None)
    return v


def _rn(gr, key):
    if key not in _NEG_KEYS:
        return gr.read_number(key)
    now = time.time()
    if _MISS_CACHE.get(key, 0) and now - _MISS_CACHE[key] < _MISS_TTL:
        return None
    v = gr.read_number(key)
    if v is None:
        _MISS_CACHE[key] = now
    else:
        _MISS_CACHE.pop(key, None)
    return v

def main():
    if os.path.exists(STOP):
        os.remove(STOP)
    gr = None
    pid = 0
    last_sig = None
    last_cb = None
    truth = {}          # ★真值锚 {技能: {rem_ms, ts}}——当前页帧真值记账
    cb_state = None        # 去抖后的战斗态（对外唯一真值）
    cb_last_true = 0.0     # 最后一次 combat=True 的墙钟（战斗尾迹锚）
    last_change = time.time()
    last_refresh = 0.0
    main._last_ver = None   # ★reload 自愈 v2：PBVER 比对基线
    sys.stdout = _StdoutToLog()   # 自持日志文件（轮转前提：句柄不长持）
    print('[cd_channel] 成品串 provider 启动（0.25s/拍；停=新建 cd_channel.stop）', flush=True)
    _prev_cb = False       # 上一拍战斗态（战斗边沿清负缓存用；纯局部变量）
    while True:
        if os.path.exists(STOP):
            print('[cd_channel] stop 文件在 → 退出', flush=True)
            return
        try:
            if gr is None:
                from bp_tape import wow_pid as _find_wow_pid
                pid = _find_wow_pid()
                if not pid:
                    _fails = getattr(main, '_fails', 0) + 1
                    main._fails = _fails
                    if _fails % 5 == 1:
                        print('[cd_channel] find wow fail ×' + str(_fails), flush=True)
                    time.sleep(2)
                    continue
                main._fails = 0
                gr = GlobalReader(pid)
                _MISS_CACHE.clear()   # ★句柄重建（/reload、换进程）→ 负缓存作废
                print(f'[cd_channel] attach pid={pid} L={gr.L:#x}' if gr.L else f'[cd_channel] attach pid={pid} L=None', flush=True)
                if not gr.L:
                    gr = None
                    time.sleep(2)
                    continue
            spells = {}
            raws = {}
            for nm, key in CD_STRS.items():
                raw = _rs(gr, key)
                raws[nm] = raw
                left = parse_cd3(raw)
                spells[nm] = {'left': left,
                              'ready': (left is not None and left == 0),
                              'src': key,
                              'seen': time.time()}
            pain, plague, embrace = parse_dotsecs(_rs(gr, 'PBRDotSecs'))
            spells['瘟疫'] = {'left': plague, 'ready': (plague == 0),
                             'src': 'PBRDotSecs[2:4]', 'seen': time.time()}
            spells['拥抱'] = {'left': embrace, 'ready': (embrace == 0),
                             'src': 'PBRDotSecs[4:6]', 'seen': time.time()}
            spells['痛'] = {'left': pain, 'ready': (pain == 0),
                            'src': 'PBRDotSecs[0:2]', 'seen': time.time()}
            # ★2026-12-07 帧真值：ActionButton7Cooldown 直读（当前页 pos7 的
            #   真实剩余 ms，战斗中不遮罩）。PBCT v2：slot+rem 同串原子导出。
            _fr = None
            pbct = _rs(gr, 'PBCT')
            _pbct_slot = None
            _pbct = parse_pbct(pbct)
            if _pbct is not None:
                _pbct_slot, _fr = _pbct
            # ★真值锚记账：当前页帧真值 → 对应技能（rem>0 才记；rem=0 无持锚价值）
            if _pbct_slot in SLOT_TO_SPELL and _fr is not None and _fr > 0:
                truth[SLOT_TO_SPELL[_pbct_slot]] = {'rem_ms': _fr, 'ts': time.time()}
            # ★2026-12-12 03:3x GCD 换源：PBRGCDLEFT（PBRotate 干净帧）优先，
            #   PBGCD（PixelBridge，USCS 污染下恒 000）兜底
            gcd_raw = _rs(gr, 'PBRGCDLEFT') or gr.read_string('PBGCD')
            gcd = int(gcd_raw) if gcd_raw and str(gcd_raw).isdigit() and len(str(gcd_raw)) == 3 else None
            # ★2026-12-07 战斗尾迹 5s + stale 保持：
            #   combat 来源 = UnitAffectingCombat("player")（BuffProbe L75）——
            #   切目标后 2s 没施法没挨打，玩家战斗标志【合法掉落】（实测
            #   05:55:44-46 闪 False 2s 而 SWD 仍在倒数），不是读毛刺。
            #   规则：True 立即接受并记尾迹锚；False 需距最后 True ≥5s 才接受
            #   （战斗尾迹，覆盖毛刺与合法掉落）；None(stale)→保持上次值。
            cb_raw = probe_combat()
            if cb_raw is None:
                cb = cb_state
            elif cb_raw:
                cb_state = True
                cb_last_true = time.time()
                cb = True
            else:
                if cb_state is None:
                    cb_state = False
                    cb = False
                elif time.time() - cb_last_true > 5.0:
                    cb_state = False
                    cb = False
                else:
                    cb = True   # 尾迹保持
            # ★2026-12-13：战斗边沿 False→True 清缺失键负缓存——开战首拍立即
            #   重读（诊断键 PBRMBCAST/PBMBFAIL/PBUIERR/PBRGCDLEFT 战斗中才出现），
            #   不把脱战期间的 60s 负缓存带进战斗。
            if cb and not _prev_cb:
                _MISS_CACHE.clear()
            _prev_cb = cb
            # ★战斗态分档 TTL：战斗期 10s（对账延迟有界），脱战 60s（零走查）
            globals()['_MISS_TTL'] = _MISS_TTL_COMBAT if cb else _MISS_TTL_IDLE
            # ★castts-31 诊断通道：心爆失败/客户端报错/OOC 真 CD/施法回执。
            #   变化即随 sig 打印（一场战斗即可拿到 MB 落空的具体拒绝原因）。
            # ★castts-34 诊断键 nil 防卡：reload 瞬间读到 nil 会被 _cache 锁死
            #   （05:30 实战 PROBE 全程 None、OOC 又正常实锤）。诊断键读到 None
            #   → 清该键缓存重读一次（仅诊断键，高频 CD 键保持原语义）。
            _diag = {}
            for _dk in ('PBMBFAIL', 'PBUIERR', 'PBCDPROBE', 'PBAPINAMES', 'PBSLOTMAP'):
                _v = _rs(gr, _dk)
                # ★2026-12-13：负缓存键（PBMBFAIL/PBUIERR）不得走这条特例重读——
                #   它们脱战恒 None，每拍重读 = 每拍多一次 2.2s 全表走查，把
                #   负缓存的意义全部抵消。特例只保留给确实会出现的诊断键。
                if (_v is None and _dk not in _NEG_KEYS
                        and gr._cache.get(_dk.encode('utf-8', 'replace'))):
                    del gr._cache[_dk.encode('utf-8', 'replace')]
                    _v = gr.read_string(_dk)
                _diag[_dk] = _v
            _mbcast = _rn(gr, 'PBRMBCAST')
            # ★2026-12-12：心爆学习值（dot_autopress 消费；SLOW 修复配套）
            try:
                _mblearn = float(_rs(gr, 'PBRMBCD_LEARN') or 0) or None
            except (TypeError, ValueError):
                _mblearn = None
            # ★2026-12-12 01:2x：决策值/原因入盘（dot_autopress 零 pbread 配套）
            _nxt = gr.read_number('PBRNextSpellID')
            _pbrwhy = gr.read_string('PBRWhy')
            # ★2026-12-08 页漂移告警：R=ACTIONBUTTON7 只在页 1 才是灭
            #   （03:38 用户报「灭不好使」实锤：页漂到 4 → R=震爆）。页漂移与
            #   按键通道无关（键 5-0 已证非翻页键），只能提示用户手动翻回。
            if isinstance(_pbct_slot, int) and _pbct_slot != 0 and _pbct_slot != 7:
                if getattr(main, '_page_warned', None) != _pbct_slot:
                    print(f'[cd_channel WARN] 动作条页漂移：slot={_pbct_slot}'
                          '（R 不再是灭！请 Shift+1 翻回页 1）', flush=True)
                    main._page_warned = _pbct_slot
            elif _pbct_slot == 7:
                main._page_warned = None
            out = {'ts': time.time(), 'pid': pid, 'combat': cb,
                   'gcd': gcd, 'frame': _fr, 'pbct': pbct,
                   'spells': spells, 'raw': raws, 'diag': _diag,
                   'mbcast': _mbcast if isinstance(_mbcast, (int, float)) else None,
                   # ★2026-12-12：心爆学习值入盘（dot_autopress SLOW 修复——
                   #   它不再自己 pbread，全走本文件）
                   'mblearn': _mblearn if isinstance(_mblearn, (int, float)) else None,
                   'nxt': _nxt if isinstance(_nxt, (int, float)) else None,
                   'pbrwhy': _pbrwhy,
                   'raw_dotsecs': _rs(gr, 'PBRDotSecs')}
            # ★2026-12-07 真值锚合并：活锚（推算仍在 CD）优先于账本 left——
            #   账本假 0（目标切换/旧时间戳/ID 热换）被真值否决；锚自然过期
            #   （推算已到 0）后回退账本。真值是用户口径（"只看游戏真值"）。
            for _nm, _anch in truth.items():
                e = spells.get(_nm)
                if not e:
                    continue
                _left_tr = _anch['rem_ms'] / 1000.0 - (time.time() - _anch['ts'])
                e['truth_rem_ms'] = _anch['rem_ms']
                e['truth_age'] = round(time.time() - _anch['ts'], 2)
                if _left_tr > 0.4:
                    if (e.get('left') or 0) < _left_tr:
                        e['left'] = round(_left_tr, 1)
                        e['src'] = e.get('src', '') + '+truth'
            # 只在有变化时打印（防刷屏）
            sig = {k: v['left'] for k, v in spells.items()}
            sig['MBFAIL'] = _diag.get('PBMBFAIL')     # ★castts-31：变化即打印
            sig['UIERR'] = _diag.get('PBUIERR')
            sig['MBCAST'] = _mbcast if isinstance(_mbcast, (int, float)) else None
            sig['PROBE'] = _diag.get('PBCDPROBE')
            sig['SLOTMAP'] = _diag.get('PBSLOTMAP')
            _cb = out.get('combat')
            if sig != last_sig or _cb != last_cb:
                _raws = dict(raws); _raws['PBCT'] = pbct   # ★castts-28：公式口径自证（递减 or 恒 0）
                _raws.update(_diag)
                # ★2026-12-13 日志瘦身：两个巨型诊断键只截断入日志（内部
                #   读取/变化比对仍用全量 _diag/_raws，判定逻辑不受影响）
                _raws['PBAPINAMES'] = _brief(_raws.get('PBAPINAMES'))
                _raws['PBSLOTMAP'] = _brief(_raws.get('PBSLOTMAP'))
                # 轮转由 _StdoutToLog.write 内置，这里不再单点调用
                print(f"[cd_channel {time.strftime('%H:%M:%S')}] combat={_cb} {sig}  raw={_raws}", flush=True)
                last_sig = sig
                last_cb = _cb
                last_change = time.time()
            # ★2026-12-08 reload 自愈 v2：旧逻辑只在 60s 无变化时 refresh，
            #   但战斗中 sig 持续变化 → 永不触发 → /reload 后读的全是旧缓存
            #   垃圾（03:05 实战：新插件已生效，diag 通道却恒 None）。改为每拍
            #   读 PBVER 比对（字符串读代价≈0）：变了/读不到 → 重建句柄。
            _ver = gr.read_string('PBVER')
            if _ver != main._last_ver:
                if main._last_ver is not None:
                    print(f'[cd_channel] PBVER 变化 {main._last_ver} → {_ver}'
                          ' → 重建句柄', flush=True)
                main._last_ver = _ver
                gr = None
                time.sleep(1)
                continue
            # ★2026-12-07 /reload 自愈：Lua 环境重建 → L 换址 → 旧缓存读到垃圾。
            #   60s 无变化则重探 L（相同则 no-op，代价≈0）；每次 /reload 后自动恢复。
            if time.time() - last_change > 60 and time.time() - last_refresh > 30:
                last_refresh = time.time()
                if not gr.refresh():
                    print('[cd_channel] refresh 失败 → 重建句柄', flush=True)
                    gr = None
            tmp = OUT + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(out, f, ensure_ascii=False)
            # ★2026-12-07 重试：rotator/诊断并发读时 os.replace 可能 WinError 5
            for _try in range(5):
                try:
                    os.replace(tmp, OUT)
                    break
                except PermissionError:
                    time.sleep(0.1)
            else:
                os.remove(tmp)  # 放弃本拍写入，下拍重试（不丢数据，cd_mem 旧一拍而已）
        except Exception as e:
            print(f'[cd_channel] 读取异常 → 重建句柄: {e}', flush=True)
            gr = None
            time.sleep(2)
            continue
        time.sleep(0.25)


if __name__ == '__main__':
    main()
