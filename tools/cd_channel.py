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


def main():
    if os.path.exists(STOP):
        os.remove(STOP)
    gr = None
    pid = 0
    last_out = {}
    last_change = time.time()
    last_refresh = 0.0
    print('[cd_channel] 成品串 provider 启动（0.25s/拍；停=新建 cd_channel.stop）', flush=True)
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
                print(f'[cd_channel] attach pid={pid} L={gr.L:#x}' if gr.L else f'[cd_channel] attach pid={pid} L=None', flush=True)
                if not gr.L:
                    gr = None
                    time.sleep(2)
                    continue
            spells = {}
            raws = {}
            for nm, key in CD_STRS.items():
                raw = gr.read_string(key)
                raws[nm] = raw
                left = parse_cd3(raw)
                spells[nm] = {'left': left,
                              'ready': (left is not None and left == 0),
                              'src': key,
                              'seen': time.time()}
            pain, plague, embrace = parse_dotsecs(gr.read_string('PBRDotSecs'))
            spells['瘟疫'] = {'left': plague, 'ready': (plague == 0),
                             'src': 'PBRDotSecs[2:4]', 'seen': time.time()}
            spells['拥抱'] = {'left': embrace, 'ready': (embrace == 0),
                             'src': 'PBRDotSecs[4:6]', 'seen': time.time()}
            spells['痛'] = {'left': pain, 'ready': (pain == 0),
                            'src': 'PBRDotSecs[0:2]', 'seen': time.time()}
            gcd_raw = gr.read_string('PBGCD')
            gcd = int(gcd_raw) if gcd_raw and str(gcd_raw).isdigit() and len(str(gcd_raw)) == 3 else None
            out = {'ts': time.time(), 'pid': pid, 'combat': probe_combat(),
                   'gcd': gcd,
                   'spells': spells, 'raw': raws,
                   'raw_dotsecs': gr.read_string('PBRDotSecs')}
            # 只在有变化时打印（防刷屏）
            sig = {k: v['left'] for k, v in spells.items()}
            _cb = out.get('combat')
            if sig != last_out or _cb != last_out.get('_combat'):
                print(f"[cd_channel {time.strftime('%H:%M:%S')}] combat={_cb} {sig}  raw={raws}", flush=True)
                last_out = sig
                last_out['_combat'] = _cb
                last_change = time.time()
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
