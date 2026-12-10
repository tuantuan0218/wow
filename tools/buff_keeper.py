# -*- coding: utf-8 -*-
# buff_keeper.py - 自动补 buff（独立轻量）
# 检测：tools\aura_data.json（aura_reader_v12 内存真值，~25ms 热窗口）
# 补挂（press_char，唯一路径）：游戏在前台 → PostMessage 直投（快、不动焦点），
#   投递失败才 SendInput 兑底；游戏在后台 → 一律静默跳过。
#   ★2026-12-01 用户定案：只在游戏处于前台时才补 buff，绝不抢前台
#   （原「后台紧急抢前台」路径 _focus_game/_restore_focus 已删）。
# 键位：/=心灵之火 ,=神圣之灵 .=真言术：韧 '=暗影防护（2026-11-30 定案）
# 优先序：心火 > 神圣 > 韧 > 暗影防护；单键冷却 180s；确认成功后按键独立长冷却
# 2026-11-23 修复（reviewer 复核）：
#   ①空读判定反转 bug：原 empty_streak 统计的是「三 buff 全在」却当「真空缺失」——
#     改为跟踪 auras 列表本身为空（池漂移/真真空）
#   ②删 Escape 前置键（聊天框没开时会打开游戏菜单，副作用大于收益）
#   ③每次按键前校验窗口存活，游戏重启自动重探 hwnd/PID
import ctypes, ctypes.wintypes as wt, json, time, sys, os
import subprocess
from typing import NamedTuple
import sys as _sys
try:
    _sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass
import keymux   # 跨进程发键协调（pixelbridge 1.4s 内发过键则让路）

# ★2026-11-30 真值三层定案（详见交接）：
#   ① BuffProbe（UnitAura 游戏真值，buffprobe_live.py 经 pbread 内存只读）——健康时赢；
#   ② 内存 aura reader（aura_data.json）——probe 不可用时退回；blind 旗标=整份置疑；
#   ③ 色块网格 HP==0 死亡门禁——兜底（grid_dead_check，不变）。
# 冲突策略：两源打架 → 静默（绝不对着僵尸记录/读图屏抢前台按键）。
PROBE = r"D:\tdsh\wow\tools\buffprobe_state.json"
WALL_TTL = 3.0        # probe json 落后墙钟超过此秒数 → 视为不可用
UNHEALTHY_SILENCE = 120.0   # probe fresh 但不健康（noAPI=无光环/读图/死亡）→ 静默上限
PROBE_WINS_GRACE = 2.0      # probe 说缺失但 reader 说在身：等这么久再信 probe（中途施法斜坡）
MANA_MIN = 60.0             # 蓝量门禁下限（双数据源：v9 BPState / 网格 MANA 格；
                            # 都无数据时 dormant fail-open，宁误补不漏补）

def find_wow_pid():
    """自动探测 Wow.exe PID（游戏重启后免手改；2026-11-22 22312→25444 事故根治）"""
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k = ctypes.WinDLL('kernel32')
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    ok = k.Process32First(snap, ctypes.byref(pe))
    while ok:
        if pe.szExeFile.decode(errors='ignore').lower() == 'wow.exe':
            k.CloseHandle(snap)
            return pe.th32ProcessID
        ok = k.Process32Next(snap, ctypes.byref(pe))
    k.CloseHandle(snap)
    return 0

PID = find_wow_pid()
AURA = r"D:\tdsh\wow\tools\aura_data.json"
LOG = r"D:\tdsh\wow\tools\buff_keeper.log"

# buff spellId -> (字符键, 名字)
# 2026-11-27 考古修正：reader 的 aura_data.json 上报 buff id（8914=心火、2791=神圣之灵、
# 19852=韧），施法 id 1006/14818 只是按键时用的 spellid——本表键=reader 上报的 buff id。
KEYMAP = {
    8914: ('/', '心灵之火'),
    2791: (',', '神圣之灵'),
    19852: ('.', '真言术：韧'),
    976: ("'", '暗影防护'),      # ★2026-11-30 新增第 4 键（用户定案）
}
ORDER = [8914, 2791, 19852, 976]     # 补挂优先序：心火 > 神圣 > 韧 > 暗影防护
# ★2026-12-11 友善目标门适用范围（见 main 内 12-08 门注释 + 12-11 修复）：
#   只有「会落到当前目标身上」的单体友善 buff 才需要 frd 门；
#   心灵之火是纯自身 buff（无论目标是谁都落在自己身上），受门=白等。
_FRD_GATE = {2791, 19852, 976}      # 神圣之灵 / 韧 / 暗影防护；8914 心火豁免
# ★2026-11-30 删 20% 例行刷新：KEY_CD/KEY_CD_OK/key_last 全部删除（只服务于 20% 档冷却记账）。
# 防连按靠 URGENT_CD=5s 短保护（防 reader 刷新前旧值竞态）+ 震荡熔断 + 失败退避三道。
# ★2026-11-28 关键教训：GCD 不能设成毫秒级！
# 游戏施法有约 1.5 秒全局冷却，按键太快 → 第二、三个 buff 的施法被吞
# → 确认失败 → 退避 30 秒 → 用户体感「等了半分钟才补上」（实测 22:43:10
# 三个 buff 同时缺，韧 166ms 成功、灵 3 秒未确认、33 秒后才重试）。
# 1.6 秒 = 1.5s GCD + 0.1s 余量。
GCD = 1.6
SCAN_INTERVAL = 0.05                 # 检测周期（reader 25ms 写一次，50ms 轮询足够）
# ★2026-11-30：例行刷新确认窗 0.8s → 1.2s。体检 §2.3 实证 0.8s 会漏判：
# 07:12:00 心火真落地（07:13:28 读数 511.6s 反推施法 07:11:59.6），0.8s 内没看见
# → 判失败连打 21 次。reader 记录重建偶发慢于 0.8s；正常落地 150~200ms，多等 400ms 可接受。
CONFIRM_TIMEOUT = 1.2
# ★2026-11-29 用户反馈「buff 没到就补了」：原每 240s 无脑刷，
# 心火 600s 时长 → 还剩 82% 就重施，纯浪费蓝。
# 改为「按剩余比例」：不同时长用各自的比例阈值，行为一致但不浪费。
# ★2026-11-30 删 20% 例行刷新：只剩 probe 真值判定——
#   真缺失（掉了）→ 补；快到期（在身且剩 <15%）→ 续；在身不到期 → 不碰。
BUFF_DUR = {8914: 600.0, 2791: 3600.0, 19852: 3600.0, 976: 600.0}   # 暗影防护实。-测 600s
# ★2026-11-29 用户反馈「反复补」→ 比例调低，别太勤。
# 紧急 15%（心火剩 90s、灵/韧剩 540s）。
URGENT_RATIO = 0.15
URGENT_LEFT = {sid: BUFF_DUR[sid] * URGENT_RATIO for sid in ORDER}
# 紧急续期后的短保护期（秒）：防止 reader 刷新前重复续同一 buff。
# 施法落地到 reader 反映通常 <1s，5 秒足够宽裕。
URGENT_CD = 5.0
# ★2026-11-30 风暴熔断（00:08-00:25 实测 32 次连补）：
#   「确认补上」→1.6s 后又判缺失→真缺失路径绕过一切冷却再补→循环。
#   指纹：确认成功后 OSCTT 秒内又缺失（正常场景缺失间隔远大于此）。
#   根因是 reader 失明（aura 池碎片化/记录搬家，±16MB 复核找不到新地址），
#   补键治不了失明——按节奏熔断：OSCHIT 次震荡 → 该键停 OSC_COOL 秒等 sweep 重建。
OSCTT = 10.0        # 确认成功后多少秒内又缺失算一次「震荡」
OSCHIT = 3          # 震荡次数达到即熔断
OSC_COOL = 120.0    # 熔断时长（sweep 全堆扫约 90s，120s 足够覆盖一轮）

