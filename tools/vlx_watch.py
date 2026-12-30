# -*- coding: utf-8 -*-
"""vlx_watch.py — 流失识别 + 秒级反应监督层（艾尔线，owner 只做决策）。

定位: vlx_loop(眼->判->策->手) 的外层监督。不替代它, 盯"闭环本身是否还活着"。

识别源(全部只读, 零注入):
  S1 AGSTATE 心跳: air_ssh tail General.log, RE_GENERAL 解析 lv/xp/hp/mp。
     · 心跳停滞 > STALL_SEC  → ntfy 播报(闭环死了/客户端挂了/掉线)
     · hp <= LOW_HP%         → ntfy 播报(濒死预警)
     · hp==0 (死了)          → 反应: Enter(默认键, 键盘通道有效) + ntfy
  S2 每拍均读, 单拍 <2s; VNC 抓屏不在监督拍内(慢), 只在需要证据时由人/上层触发。

反应原则(记忆: judgment-over-arithmetic):
  · 只做确定无损动作: Enter 弹窗确认是键盘通道已实证的唯一可靠按键。
  · 不确定的状态只播报不动作, 决策留给 owner。
  · 每个动作+播报全落 jsonl(秒级时间戳), 事后可审计。

用法:
  python tools/vlx_watch.py once     # 单拍: 读状态+判定+打印, 写日志
  python tools/vlx_watch.py watch    # 常驻: 每 POLL_SEC 一拍, 异常沿触发
环境变量: VLX_WATCH_NTFY=0 关播报(默认开, 走 ntfy.sh/wowmac-t2s-9k3f)
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r'D:\tdsh\wow\tools')
from air_ssh import run  # noqa: E402

WORK = r'D:\tdsh\wow\.longtask'
LOG = os.path.join(WORK, 'vlx_watch.jsonl')
GENERAL_LOG = '/Applications/World of Warcraft/_forever_/Logs/General.log'
RE_GENERAL = re.compile(r'AGSTATE\s+lv(\d+)\s+xp(\d+)%\s+hp(\d+)/(\d+)\s+mp(\d+)/(\d+)')

POLL_SEC = 2.0          # 秒级反应的拍子
STALL_SEC = 120.0       # AGSTATE 心跳停滞判死线(插件 60s 一抛, 2 倍余量)
LOW_HP_PCT = 0.15       # 濒死预警线
NTFY_URL = 'https://ntfy.sh/wowmac-t2s-9k3f'


def log(rec: dict) -> None:
    rec['t'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(json.dumps(rec, ensure_ascii=False), flush=True)


GH_ALERT_ISSUE = '13'          # fallback 播报通道: GitHub issue 评论(owner 有通知)
GH_ALERT_MIN_GAP = 1800        # gh 通道节流 30min, 防刷屏
GH_ALERT_SAME_GAP = 7200       # 同类告警 2h 内不重复(停滞没变化就别刷)
_gh_last = {'t': 0.0}


_gh_last_key = {'k': None}


def gh_alert(title: str, message: str) -> bool:
    """ntfy 失败时的 fallback: gh issue comment。同类告警 2h 不重复。"""
    import time as _t
    now = _t.time()
    if now - _gh_last['t'] < GH_ALERT_MIN_GAP:
        return False
    if title == _gh_last_key['k'] and now - _gh_last['t'] < GH_ALERT_SAME_GAP:
        return False
    try:
        r = subprocess.run(
            ['gh', 'issue', 'comment', GH_ALERT_ISSUE,
             '--body', '**[%s]** %s (vlx_watch 自动告警, ntfy 每日额度已满)' % (title, message)],
            capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            _gh_last['t'] = _t.time()
            _gh_last_key['k'] = title
            return True
    except Exception:
        pass
    return False


def ntfy(title: str, message: str) -> bool:
    if os.environ.get('VLX_WATCH_NTFY') == '0':
        return True
    try:
        req = urllib.request.Request(NTFY_URL, json.dumps({
            'topic': 'wowmac-t2s-9k3f', 'title': title, 'message': message,
        }).encode(), {'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:
        return gh_alert(title, message)


def read_state() -> dict | None:
    """读最近一条 AGSTATE。返回 {lv,xp,hp,hpmax,mp,mpmax,age_sec} 或 None。

    iter29: age 用真实时钟差(艾尔 date vs 本机 date), 不再用 mtime 近似;
    ssh 读失败→None(上游按停滞处理, 与旧行为一致)。"""
    import datetime
    rc, out, err = run("tail -c 200000 '%s' 2>/dev/null; date '+%%Y-%%m-%%d %%H:%%M:%%S'" % GENERAL_LOG)
    if rc != 0 or not (out or '').strip():
        return None
    lines = [ln for ln in out.splitlines() if ln.strip()]
    air_now = None
    try:
        air_now = datetime.datetime.strptime(lines[-1].strip(), '%Y-%m-%d %H:%M:%S')
        lines = lines[:-1]
    except ValueError:
        pass
    body = '\n'.join(lines)
    last = None
    for m in RE_GENERAL.finditer(body):
        last = m
    if not last:
        return None
    # 行首本地时间戳 HH:MM:SS → 用艾尔当前日期拼全天, 算真实 age
    m = re.search(r'(\d\d:\d\d:\d\d)[^\n]*AGSTATE', body[body.rfind('AGSTATE') - 400:] or body)
    age_sec = None
    if m and air_now:
        try:
            t = datetime.datetime.strptime(
                air_now.strftime('%Y-%m-%d ') + m.group(1), '%Y-%m-%d %H:%M:%S')
            age_sec = (air_now - t).total_seconds()
            if age_sec < 0:            # 跨午夜
                age_sec += 86400
        except ValueError:
            pass
    return {
        'lv': int(last.group(1)), 'xp': int(last.group(2)),
        'hp': int(last.group(3)), 'hpmax': int(last.group(4)),
        'mp': int(last.group(5)), 'mpmax': int(last.group(6)),
        'stamp': m.group(1) if m else None,
        'age_sec': age_sec,
    }


def press_enter() -> tuple:
    """死亡弹窗 Enter——必须走 cua pressKey(VNC 合成键被游戏过滤, #15/#13 实证)。
    返回 (dispatched, note)。"""
    try:
        from cua_bridge import call
        steps = [
            {'method': 'getApp', 'params': {'selector':
                '/Applications/World of Warcraft/_forever_/World of Warcraft.app'}},
            {'method': 'pressKey', 'params': {'appHandle': '$APP_HANDLE',
                'key': 'enter', 'useSystemInput': True}},
        ]
        r = call('seq', {}, steps=steps)
        line = (r.get('steps') or [{}])[-1]
        dispatched = '"dispatched": true' in json.dumps(line)
        return (0 if dispatched else 1, json.dumps(line, ensure_ascii=True)[:100])
    except Exception as e:
        return (1, str(e)[:100])


def _pct(hp, hpmax):
    if not hpmax:
        return None
    return hp / hpmax


def tick(state_prev: dict) -> dict:
    """一拍: 读->判->反应。state_prev 跨拍携带 {last_seen_epoch, alerted_hp, alerted_stall}。"""
    now = time.time()
    st = read_state()
    rec: dict = {'ev': 'tick', 'state': None, 'acts': []}

    if st is None:
        # 读不到=读链故障或客户端死。超过 STALL_SEC 沿触发。
        if now - state_prev.get('last_seen_epoch', 0) > STALL_SEC \
                and not state_prev.get('alerted_stall'):
            ok = ntfy('VLX_STALL', 'AGSTATE 心跳停滞>=%ds, 闭环疑似死亡' % int(STALL_SEC))
            state_prev['alerted_stall'] = True
            rec['acts'].append({'act': 'ntfy_stall', 'ok': ok})
        log(rec)
        return state_prev

    # iter30: age_sec 真值优先——心跳太老即使读到了也按停滞算(僵尸心跳防线)
    age = st.get('age_sec')
    if age is not None and age > STALL_SEC:
        if not state_prev.get('alerted_stall'):
            ok = ntfy('VLX_STALE_HEARTBEAT',
                      'AGSTATE 心跳年龄 %.0fs > %ds (僵尸心跳), 读到但太老'
                      % (age, STALL_SEC))
            state_prev['alerted_stall'] = True
            rec['acts'].append({'act': 'ntfy_stale_hb', 'age': age, 'ok': ok})
        log(rec)
        return state_prev
    if state_prev.get('alerted_stall'):
        # 停滞→恢复沿: 闭环活了, 关键事件必播(不受同类抑制——title 不同)
        ok = ntfy('VLX_ALIVE', 'AGSTATE 心跳恢复: lv%d hp%d/%d (闭环复活)' % (
            st['lv'], st['hp'], st['hpmax']))
        rec['acts'].append({'act': 'ntfy_alive', 'ok': ok})
    state_prev['last_seen_epoch'] = now
    state_prev['alerted_stall'] = False
    rec['state'] = 'lv%d hp%d/%d' % (st['lv'], st['hp'], st['hpmax'])
    hp_pct = _pct(st['hp'], st['hpmax'])

    if hp_pct == 0:
        # 死亡: 秒级反应 = Enter(弹窗默认键)。同一次死亡只按一次。
        if not state_prev.get('dead_handled'):
            res = press_enter()
            ok = ntfy('VLX_DEAD', '角色死亡, 已发 Enter(复活弹窗默认键), 请目视复核')
            state_prev['dead_handled'] = True
            rec['acts'].append({'act': 'enter_revive', 'res': res, 'ntfy': ok})
    else:
        state_prev['dead_handled'] = False

    if hp_pct is not None and 0 < hp_pct <= LOW_HP_PCT and not state_prev.get('alerted_hp'):
        ok = ntfy('VLX_LOWHP', '血量 %d/%d (<=15%%), 濒死预警' % (st['hp'], st['hpmax']))
        state_prev['alerted_hp'] = True
        rec['acts'].append({'act': 'ntfy_lowhp', 'ok': ok})
    elif hp_pct and hp_pct > LOW_HP_PCT:
        state_prev['alerted_hp'] = False

    log(rec)
    return state_prev


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'once'
    prev = {}
    if mode == 'once':
        tick(prev)
        return 0
    if mode == 'stage':
        # 单次: 抓屏->分阶段, 打印 STAGE: <词> (供脚本/人工验收); 同步落盘供 brief 读
        png = os.path.join(WORK, '_vlx_full.png')
        if not grab_frame(png):
            print('STAGE: grab_fail')
            return 2
        st = classify_stage(png)
        print('STAGE: ' + st)
        try:
            open(os.path.join(WORK, 'vlx_stage.txt'), 'w', encoding='utf-8').write(
                '%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), st))
        except OSError:
            pass
        if st != 'world':
            check_stale_login(st)      # CLI 拍也吃陈旧检测(与 watch 同源)
        return 0
    if mode == 'brief':
        # 决策卡: 最小上下文 + 自动刷新 .longtask/VLX_BRIEF.md 的现场段
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        st = read_state()
        lines = []
        age = st.get('age_sec') if st else None
        if st and age is not None and age <= STALL_SEC:
            lines.append('心跳: lv%d xp%d%% hp%d/%d mp%d/%d age=%.0fs' % (
                st['lv'], st['xp'], st['hp'], st['hpmax'], st['mp'], st['mpmax'], age))
        else:
            lines.append('心跳: 停滞(General.log 无 AGSTATE 或 age>%ds)' % int(STALL_SEC))
        stage_txt = ''
        try:
            stage_txt = open(os.path.join(WORK, 'vlx_stage.txt'), encoding='utf-8').read().strip()
        except OSError:
            pass
        lines.append('阶段: %s' % (stage_txt or 'unknown(未跑过 stage)'))
        # 24h 告警摘要(vlx_report 数据源内联, 避免多进程)
        try:
            counts, recent = {}, []
            since = time.time() - 24 * 3600
            for line in open(LOG, encoding='utf-8'):
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get('ev') == 'stage' or not rec.get('acts'):
                    continue
                for act in rec.get('acts') or []:
                    name = act.get('act', '?')
                    counts[name] = counts.get(name, 0) + 1
                    recent.append('%s %s' % (rec.get('t', ''), name))
            top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
            lines.append('24h告警: %s | 最近: %s' % (
                ', '.join('%s=%d' % kv for kv in top) or '无',
                recent[-1] if recent else '无'))
        except OSError:
            pass
        lines.append('决策项: 见 .longtask/VLX_BRIEF.md')
        print('\n'.join(lines))
        # 自动刷新决策卡头部(只动 [现场] 与时间戳, 保留决策项正文)
        try:
            bf = os.path.join(WORK, 'VLX_BRIEF.md')
            body = open(bf, encoding='utf-8').read() if os.path.exists(bf) else ''
            head = '## 现场自动刷新 %s\n- %s\n- %s\n\n' % (
                time.strftime('%Y-%m-%d %H:%M'), lines[0], lines[1])
            # 重建: 头部(标题+现场自动刷新段) + 从 "## 决策项" 起的正文(决策项/告警链路/坐标速查保留)
            import re
            pos = body.rfind('## 决策项')
            tail = body[pos:] if pos >= 0 else body
            open(bf, 'w', encoding='utf-8').write(
                '# VLX 决策卡（loop 自动维护）\n\n' + head + '\n' + tail)
        except OSError:
            pass
        return 0
    if mode == 'watch':
        log({'ev': 'watch_start', 'poll': POLL_SEC, 'stall': STALL_SEC})
        i = 0
        while True:
            t0 = time.time()
            try:
                prev = tick(prev)
                i += 1
                if i % 15 == 0:          # ~30s 一次阶段监督
                    prev = stage_tick(prev)
                if i % 30 == 0:          # ~60s 一次凭据到位检查
                    check_credentials()
            except Exception as e:
                log({'ev': 'err', 'msg': str(e)[:150]})
            elapsed = time.time() - t0
            if elapsed > 60:
                # 慢拍可观测: ssh 挂起/网络劣化, 提醒决策层监督在降级
                log({'ev': 'slow_tick', 'sec': round(elapsed, 1)})
            # 拍子不漂移: sleep = POLL_SEC - 本拍耗时(ssh ~2.5s 时拍距=实际读耗时)
            time.sleep(max(0.0, POLL_SEC - (time.time() - t0)))
    return 1


# ── 阶段分类器(iter2): 眼(抓屏)→判(阶段) 复用同一拍子 ─────────────
STAGE_PROMPT = ('这是Mac屏幕截图。魔兽世界客户端处于哪个阶段? 只答一个词: '
                'agegate(适龄提示页) / login(登录框) / charselect(选人) / '
                'world(游戏内) / loading(黑屏加载) / other(其他/被遮挡)。'
                '若画面里出现"适龄提示"或16+徽章=agegate; 出现账号密码输入框=login; '
                '能看到血条动作条=world。')
STAGES = ('agegate', 'login', 'charselect', 'world', 'loading', 'other')


def classify_stage(frame_png: str) -> str:
    """抓屏+识图分阶段。失败→unknown(上层按 unknown 处理, 不乱反应)。"""
    from vision_ask import ask  # 延迟 import, 避免无 MAGPIE_API_KEY 时崩
    txt = ''
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ask(frame_png, STAGE_PROMPT)
        txt = buf.getvalue().strip().lower()
    if rc != 0:
        # iter86: magpie 识图路由 403 时走 VLX-Seek 兜底(号池, 实测可用)。
        # iter136: HUD 元素存在性投票——world 独有控件(minimap/action bar/unit frame)
        # 命中≥2 → world; 输入框命中 → login; 其余 unknown(不乱反应)。
        try:
            from _vlx_seeker import detect_any
            hud_hits = 0
            for q in ('minimap circular', 'action bar with spell icons',
                      'player unit frame health'):
                if detect_any(frame_png, q).get('bbox_list'):
                    hud_hits += 1
            if hud_hits >= 2:
                return 'world'
            for q in ('text input box', 'login button password field'):
                if detect_any(frame_png, q).get('bbox_list'):
                    return 'login'
            return 'unknown'
        except Exception:
            return 'unknown'
    for s in STAGES:
        if s in txt:
            return s
    return 'other'


FRONTMOST_CMD = "lsappinfo info -only name $(lsappinfo front) 2>/dev/null"
STALE_LOGIN_SEC = 7200.0     # login 阶段停留超 2h→播报(客户端长挂风险)
_login_since = {'t': None, 'alerted': False}


def check_stale_login(stage: str) -> None:
    """login/agegate 停留超时检测: 凭据未到 or 登录失败循环的信号。"""
    import time as _t
    if stage in ('login', 'agegate', 'charselect'):
        if _login_since['t'] is None:
            _login_since['t'] = _t.time()
        elif not _login_since['alerted'] and _t.time() - _login_since['t'] > STALE_LOGIN_SEC:
            ok = ntfy('VLX_STALE_LOGIN', '登录前阶段已停留>%.0fh, 客户端可能长挂/凭据未到' % (
                (_t.time() - _login_since['t']) / 3600))
            _login_since['alerted'] = True
            log({'ev': 'stale_login', 'stage': stage, 'ntfy': ok})
    else:
        _login_since['t'] = None
        _login_since['alerted'] = False


CRED_GLOB = r'D:\tdsh\wow\.longtask\_creds\bnet_*.txt'
_cred_alerted = {'v': False}


def check_credentials() -> bool:
    """战网凭据到位检查: 首次出现→gh 播报一次(登录动作留给决策层, 不自动输密码)。"""
    global _cred_alerted
    if _cred_alerted['v']:
        return True
    try:
        files = glob.glob(CRED_GLOB)
    except Exception:
        return False
    if files:
        _cred_alerted['v'] = True
        ok = ntfy('BNET_CRED', '战网凭据已到位: %s — 可跑 tools/bnet_login.py 自动登录' % os.path.basename(files[-1]))
        log({'ev': 'cred_ready', 'file': os.path.basename(files[-1]), 'ntfy': ok})
        return True
    return False


def frontmost_app() -> str | None:
    """当前前台应用名(艾尔)。lsappinfo 不需要辅助功能, 秒级, 失败→None。"""
    rc, out, err = run(FRONTMOST_CMD)
    if rc != 0:
        return None
    for ln in (out or '').splitlines():
        ln = ln.strip()
        if '=' in ln:                      # 形如 "LSDisplayName"="DeepSeek Harness"
            ln = ln.rsplit('=', 1)[-1].strip().strip('"')
        if ln:
            return ln
    return None


def frontmost_bundle() -> str | None:
    """前台应用的 bundleId(cua_bridge listApps 按 PID 对)。走不动→None。"""
    try:
        from cua_bridge import call
        res = call('listApps', timeout=60)
        apps = res.get('result') or []
        apps.sort(key=lambda a: 0 if a.get('isRunning') else 1)
        # listApps 无 frontmost 标记 → 先取 frontmost 名再按名/pid 对回 bundleId
        name = frontmost_app()
        if not name:
            return None
        for a in apps:
            if a.get('isRunning') and (a.get('name') == name or name.lower() in str(a.get('name', '')).lower()):
                return a.get('bundleId')
        return name  # 对不回时退回名字本身(行为同旧)
    except Exception:
        return None


WOW_APP = '/Applications/World of Warcraft/_forever_/World of Warcraft.app'


def wow_main_window_id() -> str:
    """WoW 主窗 ID: 在屏+有标题优先, 其次第一个有标题的; 兜底 '182'(旧值)。"""
    try:
        from cua_bridge import call
        r = call('listWindows', {'appHandle': '$APP_HANDLE'})
        wins = ((r.get('last') or {}).get('result')) or []
        titled = [w for w in wins if w.get('title') and w.get('isOnScreen')]
        if titled:
            return titled[0]['windowId']
        titled = [w for w in wins if w.get('title')]
        if titled:
            return titled[0]['windowId']
    except Exception:
        pass
    return '182'


def grab_frame(out_png: str, prefer_cua: bool = True) -> bool:
    """抓帧: 优先 cua screenshot(helper ScreenCapture 权限, 窗口级), 失败落 VNC。"""
    if prefer_cua:
        try:
            from cua_bridge import call
            import air_push as ap
            # 窗ID动态解析: play 重启后 windowId 会变, 按"在屏+有标题"选主窗
            wid = wow_main_window_id()
            steps = [
                {'method': 'getApp', 'params': {'selector':
                    '/Applications/World of Warcraft/_forever_/World of Warcraft.app'}},
                {'method': 'screenshot', 'params': {'appHandle': '$APP_HANDLE',
                                                    'windowId': wid}},
            ]
            r = call('seq', {}, steps=steps)
            res = ((r.get('steps') or [{}])[-1].get('result') or {})
            mac = res.get('data')
            if mac and str(mac).startswith('/tmp/') and res.get('dataBytes', 0) > 10000:
                cli = ap.connect()
                sftp = cli.open_sftp()
                sftp.get(mac, out_png)
                cli.close()
                return os.path.getsize(out_png) > 10000
        except Exception as e:
            log({'ev': 'grab_cua_fail', 'msg': str(e)[:120]})
    r = subprocess.run([sys.executable, r'D:\tdsh\wow\tools\vnc_air.py', 'grab',
                        '0', '0', '2880', '1800', out_png],
                       capture_output=True, text=True, timeout=120)
    return os.path.exists(out_png) and os.path.getsize(out_png) > 10000

# ── 阶段监督(iter24): 阶段变化沿触发, 秒级播报 ─────────────────────
STAGE_EVERY_SEC = 30.0   # 识图一次要几秒, 不占 2s 心跳拍

DISC_QUERY = 'reconnect dialog button red'
_disc_state = {'last_hit': False}


def check_disconnect(frame_png: str, do_click: bool = True) -> dict:
    """断线弹窗检测(world 阶段防降级): VLX 查 reconnect 按钮。

    iter112: 断线挂死 2.5h 代价 >> 重连误触代价(可逆, #15 实证 VLX 定位一击命中)。
    反应: 迟滞两帧——首帧只记录, 连续命中才 cua click(窗内 bbox 中心, useSystemInput)。
    do_click=False 供单测/保守模式(只播报)。"""
    try:
        from _vlx_seeker import detect_any
        r = detect_any(frame_png, DISC_QUERY)
        boxes = r.get('bbox_list') or []
        if boxes:
            # 误报闸: login 界面的红"登入"按钮会被 'reconnect dialog button red' 误命中
            # (iter114 实测)。双确认: 同帧查 'login button', 若命中且位置重叠→不是断线弹窗。
            r2 = detect_any(frame_png, 'login button')
            for lb in (r2.get('bbox_list') or []):
                lcx = (lb.get('xmin', 0) + lb.get('xmax', 0)) / 2
                lcy = (lb.get('ymin', 0) + lb.get('ymax', 0)) / 2
                for b in boxes:
                    bcx = (b.get('xmin', 0) + b.get('xmax', 0)) / 2
                    bcy = (b.get('ymin', 0) + b.get('ymax', 0)) / 2
                    if abs(lcx - bcx) < 150 and abs(lcy - bcy) < 60:
                        log({'ev': 'disc_false_positive', 'note': 'login-button-overlap'})
                        _disc_state['last_hit'] = False
                        return {'found': False, 'note': 'login-button-overlap'}
        if boxes:
            b = boxes[0]
            if not do_click:
                return {'found': True, 'bbox': b, 'acted': False, 'note': 'click-disabled'}
            if not _disc_state.get('last_hit'):
                _disc_state['last_hit'] = True
                return {'found': True, 'bbox': b, 'acted': False, 'note': 'first-hit-await-confirm'}
            cx = int((b.get('xmin', 0) + b.get('xmax', 0)) / 2)
            cy = int((b.get('ymin', 0) + b.get('ymax', 0)) / 2)
            acted = None
            try:
                from cua_bridge import call
                steps = [
                    {'method': 'getApp', 'params': {'selector':
                        '/Applications/World of Warcraft/_forever_/World of Warcraft.app'}},
                    {'method': 'getState', 'params': {'appHandle': '$APP_HANDLE',
                        'windowId': '182', 'maxElements': 2000, 'maxDepth': 24}},
                    {'method': 'mouseMove', 'params': {'appHandle': '$APP_HANDLE',
                        'windowId': '182', 'x': cx, 'y': cy, 'useSystemInput': True}},
                    {'method': 'click', 'params': {'appHandle': '$APP_HANDLE',
                        'windowId': '182', 'x': cx, 'y': cy, 'useSystemInput': True}},
                ]
                r2 = call('seq', {}, steps=steps)
                acted = '"dispatched": true' in json.dumps(r2.get('steps') or [])
            except Exception as e:
                log({'ev': 'disc_click_err', 'msg': str(e)[:120]})
            ok = ntfy('VLX_DISCONNECT', '断线弹窗连续2帧命中, 已自动点重连(%d,%d) acted=%s' % (cx, cy, acted))
            _disc_state['last_hit'] = False
            log({'ev': 'disconnect', 'bbox': b, 'acted': acted, 'ntfy': ok})
            return {'found': True, 'bbox': b, 'acted': acted, 'ntfy': ok}
        _disc_state['last_hit'] = False
    except Exception as e:
        log({'ev': 'disc_check_err', 'msg': str(e)[:120]})
    return {'found': False}


def stage_tick(prev: dict, frame_png: str | None = None) -> dict:
    """阶段沿触发: 变了才播报; 识图失败(unknown)不覆盖上次已知阶段。"""
    import time as _t
    now = _t.time()
    if now - prev.get('last_stage_at', 0) < STAGE_EVERY_SEC:
        return prev
    prev['last_stage_at'] = now
    if frame_png is None:
        frame_png = os.path.join(WORK, '_vlx_full.png')
        if not grab_frame(frame_png):
            log({'ev': 'stage', 'stage': 'grab_fail'})
            return prev
    app = frontmost_bundle()  # bundleId 匹配, 不信显示名(我方进程名就叫 "Wow")
    if app and 'worldofwarcraft' not in app.lower():
        # 被别的窗口占满: 不必花一次识图, 直接判 other(确定性, 省 30s 节流窗口)
        st = 'other'
        try:
            open(os.path.join(WORK, 'vlx_stage.txt'), 'w', encoding='utf-8').write(
                '%s other frontmost=%s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), app))
        except OSError:
            pass
        log({'ev': 'stage', 'stage': 'other', 'frontmost': app})
        return prev
    st = classify_stage(frame_png)
    try:
        open(os.path.join(WORK, 'vlx_stage.txt'), 'w', encoding='utf-8').write(
            '%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), st))
    except OSError:
        pass
    if st == 'unknown':
        log({'ev': 'stage', 'stage': 'unknown'})
        return prev
    if st == 'world':
        check_disconnect(frame_png)      # world 阶段才查断线弹窗(同帧复用, 免二次抓屏)
    else:
        check_stale_login(st)            # 登录前阶段停留超时检测
    if st != prev.get('stage'):
        ok = ntfy('VLX_STAGE', '阶段变化: %s -> %s' % (prev.get('stage', '?'), st))
        # ntfy 429 额度满时 gh_alert 兜底已在 ntfy() 内; 但 GH_ALERT_MIN_GAP 30min
        # 会拦高频 stage 变化——stage 变化属低频关键事件, 直接确保发一条 gh
        if not ok:
            ok = gh_alert('VLX_STAGE', '阶段变化: %s -> %s' % (prev.get('stage', '?'), st))
        log({'ev': 'stage', 'stage': st, 'prev': prev.get('stage'), 'ntfy': ok})
        prev['stage'] = st
    else:
        log({'ev': 'stage', 'stage': st})
    return prev


if __name__ == '__main__':
    sys.exit(main())