user32 = ctypes.WinDLL('user32')

hwnds = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def _cb(hwnd, lparam):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == PID and user32.IsWindowVisible(hwnd):
        buf = ctypes.create_unicode_buffer(64)
        user32.GetWindowTextW(hwnd, buf, 64)
        if buf.value:
            hwnds.append(hwnd)
    return True

def find_hwnd():
    hwnds.clear()
    user32.EnumWindows(_cb, 0)
    return hwnds[0] if hwnds else None

def ensure_hwnd():
    """按键前校验窗口；游戏重启（窗口失效/PID 变化）自动重探"""
    global hwnd, PID
    if hwnd and user32.IsWindow(hwnd):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == PID:
            return True
    PID = find_wow_pid()
    if not PID:
        return False
    hwnd = find_hwnd()
    return bool(hwnd)

_VK = {'/': 0xBF, ',': 0xBC, '.': 0xBE, "'": 0xDE}   # ' = VK_OEM_7
_SC = {'/': 0x35, ',': 0x33, '.': 0x34, "'": 0x28}   # 扫描码（OEM 键；' = 0x28）

# ★2026-11-28 换通道：PostMessage 被客户端拦（消息级不过），改用 SendInput。
#   关键教训：SendInput 的 INPUT 结构体在 x64 必须是 40 字节（type + union），
#   旧实现只有 32 字节 → SendInput 返回 0 静默失败，曾被误判为"客户端拦截"。
#   实弹验收：心火 420s → 595s（满值刷新）。
#   2026-11-29：结构体与发键实现已抽到 tools/wininput.py（共享，带尺寸自检），
#   本文件不再各写一份——避免同一坑在多个发键方各踩一次。
import wininput as _wi
_wi.ensure_input_size()          # 启动即自检 INPUT==40B，错了立刻炸而不是静默失败

# HWND 是 64 位指针，不声明 restype 会被截断成 c_int → 前台比较永远失败
user32.GetForegroundWindow.restype = wt.HWND
user32.GetForegroundWindow.argtypes = []
# PostMessage 发键（后台可用）：HWND 必须声明为 c_void_p，否则 64 位指针被截断 → 发错窗口
user32.PostMessageW.argtypes = [ctypes.c_void_p, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
user32.PostMessageW.restype = wt.BOOL
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.MapVirtualKeyW.restype = wt.UINT
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD


def _send_vk(vk, down):
    return _wi.send_vk(vk, down)


# PostMessage 发键参数（WM_KEYDOWN/WM_KEYUP）
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101


def post_char(ch):
    """PostMessage 直投按键到游戏窗口（仅前台路径使用；后台投递已被证伪）。

    ★历史勘误（勿再考古）：11-29 曾实证「后台 PostMessage 可施法」，
    12-01 勘误（0a56935）推翻——后台投递成功但客户端不执行（键被开框/焦点
    状态吞掉）。现仅在前台时由 press_char 调用本函数快投；后台一律静默跳过。

    返回 True 表示消息投递成功（≠ 游戏一定执行，真实确认仍靠 read_state 看剩余是否涨）。
    """
    vk = _VK[ch]
    scan = user32.MapVirtualKeyW(vk, 0)
    lp_down = 1 | (scan << 16)
    try:
        ok1 = user32.PostMessageW(ctypes.c_void_p(hwnd), _WM_KEYDOWN, vk, ctypes.c_void_p(lp_down))
        time.sleep(0.03)
        ok2 = user32.PostMessageW(ctypes.c_void_p(hwnd), _WM_KEYUP, vk,
                                  ctypes.c_void_p(lp_down | 0xC0000000))
        return bool(ok1) and bool(ok2)
    except Exception:
        return False


def press_char(ch):
    """发键：游戏在前台 → PostMessage 直投（快、不动焦点），失败 SendInput 兜底；
    游戏在后台 → 返回 False（调用方静默跳过）。

    ★2026-12-01 用户定案：只在游戏处于前台时才补 buff，绝不抢前台。
    原「后台紧急抢前台（_focus_game）」路径已删——后台发键本来就不生效
    （2026-11-29 实测勘误：PostMessage 后台投递成功但不执行），抢前台又
    会打断用户在别的程序里的操作，两头不讨好，不如等用户回前台自动恢复。"""
    if user32.GetForegroundWindow() != hwnd:
        return False                  # 后台：静默跳过，绝不抢焦点
    # 前台：PostMessage 直投最快，不动焦点
    if post_char(ch):
        return True
    # 前台投递失败：SendInput 兜底（游戏已在前台，无需抢焦点/还原）
    ok1 = _send_vk(_VK[ch], True)
    time.sleep(0.004)
    ok2 = _send_vk(_VK[ch], False)
    return bool(ok1 and ok2)

class State(NamedTuple):
    """read_state 的返回结构。
    ★2026-11-29 复盘：此函数返回值曾在 2 天内被扩了 2 次（2→3→4 元组），
    每次都漏改某个调用点的解包 → ValueError 崩死 keeper（d98dbf4/faf229d）。
    改用具名结构：新增字段只加属性，调用方按名取，不再依赖位置解包。"""
    missing: list | None      # None = 数据不可信（陈旧/stale/blind/probe 异常），不动作
    pool_empty: bool          # auras 列表本身为空（池漂移/真空）
    urgent: list              # 需要立即补/续的 buff id（缺失 + 快到期）
    left: dict                # spellId -> 剩余秒
    trust: bool               # 数据是否可信（False 时其余字段无意义）
    dead: bool = False        # ★v9 BPState 死亡真值（BuffProbeDB.dead 是脏数据，永不采用）
    mana: float | None = None # ★v9 BPState 蓝量（None=无数据源，门禁 dormant fail-open）


# read_state 最近一次判定的原因（main 循环去重日志用）
_last_reason = ['init']
# probe 缺失 vs reader 在身的冲突起点（sid→ts；PROBE_WINS_GRACE 窗口）
_conflict_since = {}
# probe fresh-不健康的静默起点
_unhealthy_since = [0.0]
# ★2026-12-02 最近一次健康 probe 快照（防抖：短闪烁时沿用）
_last_good_probe = [None]
# ★2026-12-02 probe 抖动防抖（实测：45s 内 29/90 采样报不健康，日志里
# ⏸/▶ 每几秒刷一对，全是假警报）。真因：插件 scan() 每 0.5s 重写 BPState，
# 即使身上没 buff（seen=""）也照写；buffprobe_live 把「seen 空」判成
# healthy=False，于是切场景/光环刷新瞬间就抖一下。
# 修法：不健康的持续时长要超过 PROBE_UNHEALTHY_DEBOUNCE 才认为是真不健康，
# 否则沿用上一拍的可信状态（不静默、不退回 reader）。
PROBE_UNHEALTHY_DEBOUNCE = 8.0
# 健康快照的可用期：超过这么久就不能拿来应急了（场景已换，数据是旧的）
PROBE_SNAPSHOT_TTL = 10.0
# ★注（2026-12-02）：PROBE_UNHEALTHY_DEBOUNCE 本身未在 read_state 使用——
# 真正的抖动源（seen=[] 判不健康）已在 buffprobe_live.normalize 修掉，
# 此处不再对 probe_unhealthy 做防抖（那会破坏「noAPI→静默」的安全语义，
# 是 selftest 明确要求的契约）。常量保留仅供后续参考/外部引用。


def _probe_read():
    """读 probe json；过期/损坏 → None"""
    try:
        d = json.load(open(PROBE, encoding='utf-8'))
        if time.time() - d.get('wall_ts', 0) > WALL_TTL:
            return None
        return d
    except Exception:
        return None


def _state_from_probe(p):
    """BuffProbe 真值 → State。前提：p fresh 且 healthy（调用方已判）。
    v8：fire/spirit/fort 有剩余值，shadow 只能经 seen 判在场（left=None）；
    v9：四键全字段 + mana/dead。"""
    present = {}
    left = {}
    for sid in ORDER:
        fld = {8914: 'fire', 2791: 'spirit', 19852: 'fort', 976: 'shadow'}[sid]
        v = p.get(fld)
        if v is None:
            # v8 无 shadow 字段（left=None）——但 normalize 里 v8 的 shadow 恒为
            # 数字（seen 判定），不会走到这；走到这说明字段缺失，保守按在身处理
            present[sid] = True
            continue
        if v > 0:
            present[sid] = True
            left[sid] = float(v)    # left 可能为 None（v8 shadow 经 seen），Present但未知
    # ★纵深防御：dead/mana 只认 BPState（v9）来源——BuffProbeDB.dead 是历史脏数据
    # （无写入方，恒 True）；即使 probe json 被污染也不采纳无版本门的死亡/蓝量
    _trusted_v9 = (p.get('src') == 'BPState')
    dead = bool(p.get('dead')) and _trusted_v9
    mana = p.get('mana') if (_trusted_v9 and isinstance(p.get('mana'), (int, float))) else None
    # 冲突 grace：probe 说缺失、reader 说在身且剩余充足 → 等一小段再信 probe
    #（probe 采样与按键落地间有亚秒斜坡；真被点掉 probe 会持续报缺）
    try:
        mem = json.load(open(AURA, encoding='utf-8'))
        mem_present = {a['spellId'] for a in mem.get('auras', [])}
    except Exception:
        mem_present = set()
    now = time.time()
    for sid in ORDER:
        if sid in present:
            _conflict_since.pop(sid, None)
            continue
        if sid in mem_present and _conflict_since.get(sid) is None:
            _conflict_since[sid] = now
        if sid in _conflict_since and now - _conflict_since[sid] < PROBE_WINS_GRACE:
            present[sid] = True       # 宽限期内按在身处理，不抢按
    missing = [sid for sid in ORDER if sid not in present]
    urgent = list(missing)
    for sid in ORDER:
        thr = URGENT_LEFT.get(sid)
        lv = left.get(sid)
        if thr is not None and lv is not None and sid not in missing and lv < thr:
            urgent.append(sid)
    _last_reason[0] = 'probe_dead' if dead else 'probe'
    return State(missing if not dead else None, len(missing) == len(ORDER),
                 urgent if not dead else [], left, not dead,
                 dead, mana)


def _state_from_memory():
    """内存 reader → State（原有逻辑 + blind 整份置疑 + 聋 reader 静默）。
    blind：aura 池迁移中，present/missing 都可能是旧池镜像 → 整份不可信。
    聋：最近一次全堆扫（<300s）找到 0 条记录而 probe 曾报有 buff → 记录形状
    漂移/失效，此时 pool_empty 不能当「真空身」去盲按（2026-11-30 04:25 实测：
    sweep 5s 完成但 0 热点，v12 形状判据对当前客户端已失效，probe 顶上后不再依赖）。"""
    try:
        d = json.load(open(AURA, encoding='utf-8'))
        if time.time() - d['ts'] > 5 or d.get('stale'):
            _last_reason[0] = 'reader_stale'
            return State(None, False, [], {}, False)
        if d.get('blind'):
            _last_reason[0] = 'reader_blind'
            return State(None, False, [], {}, False)
        # ★2026-12-02 显式 deaf（判据失效熔断）——优先于 reader_deaf 的时间窗推断。
        # 这比下面的 swept_done<300s 更准：sweep 已停摆几小时但时间窗早过了，
        # 旧逻辑会让 keeper 把「空 auras」当成「真空身」而盲按。
        if d.get('deaf'):
            _last_reason[0] = 'reader_deaf'
            return State(None, False, [], {}, False)
        if not d.get('auras'):
            _sd = d.get('swept_done', 0.0)
            if _sd and time.time() - _sd < 300.0:
                _last_reason[0] = 'reader_deaf'
                return State(None, False, [], {}, False)
        present = set(d.get('present') or [a['spellId'] for a in d['auras']])
        missing = [sid for sid in ORDER if sid not in present]
        left = {a['spellId']: a['end_left_ms'] / 1000.0 for a in d.get('auras', [])}
        urgent = list(missing)
        for sid in ORDER:
            thr = URGENT_LEFT.get(sid)
            if thr is not None and sid not in missing and left.get(sid, 1e9) < thr:
                urgent.append(sid)            # 快到期：掉之前续上
        _last_reason[0] = 'reader'
        return State(missing, len(d['auras']) == 0, urgent, left, True)
    except Exception:
        _last_reason[0] = 'reader_err'
        return State(None, False, [], {}, False)


def read_state() -> State:
    """三层真值合一（见文件头注释）：
    ① probe fresh+健康 → probe 赢；
    ② probe fresh+不健康（noAPI=无光环/读图/死亡/换场景）→ 静默 UNHEALTHY_SILENCE，
       超时仍不健康则退回 reader（防插件坏了永久哑火）；
    ③ probe 不可用（过期/无 json）→ 直接 reader。
    两源打架（probe 缺 vs reader 在）→ PROBE_WINS_GRACE 宽限后信 probe。
    ★2026-12-02：不健康加防抖（PROBE_UNHEALTHY_DEBOUNCE），治日志里的
    ⏸/▶ 刷屏与无意义的 reader 回退。"""
    p = _probe_read()
    if p is not None and p.get('fresh') and p.get('healthy'):
        _unhealthy_since[0] = 0.0
        _last_good_probe[0] = p      # ★保留最近一次健康数据（防抖回退用）
        return _state_from_probe(p)
    if p is not None and p.get('fresh'):
        # fresh 但不健康：当下无光环/读图/死亡/换场景——先静默（但要防抖）
        now = time.time()
        if not _unhealthy_since[0]:
            _unhealthy_since[0] = now
        _bad_for = now - _unhealthy_since[0]
        if _bad_for < UNHEALTHY_SILENCE:
            _last_reason[0] = 'probe_unhealthy'
            return State(None, False, [], {}, False)
        # 持续不健康 → 插件可能坏了，退回 reader（breakers 兑底）
    _unhealthy_since[0] = 0.0
    return _state_from_memory()

# ══ 死亡门禁（2026-11-30，接手待办「死亡/蓝量门禁」落地）══════════
# 考古定案：UnitHealth/UnitIsDead 经 flash_tap 直调双双 stage=0x20（触发即
# 抛错，argmode=3 假 TString 通道从未活体验证过、RunScript 又被门2封禁）
# → API 直调路死。唯一活路 = 色块网格：死亡 ⇔ HP 格=0（死亡时
# UnitHealth('player')=0，网格明文透传，9a5989d 锚劫持修复后可靠）。
# fail-open 语义（重要，勿误读）：读不到（CAL_MISSING/游戏后台）≠死亡，
# 是「宁误补不漏补」——漏补 buff 代价低于误判死亡永不补；死亡期的按键
# 风暴由既有 4 道护栏（退避/震荡熔断/地图门禁/未确认风暴熔断）兑底。
# 蓝量门禁：网格无蓝格、API 直调不可行 → 暂缺数据源，挂起（见交接）。
_DEAD_TTL = 10.0      # 死亡判定缓存秒（死亡态不会瞬时消失）
_ALIVE_TTL = 5.0      # 存活判定缓存秒（防子进程每按键都拉起）

def grid_dead_check(cache):
    """死亡判据（色块网格）：hp==0 → True；明确活 → False；读不到 → None。

    数据源 = 子进程 `pixelbridge.py once`（截屏→CAL 多候选→格解码），
    与 unlocker.read_combat 同款通道（CONTRACT §0 铁律范围：纯截屏零内存）。
    cache: main 局部 dict，死亡/存活双 TTL 缓存（子进程 ~0.3-1s，不能每轮拉）。
    """
    now = time.time()
    if now < cache.get('until', 0):
        return True
    if cache.get('alive_until', 0) > now:
        return False
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run(
            [sys.executable, os.path.join(here, '..', 'pixelbridge.py'), 'once'],
            capture_output=True, text=True, timeout=20,
            encoding='utf-8', errors='replace',
            cwd=os.path.join(here, '..'),
            creationflags=0x08000000)  # CREATE_NO_WINDOW：keeper 常驻后台，
            # 不加这个每次死亡检测都给用户弹一个黑框（2026-12-08 用户投诉）
        line = [l for l in (r.stdout or '').splitlines() if l.startswith('{')]
        if not line:
            return None
        vals = (json.loads(line[-1]) or {}).get('values')
        hp = vals.get('hp') if isinstance(vals, dict) else None
        # ★2026-11-30 增量 48：蓝量门禁数据源（MANA 格）。/reload 前旧布局
        # 无此格 → mana=None → 门禁 dormant（fail-open，宁误补不漏补不变）；
        # /reload 后 MANA 格上线，低于 MANA_MIN 拒发键（蓝不够施法必败）。缓存
        # 10s（蓝量回复慢，10s 内的读数足够门禁用）。
        if isinstance(vals, dict):
            m = vals.get('mana')
            if isinstance(m, (int, float)):
                cache['mana'] = float(m)
                cache['mana_ts'] = now
        if hp == 0:
            cache['until'] = now + _DEAD_TTL
            return True
        if isinstance(hp, int) and hp > 0:
            cache['alive_until'] = now + _ALIVE_TTL
            return False
        return None
    except Exception:
        return None

def log(msg):
    """毫秒级时间戳（2026-11-28：秒级精度不足以定位延迟）
    ★2026-11-30：加 4MB 轮转（原无限增长，体感日志难查旧账）"""
    t = time.time()
    line = f"{time.strftime('%H:%M:%S', time.localtime(t))}.{int(t % 1 * 1000):03d} {msg}"
    print(line, flush=True)
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 4 * 1024 * 1024:
            os.replace(LOG, LOG + '.1')
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


# 延迟追踪：从「首次看到缺失」到「确认补上」的全链路打点
_trace = {}

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    global hwnd, PID
    # main 循环运行态（静默去重游标 / 蓝量日志节流），函数属性挂载避免全局命名空间污染
    main._last_silent = ['init']
    main._last_mana_log = 0.0
    main._bg_logged = False   # ★2026-12-01 前台门禁去重游标：进后台/回前台各打一次
    hwnd = None
    t0w = time.time()
    while not ensure_hwnd():
        if time.time() - t0w > 3600:
            print('game window not found (1h), exit'); return
        print(f'game window not found (pid={PID}), retry 10s...', flush=True)
        time.sleep(10)
    log(f'buff_keeper start hwnd={hwnd:#x} pid={PID}')
    try:
        with open(r'D:\tdsh\wow\tools\keeper.pid', 'w') as f:
            f.write(str(os.getpid()))   # ★2026-11-30：auto_recover 看护用
    except Exception:
        pass
    last_press = 0.0
    t0 = time.time()
    fail_streak = 0       # 连续确认失败计数（防死循环：失败 → 指数退避）
    backoff_until = {sid: 0.0 for sid in ORDER}   # 退避按键独立（不冻结其他键）
    empty_streak = 0      # 连续「池为空」计数（≥3 次才信真空，防池漂移误按）
    ok_time = {sid: time.time() for sid in ORDER}   # 最近一次确认/刷新成功的时刻（续期保护基准）
    _osc = {sid: 0 for sid in ORDER}   # ★2026-11-30 震荡计数：补上后 OSCTT 秒内又缺失的次数
    map_gate_until = 0.0   # ★2026-11-30 地图门禁：≥2 同时真缺失 → 暂停发键（过地图指纹）
    map_gate_armed = True  # 门禁一次性武装：用掉后须等全员在身才重新武装（防门禁死循环）
    _dead_cache = {}       # 死亡门禁缓存（grid_dead_check 传参，见上方 _DEAD_TTL）
    last_target = None      # 公平轮转游标：上次尝试的键（修 2026-11-28 饿死 bug）
    while time.time() - t0 < dur:
        st = read_state()                 # 具名结构：改字段不再怕解包错位
        missing_detect = st.missing       # 原始缺失（仅真缺失，不含快到期）——T0 打点用
        missing, pool_empty, urgent_list, left_sec = st.missing, st.pool_empty, st.urgent, st.left
        now = time.time()
        if missing is None:
            empty_streak = 0
            # ★2026-11-30 静默原因去重日志：probe_unhealthy（读图/死亡/无光环）、
            # reader_blind（池迁移）、probe_dead（v9 死亡真值）等只打一次，恢复时打一次
            if _last_reason[0] != main._last_silent[0]:
                main._last_silent[0] = _last_reason[0]
                if _last_reason[0] == 'probe_dead':
                    log('💀 probe 报死亡（BPState v9）——停手，复活自动恢复')
                elif _last_reason[0] == 'probe_unhealthy':
                    log(f'⏸ probe 不健康（无光环/读图/死亡？）——静默，≤{UNHEALTHY_SILENCE:.0f}s 后退回 reader')
                elif _last_reason[0] == 'reader_blind':
                    log('⏸ reader 盲区（aura 池迁移）——整份置疑，等 sweep 重建')
                elif _last_reason[0] == 'reader_deaf':
                    log('⏸ reader 判据失效（sweep 连续 0 命中熔断）——靠 probe，reader 不参与')
                elif _last_reason[0] in ('reader_stale', 'reader_err'):
                    log(f'⏸ 数据不可信（{_last_reason[0]}）——静默')
                else:
                    log(f'⏸ 静默（{_last_reason[0]}）')
            time.sleep(SCAN_INTERVAL)
            continue
        if main._last_silent[0]:
            log(f'▶ 恢复（数据源 {_last_reason[0]}）')
            main._last_silent[0] = ''
            # ★2026-12-08：数据源恢复即清 fail_streak——盲区期的未确认不算
            #   按键失败（02:02:19 那种 4 连败接 60s 退避的误诊链从源头剪断）。
            fail_streak = 0
        # ★2026-11-30 蓝量门禁：双数据源——①v9 BPState.mana（reload 后即有）；
        # ②网格 MANA 格（grid_dead_check 子进程顺手带回，10s 缓存）。两者都无
        # （v9 未激活 + /reload 前旧布局）→ dormant fail-open，绝不因无数据停摆。
        _mana = st.mana
        if _mana is None and time.time() - _dead_cache.get('mana_ts', 0) < 10:
            _mana = _dead_cache.get('mana')
        if isinstance(_mana, (int, float)) and _mana < MANA_MIN:
            if now - main._last_mana_log > 60:
                main._last_mana_log = now
                _src = 'BPState' if st.mana is not None else '网格MANA格'
                log(f'⚡ 蓝量不足（{_mana:.0f} < {MANA_MIN:.0f}，源 {_src}）——本轮不发键')
            time.sleep(SCAN_INTERVAL)
            continue
        if pool_empty:
            empty_streak += 1
            if empty_streak < 3:
                # 池空可能是漂移中，等下一次确认
                time.sleep(SCAN_INTERVAL)
                continue
            # 连续 3 次池空 → 真空（buff 真没了）→ 全部视为缺失
            # ★2026-11-28：此处原有无条件 fail_streak=0——池空时探测键必然失败
            # → 下一轮又池空 → 退避/熔断永远归零（指数退避卡在 30s、熔断永不触发）。
            # 池空只说明状态，不代表上次失败可原谅，故不再清零 fail_streak。
            missing = list(ORDER)
        else:
            empty_streak = 0
        # ★延迟追踪：真缺失首次被发现时打点（毫秒级）
        for sid in missing_detect:
            if sid not in _trace:
                _trace[sid] = {'seen': now}
                log(f'[T0] 检测到 {KEYMAP[sid][1]} 缺失')
        # ★2026-11-30 地图门禁（用户实测：跨地图反复挂 buff，00:19 那次 21 连按）。
        # 过地图时整个 aura 池搬很远，±16MB 复核也够不着（交接实测 hot 2→20 窗），
        # reader 判缺失 → keeper 开按 → 读图中键被吞 → 8s 封顶退避重试 → 45s sweep
        # 期间连按 6-21 次。熔断 d8cd620 治不了它：那条指纹是「确认成功后又缺失」，
        # 这里是「从未确认成功」。指纹：≥2 个 buff 同时真缺失——手动一次只能点掉一个，
        # 同时多缺几乎只有过地图/传送。门禁 10s 不发键，等 ±16MB 复核/sweep 找回；
        # 期间缺失缩到 1 个（复核命中）立即解除。一次性武装：门禁用掉后须等全员在身
        # 才重新武装，否则「门禁到期仍缺」会无限门禁（那种交给未确认风暴熔断兑底）。
        if len(missing_detect) >= 2:
            if map_gate_armed and now >= map_gate_until:
                map_gate_until = now + 10.0
                map_gate_armed = False
                log(f'⚡ {len(missing_detect)} 个 buff 同时缺失——疑似过地图/池重建，门禁 10s 不发键')
        else:
            map_gate_armed = True
        if now < map_gate_until:
            if len(missing_detect) >= 2:
                time.sleep(SCAN_INTERVAL)
                continue
            map_gate_until = 0.0     # 缺失已缩到 ≤1：复核大概率已找回，提前解除
        if not missing:
            # ★2026-11-29：按「剩余时间」判定，不再按「上次刷新经过多久」。
            # ★2026-11-30 删 20% 例行刷新：missing 只剩 probe 真值判定——
            # 真缺失（掉了）+ 快到期（在身且剩 <15%）。在身不到期 → 不碰。
            missing = list(urgent_list)   # urgent_list 已含真缺失 + 快到期两类
            if not missing:
                _trace.clear()      # 全员正常 → 清追踪
                time.sleep(SCAN_INTERVAL)
                continue
        if now - last_press < GCD:
            time.sleep(min(GCD, 0.02))      # 毫秒级：GCD 通常 50ms，睡 20ms 即可
            continue
        target = None
        # ★公平轮转（2026-11-28 修饿死 bug）：原按 ORDER 顺序取第一个不在退避期的，
        # 但一次尝试 ~17s、失败退避才 30s → 排头的心火总比「轮到排尾的韧」先到期，
        # 韧从 17:27 起 25 分钟一次没补过。改为从「上次尝试的下一个」开始轮，保证三键都轮到。
        _start = (ORDER.index(last_target) + 1) if last_target in ORDER else 0
        for _k in range(len(ORDER)):
            sid = ORDER[(_start + _k) % len(ORDER)]
            if sid not in missing:
                continue                      # 本轮不缺（不在 missing 列表里）
            if now < backoff_until[sid]:
                continue                      # 该键在退避期，跳过（不阻塞其他键）
            # ★2026-11-30 删 KEY_CD 统一门：missing 只剩真缺失/快到期两类，
            # 前两条分支 break 即选，无需再查统一冷却。防连按靠 URGENT_CD=5s 短保护
            #（防 reader 刷新前旧值竞态，实测 21:48:10/11 心火补两遍）+ 震荡熔断 + 退避。
            if sid in missing_detect:
                # ★2026-11-30 风暴熔断：补上后 OSCTT 秒内又缺失 = 震荡（reader 失明
                # 指纹，实测 00:08-00:25 心火 32 次连补全由此起）。补键治不了失明，
                # 计满 OSCHIT 次让该键歇 OSC_COOL，等 sweep 全堆扫重建 hot 窗口。
                if now - ok_time.get(sid, 0) <= OSCTT:
                    _osc[sid] = _osc.get(sid, 0) + 1
                    if _osc[sid] >= OSCHIT:
                        backoff_until[sid] = now + OSC_COOL
                        log(f'⚡ {KEYMAP[sid][1]} {OSCHIT} 次震荡（补上{OSCTT:.0f}s内又缺失）'
                            f'——判 reader 失明，停 {OSC_COOL:.0f}s 等 sweep 重建')
                        _osc[sid] = 0
                        continue
                else:
                    _osc[sid] = 0          # 距上次成功已超过震荡窗，计数复位
                target = sid                      # 真缺失：立刻补，无任何冷却
                break
            if sid in urgent_list and (now - ok_time.get(sid, 0)) >= URGENT_CD:
                target = sid                      # 快到期：过了短保护期才续
                break
        if target is None:
            time.sleep(SCAN_INTERVAL)
            continue
        if not ensure_hwnd():
            log('game window lost, re-probing...')
            time.sleep(5)
            continue
        # ★2026-12-01 前台门禁（用户定案）：只在游戏处于前台时才补 buff。
        # 后台期间静默（进/出各打一次日志，不刷屏），绝不抢焦点；用户回前台
        # 后下一轮自动恢复。注意：这里不计 fail_streak——不是投递失败，是主动等。
        if user32.GetForegroundWindow() != hwnd:
            if not main._bg_logged:
                log('⏸ 游戏不在前台——暂停补挂（回前台自动恢复，绝不抢焦点）')
                main._bg_logged = True
            time.sleep(SCAN_INTERVAL)
            continue
        if main._bg_logged:
            main._bg_logged = False
            log('▶ 游戏回前台——恢复补挂')
        ch, name = KEYMAP[target]
        if not keymux.free():
            log('让路 pixelbridge（1.4s 内有发键），稍后重试')
            time.sleep(SCAN_INTERVAL)
            continue
        # ★2026-11-30 死亡门禁：hp==0（死亡/幽灵）停补；unknown → fail-open 放行。
        if grid_dead_check(_dead_cache):
            log('💀 网格 HP=0（死亡/幽灵）——暂停补 buff（死亡门禁）')
            time.sleep(SCAN_INTERVAL)
            continue
        # ★2026-11-29 关键修复：记录按键前的剩余时间，用于「续期」类补挂的真实确认。
        # 旧确认判据是「target not in missing」——但快到期续期时它本来就在 present 里，
        # 死亡时残留记录也在 present 里 → 按键根本没生效也立即判「确认成功」。
        # 实测：神圣之灵掉到 428s 后被每 5 秒「补上」40 次，剩余时间却没涨过（僵尸记录）。
        # 新判据：续期必须看到剩余时间实际增加，才能算成功。
        # ★2026-12-08 友善目标门（02:02:08-17 韧 5 连败实锤根因）：
        #   神圣之灵/韧/暗影防护是单体友善 buff——当前目标是友方时施法落在
        #   目标身上（或被「已有更强法术」拒绝），自己的 buff 永远补不上 →
        #   连败 → 60s 长退避误诊 → 用户裸奔 2.5min（02:01:55→02:04:26 实锤）。
        #   frd 来自 BPState v12（'0'=敌对 '1'=友善）。友善 → 本轮跳过（短退避），
        #   不计 fail_streak（主动等，非投递失败）；目标清空/切敌后自动恢复。
        #   ★2026-12-11 修复（实锤 tools/_prod_logs/keeper.log 00:36:25→00:39:16）：
        #   心灵之火 T0→T2 全链路 170s，中间 ~15 连「frd=1 跳过」——心火是纯自身
        #   buff，目标友善与否根本不影响落点，受门纯属白等（用户体感「不补buff」）。
        #   门只用于会落在目标身上的神圣之灵/韧/暗影防护（_FRD_GATE）。
        _p = _probe_read()
        if target in _FRD_GATE and _p and _p.get('frd') == '1':
            log(f'⏭ {name}：当前目标友善（frd=1），单体 buff 会落到目标身上——本轮跳过')
            backoff_until[target] = time.time() + 5.0
            last_target = target
            time.sleep(GCD)
            continue
        _left_before = left_sec.get(target)   # None=真缺失（不在 present）
        _t_press = time.perf_counter()
        # ★2026-12-01 用户定案：只在游戏前台时才补。press_char 后台返回 False，
        # 主循环走下方「投递失败」退避路径（回前台后下一轮自动补上）。
        sent = press_char(ch)
        _press_ms = (time.perf_counter() - _t_press) * 1000
        if target in _trace:
            log(f'[T1] {name} 发键完成 {_press_ms:.0f}ms'
                f'（距 T0 {(time.time()-_trace[target]["seen"])*1000:.0f}ms）')
        # ★2026-11-28 审查修复：press_char 返回 False（焦点获取失败/ SendInput 失败）
        # 表示一个键都没发出去。原实现只在日志里加个「投递失败」字样，却照常
        # 更新 ok_time、打 ✓、清 fail_streak——失败被静默记成成功，且熔断器
        # 永远收不到信号。SendInput 换通道后焦点失败概率显著上升，必须硬处理。
        if not sent:
            fail_streak += 1
            # ★2026-11-29 撤销「6次→全员停300秒」：那是基于「客户端拦截合成按键」的
            # 错误假设（真因是 INPUT 结构体少写 union，已修）。现在失败几乎都是
            # 「游戏不在前台/用户在打字/背包开着」——按累计次数温和拉长，封顶 60s，
            # 绝不整体停摆。用户一回游戏，下一轮就能补上，不用等 5 分钟。
            wait = min(0.3 * (2 ** (min(fail_streak, 6) - 1)), 8)
            backoff_until[target] = time.time() + wait
            if fail_streak >= 6:
                log(f'⚠ {name} 连续{fail_streak}次补不上（游戏不在前台/在打字？）'
                    f'——单键退避{wait:.0f}s，其余键照常')
            last_target = target      # 仍轮转，避免卡死单个键
            log(f'✗ {name} 投递失败（连续{fail_streak}次），退避 {wait}s')
            time.sleep(GCD)
            continue
        keymux.stamp()   # 登记：pixelbridge 的 gcdleft 门由此知情
        last_press = now
        last_target = target        # 公平轮转：下次从它的下一个开始
        log(f'补 {name}（按 {ch}）→ 等待确认')
        # ★2026-11-30：删掉「例行刷新发完即 ✓」的短路（交接 P1 首选）。
        # 旧行为没落地也打 ✓（交接文档原话：✓ 不可信）；现在例行刷新与紧急续期走
        # 同一条确认路径——buff 本就在 present，确认判据自然是「剩余真涨 >+0.5s」，
        # 失败同样并入退避。这样两种路径的 ✓ 都代表「读到剩余确实增加了」。
        ok = False
        _now_left = None
        # ★2026-11-28 提速：原 30×0.5s=15s 窗口。reader 现 25ms 刷新，实测施法
        # 落地到记录可读约 200-600ms（客户端内部处理），故改 25ms 轮询、上限 3s，
        # 平均确认延迟从 ~1s 降到 ~300ms；超时仅作兜底。
        # ★2026-11-29 新判据（见 _left_before 注释）：
        #   - 真缺失（_left_before is None）：present 里出现 target 即成功。
        #   - 续期（_left_before 有值）：剩余必须比按键前明显增加（>+0.5s，容忍 reader 抖动），
        #     否则视为按键没生效（游戏不在前台/死亡/僵直）——不能再盲目判成功。
        # ★2026-11-29 提速：原 3.0s 确认超时。实测施法落地到 reader 可读 ~150-200ms，
        # 3 秒纯属浪费——游戏不在前台时第一次补失败要干等 3 秒才重试（实测 5 秒才补上）。
        # 窗口 1.2s（CONFIRM_TIMEOUT）：正常补 200ms 内就确认；真失败 1.2s 后快速重试。
        t_ok0 = time.time()
        while time.time() - t_ok0 < CONFIRM_TIMEOUT:
            time.sleep(0.025)
            st2 = read_state()
            if st2.missing is None:
                continue
            if target not in st2.missing:
                if _left_before is None:
                    ok = True                 # 真缺失 → 出现了就算补上
                    break
                _now_left = st2.left.get(target, 0.0)   # 初始化在循环外，成功日志用
                # 续期成功 = 剩余时间确实跳涨（施法刷新了持续时间）
                if _now_left > _left_before + 0.5:
                    ok = True
                    break
                # 否则：还在 present 但剩余没涨 → 按键无效，继续等（最终超时判失败）
        if ok:
            if target in _trace:
                _total = (time.time() - _trace[target]['seen']) * 1000
                log(f'[T2] {name} 确认补上 ← 全链路 {_total:.0f}ms'
                    f'（其中发键 {_press_ms:.0f}ms、确认轮询 {(time.time()-t_ok0)*1000:.0f}ms）')
                _trace.pop(target, None)
            if _left_before is None:
                log(f'✓ {name} 已补上')
            else:
                log(f'✓ {name} 续期确认（剩余 {_left_before:.0f}s→{_now_left:.0f}s）')
            ok_time[target] = time.time()
            fail_streak = 0
        else:
            fail_streak += 1
            # ★2026-11-29 撤销「6次→全员停300秒」：见上方同款注释。基于已被证伪的
            # 「客户端拦截」假设；现在失败几乎都是游戏不在前台/在打字。单键温和退避，
            # 其余键照常，绝不整体停摊 5 分钟。
            # ★2026-11-30 未确认风暴熔断：连续 ≥4 次「键发出去了但没落地」= 读图中/
            # 后台/僵直，8s 封顶重试只会对着读图屏空按（00:19 实测 21 连按就是它，
            # 与 d8cd620 的震荡熔断互补：那条治「成功后又缺」，这条治「从未成功」）。
            # 连续 4 次起改 60s 长退避，盖过 reader sweep 盲区（~45s）；单键退避，其余键照常。
            if fail_streak >= 4:
                # ★2026-12-08 误诊修复：60s 长退避的前提是「读图盲区/sweep 重建」，
                #   但 probe 健康时该前提不成立（02:02:19 实锤：把「按键没生效」
                #   误诊成「读回像死值」，probe 02:02:38/02:03:21 两次自证复活，
                #   用户裸奔 2.5min）。probe fresh+健康 → 维持 ≤8s 短退避；
                #   仅数据源真不可用时才 60s。
                _pbk = _probe_read()
                if _pbk and _pbk.get('fresh') and _pbk.get('healthy'):
                    wait = min(0.3 * (2 ** (min(fail_streak, 6) - 1)), 8)
                    if fail_streak == 4:
                        log(f'⚡ {name} 连续{fail_streak}次未确认——probe 健康非读图盲区，'
                            f'维持 ≤{wait:.0f}s 短退避（不再 60s）')
                else:
                    wait = 60.0
                    if fail_streak == 4:
                        log(f'⚡ {name} 连续{fail_streak}次未确认——疑似读图/僵直，改 60s 长退避等 sweep 重建')
            else:
                wait = min(0.3 * (2 ** (min(fail_streak, 6) - 1)), 8)
            backoff_until[target] = time.time() + wait
            if fail_streak >= 6:
                log(f'⚠ {name} 连续{fail_streak}次未确认（游戏不在前台/在打字？）'
                    f'——单键退避{wait:.0f}s，其余键照常')
            log(f'✗ {name} 未确认（连续{fail_streak}次），退避 {wait:.0f}s（可能你在打字/按键失效）')
        time.sleep(GCD)
    log('buff_keeper exit')

if __name__ == '__main__':
    main()
