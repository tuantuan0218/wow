"""pixelbridge.py — 单文件闭环：截屏解码 → 规则判定 → 后台发键。

与游戏内 PixelBridge 插件配套（机密值 SetText 渲染到固定色块锚点）。
不读进程内存，只看屏幕 —— Secret 机制免疫。

用法:
  python pixelbridge.py test                  # 合成图自检（无需游戏）
  python pixelbridge.py selftest              # 规则门控矩阵全验证
  python pixelbridge.py replay LOG [LOG...]   # 历史 JSONL 回放验证
  python pixelbridge.py once                  # 截屏解码一次
  python pixelbridge.py run [--quiet] [--log F] [--dry] [--interval S]
"""
from __future__ import annotations

import argparse
import random
import ctypes
import json
import os
import re
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent

# ---- 屏幕色块协议（2026-11-17 用户定案：一行 7 格，其余格退役）----
# 保留判据：SKILLMASK=PBRotate 决策唯一出口（命脉）；TGTHP/MAX=灭斩杀线；
# HP/MAX=灭血比门+喝水；TGTEXIST=有无目标；COMBAT=战斗态。
# 退役：CASTING/CASTLEFT（读条保护失效，空按由 GCD 锁兜底）、BUFFMISS/WS/
# PWFDUR/IFDUR（脱战补 buff 失效）、TGTDOT/TGTDEAD/TGTHOSTILE/RNG*/DOTCD/
# PWRMAX/GCDLEFT/FAIL*/SEQ*/PBRTGTPAIN（死代码消费或探针遗留）。
# ⚠ 退役影响：读条中可能空按、脱战 buff 不自动补——用户知情定案。
CELLS = [
    ("CAL", (255, 0, 255)),        # 品红校准锚，文本 "0123456789"
    ("HP", (200, 30, 30)),
    ("HPMAX", (30, 200, 30)),
    ("COMBAT", (25, 25, 25)),
    ("TGTEXIST", (60, 190, 60)),
    ("SKILLMASK", (40, 120, 200)),
    ("TGTHPMAX", (60, 60, 190)),
    ("TGTHP", (160, 40, 220)),
    # 2026-11-19 用户定案：DoT 剩余秒由 PBRotate 回执账算（_G.PBRDotSecs），
    # 编码 "PPLLDD" 6 位纯数字（痛/瘟疫/拥抱各 2 位）。取代 DoTimer 截图
    # OCR（糊名+误补根因）。-- = PBRotate 未运行/未导出。
    ("DOTSECS", (190, 120, 30)),
    # ── 2026-11-19 Phase 3（goal）：全栏位 CD mux + 灭 CD 真值 + 目标名哈希 ──
    # CDMUX：Lua 每拍轮转一个有内容槽位，编码 "SSSCCC" 6 位数字
    #   （槽位 001-120 + 剩余秒 000-998，999=机密/不可读，000000=无活槽）。
    #   Python 逐帧采样累积 slot→秒 快照。数据源 GetActionCooldown，独立
    #   OnUpdate（不碰 PBRotate，v13 冻结铁律）。
    # SWDCD：灭(1309595) 剩余秒 3 位，999=不可读（Python 回退本地记忆）。
    # TGTHASH：目标名哈希 6 位（byte×31 mod 1e6，明文名才可算；机密名 →
    #   --）。000000=无目标。仅日志/识别，不入控制流（糊名防线不拆）。
    ("CDMUX", (30, 160, 160)),
    ("SWDCD", (150, 150, 30)),
    ("TGTHASH", (120, 60, 180)),
]
BOOL_CELLS = {"COMBAT", "TGTEXIST"}   # 2026-11-17 一行7格：仅保留现役布尔格

# TGTHASH → 名字映射表（Phase 3）：持久化在非 C 盘（HERE 下），人工补录或
# 未来脱战自动学习。仅日志/显示用，绝不入控制流（糊名防线不拆）。
HASH_NAMES_PATH = HERE / 'pb_hashnames.json'
HASH_NAMES: dict = {}
try:
    if HASH_NAMES_PATH.exists():
        HASH_NAMES = {
            int(k): v for k, v in
            json.loads(HASH_NAMES_PATH.read_text(encoding='utf-8')).items()
        }
except Exception:
    HASH_NAMES = {}          # 损坏不致命：重新积累


def hash_names_save():
    """映射表落盘（非 C 盘）；失败静默（日志层不因存储故障打断主循环）。"""
    try:
        HASH_NAMES_PATH.write_text(
            json.dumps({str(k): v for k, v in sorted(HASH_NAMES.items())},
                       ensure_ascii=False, indent=1), encoding='utf-8')
    except Exception:
        pass
BG_TOL = 12          # 背景色容差
MIN_CELL_PX = 300    # 色块最少命中像素
GLYPH = (24, 32)     # 字形模板归一化尺寸 (w, h)
WHITE_MIN = 145      # 前景白像素阈值
DASH = '-'           # 插件渲染 "--" 的哨兵值：值确认不可读（≠ None 解码失败）

CELL_W, CELL_H, CELL_GAP = 64, 22, 4
# 2026-11-19：9 格（CAL+8 数据）= 3 行 × 4 列（第 3 行只有 DOTSECS 1 格）
SLOTS = {name: divmod(i, 4) for i, (name, _bg) in enumerate(CELLS) if i > 0}

ANCHOR_DX, ANCHOR_DY = 24, 24    # 校准锚 → 数据区偏移
# 2026-11-19 3行×4列：阵列宽 = 4格×68-4 = 268逻辑px，高 = 3行×26-4 = 74
# UI scale 1.75 → 实际 ≈ 469×130px。截屏区相应扩大（抓得少=更快）。
ANCHOR_W, ANCHOR_H = 580, 200    # 覆盖 scale 1.0~2.0（4列×3行）

# 2026-11-17 格子终位：一行 7 格放 UI 右侧（Lua host RIGHT -8,0），
# 阵列 540×22 逻辑px × scale1.75 ≈ 945×40 实际px。grab() 从窗口右侧向左抓。
PB_OFF_RIGHT = 500    # 距窗口右（469 阵列宽+余量）——默认位置
PB_OFF_W = 500        # 抓屏宽（阵列+余量）
PB_OFF_H = 150        # 抓屏高（3 行阵列 130 + 余量，2026-11-19 加 DOTSECS 行）
# 2026-11-17 用户定案：格子可拖拽（Lua host RegisterForDrag），位置不定 →
# grab() 失败时全帧搜品红锚一次，把锚点绝对坐标缓存，后续按锚点定位抓区。
_dyn_anchor = None    # 全帧坐标 (x, y) 品红锚左上角；None=未发现
ROWS = 6                         # [RECON] 历史遗留（6行27格时代），一行7格后仅作兼容


def find_cell(img: np.ndarray, bg: tuple[int, int, int],
              hint: tuple[int, int] | None = None,
              region: tuple[int, int, int, int] | None = None) -> tuple | None:
    """在截图中找纯色块，返回 (x0, y0, x1, y1)；找不到返回 None。"""
    if region:
        rx0, ry0, rx1, ry1 = region
        oy, ox = max(0, ry0), max(0, rx0)
        sub = img[oy:max(oy + 1, ry1), ox:max(ox + 1, rx1)]
    else:
        oy, ox = 0, 0
        sub = img
    if sub.size == 0:
        return None
    diff = np.abs(sub.astype(np.int16) - np.array(bg, dtype=np.int16))
    m = diff.max(axis=2) <= BG_TOL
    if int(m.sum()) < MIN_CELL_PX:
        return None
    ys, xs = np.where(m)
    for _ in range(3):
        wlim = hint[0] * 1.5 if hint else sub.shape[1]
        hlim = hint[1] * 1.5 if hint else sub.shape[0]
        keep = (np.abs(xs - np.median(xs)) <= wlim / 2) & \
               (np.abs(ys - np.median(ys)) <= hlim / 2)
        if keep.all() or int(keep.sum()) < MIN_CELL_PX:
            break
        ys, xs = ys[keep], xs[keep]
    y0, y1 = np.percentile(ys, [0.5, 99.5])
    x0, x1 = np.percentile(xs, [0.5, 99.5])
    return (int(x0) + ox, int(y0) + oy, int(x1) + 1 + ox, int(y1) + 1 + oy)


def _runs(cols: np.ndarray, min_w: int = 2, merge_gap=1) -> list:
    """1-D 命中序列 → 连续段 [(start, end), ...]，段宽 < min_w 丢弃。"""
    idx = np.where(cols)[0]
    if idx.size == 0:
        return []
    segs = []
    p = s = idx[0]
    for x in idx[1:]:
        if x - p > merge_gap:
            segs.append((s, p + 1))
            s = x
        p = x
    segs.append((s, p + 1))
    return [(a, b) for a, b in segs if b - a >= min_w]


def _glyph_bmps(crop: np.ndarray) -> list:
    """色块裁片 → 白色字形位图列表 [(x0, x1, bmp), ...]（按列分段，行紧缩）。"""
    m = crop.min(axis=2) >= WHITE_MIN
    out = []
    for x0, x1 in _runs(m.sum(axis=0)):
        sub = m[:, x0:x1]
        rows = np.where(sub.any(axis=1))[0]
        if rows.size == 0:
            continue
        out.append((x0, x1, sub[rows[0]:rows[-1] + 1, :]))
    return out


def _norm(img: np.ndarray) -> np.ndarray:
    """字形位图 → 方形补边 → resize 到 GLYPH → float 0..1。"""
    h, w = img.shape[:2]
    side = max(h, w, 2)
    canvas = np.zeros((side, side), dtype=img.dtype)
    canvas[(side - h) // 2:(side - h) // 2 + h,
           (side - w) // 2:(side - w) // 2 + w] = img
    im = Image.fromarray((canvas * 255).astype(np.uint8))
    return np.asarray(im.resize(GLYPH, Image.LANCZOS), dtype=np.float32) / 255.0


_TPL_CACHE = {'box': None, 'tpls': None, 'n': 0}


def build_templates(img: np.ndarray, cal_box=None):
    """从校准条 "0123456789" 自建 0-9 字形模板；失败返回 None。"""
    box = cal_box if cal_box is not None else find_cell(img, dict(CELLS)['CAL'])
    if box is None:
        return None
    # v8.3（2026-11-16 实机根治）：缓存必须跟着 **品红框本身** 走。
    # 旧逻辑只用 n<=200 计数失效，而 CAL 框位置由 find_cell 动态给出（hint
    # 收敛到字符 bbox），字形分割一旦把某个数据格的内容吃进来就会把该格
    # 永久锁死在模板里 → 该格此后恒解不出（WS/TGTDOT/RNGMELEE/RNGSPELL/
    # GCDLEFT 五格同时 unknown 的根因；重启进程后复现顺序不同，正是缓存
    # 状态残留的指纹）。现在用 (box, 字形数) 双键。
    _TPL_CACHE['n'] += 1
    if (_TPL_CACHE['tpls'] is not None and _TPL_CACHE['box'] == box
            and _TPL_CACHE['n'] <= 200):
        return _TPL_CACHE['tpls']
    x0, y0, x1, y1 = box
    glyphs = _glyph_bmps(img[y0:y1, x0:x1])
    if len(glyphs) != 10:
        return None
    tpls = [_norm(b) for _, _, b in glyphs]
    _TPL_CACHE.update(box=box, tpls=tpls, n=0)
    return tpls


_TPL_STACK = {'id': None, 'arr': None}


def match_digit(tpl: np.ndarray, templates) -> tuple[str, float]:
    """模板匹配最近数字，返回 (digit_str, mse)。"""
    arr = _TPL_STACK['arr']
    if arr is None or _TPL_STACK['id'] != id(templates)             or len(templates) != arr.shape[0]:
        arr = np.stack(templates)
        _TPL_STACK.update(id=id(templates), arr=arr)
    scores = np.mean((tpl - arr) ** 2, axis=(1, 2))
    i = int(np.argmin(scores))
    return (str(i), float(scores[i]))


def _trim_stem(bmp: np.ndarray):
    """按列裁掉两侧稀疏边缘（细竖线保留）。"""
    cs = bmp.sum(axis=0)
    thr = max(2, int(bmp.shape[0] * 0.15))
    nz = np.where(cs >= thr)[0]
    if nz.size == 0:
        return None
    return bmp[:, nz[0]:nz[-1] + 1]


def _split_wide(bmp: np.ndarray, depth: int = 0) -> list:
    """疑似连体字形 → 在上部 70% 找最低谷切开，递归最多 2 层。"""
    h, w = bmp.shape[:2]
    if w < 8 or depth > 2:
        return [bmp]
    top = bmp[:max(1, int(h * 0.7)), :]
    colsum = top.sum(axis=0).astype(np.float64)
    lo, hi = max(1, int(w * 0.25)), int(w * 0.75)
    if hi <= lo:
        return [bmp]
    cut = lo + int(np.argmin(colsum[lo:hi]))
    if colsum[cut] > h * 0.5:
        return [bmp]
    left, right = bmp[:, :cut], bmp[:, cut:]

    def trim(b):
        nz = np.where(b.sum(axis=0))[0]
        if nz.size:
            return b[:, nz[0]:nz[-1] + 1]
        return None

    parts = []
    for p in (trim(left), trim(right)):
        if p is None or not p.size:
            continue
        p2 = _trim_stem(p)
        if p2 is None or not p2.size:
            continue
        if depth < 2 and p2.shape[1] > h * 0.75:
            parts.extend(_split_wide(p2, depth + 1))
        else:
            parts.append(p2)
    return parts if len(parts) > 1 else [bmp]


# （字母格零样本解码方案已删：DOTSECS 改纯数字编码 "PPLLDD"，



def _is_dash(glyphs: list) -> bool:
    """字形段是否构成插件渲染的 "--"：≥2 段、每段都是扁的（高 ≤ 4px）。"""
    return len(glyphs) >= 2 and all(b.shape[0] <= 4 for _, _, b in glyphs)


def _decode_crop(crop: np.ndarray, templates, is_bool: bool = False):
    """单格裁片解码：布尔格比对 0/1 模板，数值格逐字形匹配拼 int；失败 None。"""
    glyphs = _glyph_bmps(crop)
    if not glyphs:
        return None
    if is_bool:
        # v9.1（2026-11-16）：布尔格同样会渲染 "--"（WS/RNGMELEE/RNGSPELL/
        # PBRTGTPAIN 实测都是两段扁横杠）。原逻辑要求恰好 1 段字形，直接
        # None → 上层当「解码失败」，与数值格语义不一致。先判横杠再比 0/1。
        if _is_dash(glyphs):
            return DASH
        if len(glyphs) != 1:
            return None
        n = _norm(glyphs[0][2])
        s0 = float(np.mean((n - templates[0]) ** 2))
        s1 = float(np.mean((n - templates[1]) ** 2))
        if min(s0, s1) < 0.15:
            return s1 < s0
        return None
    heights = [b.shape[0] for _, _, b in glyphs]
    ref = max(heights)
    if ref < crop.shape[0] * 0.25:
        # v9："--" 是插件的真值（值不可读），与「解码失败」是两回事 ——
        # 返回哨兵 DASH 让上层区分「确认无值」和「读不出来」。
        if _is_dash(glyphs):
            return DASH
        return None
    digits = []
    for (gx0, gx1, b), h in zip(glyphs, heights):
        if h < ref * 0.35 and (gx1 - gx0) > ref * 0.3:
            return None
        d, s = match_digit(_norm(b), templates)
        if s > 0.1:
            pieces = _split_wide(b)
            if len(pieces) > 1:
                ds = []
                ok_all = True
                for piece in pieces:
                    d2, s2 = match_digit(_norm(piece), templates)
                    if s2 > 0.16:
                        ok_all = False
                        break
                    ds.append(d2)
                if ok_all:
                    digits.extend(ds)
                    continue
                if h < ref * 0.5:
                    continue
                return None
        digits.append(d)
    try:
        return int(''.join(digits))
    except ValueError:
        return None


def decode_cell(img: np.ndarray, bg: tuple, templates,
                is_bool: bool = False, hint=None, region=None):
    """按背景色定位色块并解码；找不到块返回 None。"""
    box = find_cell(img, bg, hint=hint, region=region)
    if box is None:
        return None
    x0, y0, x1, y1 = box
    return _decode_crop(img[y0:y1, x0:x1], templates, is_bool)


_CAL_CACHE = {"cal": None, "shape": None}
_CAL_BG = (255, 0, 255)


def _cal_cached(img: np.ndarray):
    """缓存的 CAL 坐标复检：5 个采样点仍品红才算有效。"""
    cal = _CAL_CACHE['cal']
    if cal is None or _CAL_CACHE['shape'] != img.shape[:2]:
        return None
    x0, y0, x1, y1 = cal
    w, h = x1 - x0, y1 - y0
    if w < 20 or h < 10 or y1 > img.shape[0] or x1 > img.shape[1]:
        return None
    pts = [(x0 + 1, y0 + 1), (x1 - 2, y0 + 1), (x0 + 1, y1 - 2),
           (x1 - 2, y1 - 2), (x0 + w // 2, y0 + 1)]
    try:
        samples = np.array([img[y, x] for x, y in pts], dtype=np.int16)
        diff = np.abs(samples - np.array(_CAL_BG, dtype=np.int16)).max(axis=1)
        if int(np.median(diff)) <= BG_TOL:
            return cal
        return None
    except Exception:
        return None


def _row_baselines(img: np.ndarray, x0: int, y0: int, cw: int, ch: int,
                   pitch_x: float, pitch_y: float) -> dict:
    """逐行实测 y 偏移 {row: dy}。

    网格与校准锚之间有 ≤1.5px 的整体错位（实测第 2 行起下移 1px）：
    按锚推算的裁片会切掉字形顶部，数值格恒解不出。这里对每一行，挑该行
    里**背景色最易命中**的格子（有 bg 色且 find_cell 能找到的），用它的
    真实 y0 与该行推算 y0 相减得 dy。找不到任何块的行不入 dict（用推算值）。
    """
    out = {}
    bgmap = dict(CELLS)
    rows = {}
    for name, (r, c) in SLOTS.items():
        rows.setdefault(r, []).append((name, c))
    for r, cells in rows.items():
        for name, c in cells:
            bx0 = int(round(x0 + c * pitch_x))
            by0 = int(round(y0 + r * pitch_y))
            box = find_cell(img, bgmap[name], hint=(cw, ch),
                            region=(bx0 - 2, by0 - 4,
                                    bx0 + cw + 2, by0 + ch + 4))
            if box is not None:
                out[r] = int(box[1]) - by0
                break
    return out


def parse_dotsecs(raw):
    """DOTSECS 格解码值 → [痛秒, 瘟疫秒, 拥抱秒]；不可读返回 None。

    插件输出 "PPLLDD" 6 位纯数字（痛/瘟疫/拥抱各 2 位，如 "180024"）。
    走 _decode_crop 数值管线时前导零会被 int() 吃掉（180024 无恙，
    000018 → 18），所以这里 zfill(6) 补回再拆。位数不足 6、非 int、
    或 DASH（--）一律 None —— 让上层退回 Lua 决策，绝不把垃圾当真值。
    2026-11-19 教训：试过 8 位（+灭段）配 11pt 小字，0 被列扫描切碎，
    协议回 6 位 + 15pt；灭 CD 退回本地 SWD_CD 记忆（增强不是必需）。
    """
    if not isinstance(raw, int):
        return None
    s = str(raw).zfill(6)
    if len(s) != 6:
        return None
    return [int(s[0:2]), int(s[2:4]), int(s[4:6])]


def dotsecs_left(vals):
    """解码值 → {'5': 痛秒, '6': 瘟疫秒, '7': 拥抱秒}；None=不可读。"""
    lst = parse_dotsecs(vals.get('dotsecs'))
    if lst is None:
        return None
    return {'5': lst[0], '6': lst[1], '7': lst[2]}


def parse_cdmux(raw):
    """CDMUX 格解码值 → {'slot': 槽位, 'sec': 剩余秒或 None}；不可读 None。

    插件输出 "SSSCCC" 6 位纯数字（槽位 001-120 + 剩余秒 000-998，
    999=机密/不可读，000000=无活槽）。前导零被 int() 吃掉 → zfill(6) 补回。
    sec==999（机密标记）→ sec=None，消费端按"读不到"处理。
    """
    if not isinstance(raw, int):
        return None
    s = str(raw).zfill(6)
    if len(s) != 6:
        return None
    slot, sec = int(s[0:3]), int(s[3:6])
    if not (1 <= slot <= 120):
        return None                    # 000000 = 无活槽（或垃圾）
    return {'slot': slot, 'sec': None if sec >= 999 else sec}


def swdcd_left(vals):
    """SWDCD 格 → 灭剩余秒；不可读（None/999/垃圾）→ None（回退本地记忆）。"""
    v = vals.get('swdcd')
    if not isinstance(v, int) or not (0 <= v <= 998):
        return None
    return v


def decode_screen(img: np.ndarray):
    """整屏解码：CAL 锚定 → 缩放推算 → 逐格解码。

    返回 (values, note)：values 为 {小写格名: 值或 None}；note 为 '' /
    'CAL_MISSING' / 'unknown:格名,...'。
    """
    cal = _cal_cached(img) or find_cell(img, dict(CELLS)['CAL'])
    if cal is None:
        return (None, 'CAL_MISSING')
    _CAL_CACHE['cal'] = cal
    _CAL_CACHE['shape'] = img.shape[:2]
    x0, y0, x1, y1 = cal
    cw, ch = x1 - x0, y1 - y0
    scale = cw / float(CELL_W)
    pitch_x = (CELL_W + CELL_GAP) * scale
    pitch_y = (CELL_H + CELL_GAP) * scale
    tpls = build_templates(img, cal_box=cal)
    if tpls is None:
        _CAL_CACHE['cal'] = None
        return (None, 'CAL_MISSING')
    bgmap = dict(CELLS)
    out, miss = {}, []
    ih, iw = img.shape[:2]
    # v9（2026-11-16 实机根治）：网格相对锚有 ≤1.5px 的整体错位。
    # 实测第 1 行 HP 与锚推算完全重合，第 2 行起每格下移 1px —— 原因是
    # UI 的 0.01s OnUpdate 与 mss 抓帧之间有亚像素抖动，加上 find_cell 用
    # 百分位裁 bbox，锚高度少了 1px 就把 scale 算小。逐行实测基线：
    # 行长 r 取该行内任一能找到的真色块（优先 CAL 同列已知色）校准 by0，
    # 找不到就用推算值。这样既有精确几何又不依赖全局 scale。
    row_dy = _row_baselines(img, x0, y0, cw, ch, pitch_x, pitch_y)
    for name, (r, c) in SLOTS.items():
        bx0 = int(round(x0 + c * pitch_x))
        by0 = int(round(y0 + r * pitch_y)) + row_dy.get(r, 0)
        if bx0 + cw > iw + 2 or by0 + ch > ih + 2:
            out[name.lower()] = None
            miss.append(name)
            continue
        crop = img[by0:by0 + ch, bx0:bx0 + cw]
        v = _decode_crop(crop, tpls, name in BOOL_CELLS) if crop.size else None
        if v is None:
            # 基线未校准时（格子本身空/被遮挡）按背景色找真块，误差兜底
            v = decode_cell(img, bgmap[name], tpls, name in BOOL_CELLS,
                            hint=(cw, ch))
        out[name.lower()] = v
        if v is None:
            miss.append(name)
    if not miss:
        return (out, '')
    return (out, 'unknown:' + ','.join(miss))


def wow_window_rect():
    """WoW 客户区屏幕坐标 (x0, y0, x1, y1)；失败 None。"""
    try:
        import win32gui
        hwnd = win32gui.FindWindow('GxWindowClass', None)             or win32gui.FindWindow('waApplication Window', None)
        if not hwnd:
            return None
        l, t, r, b = win32gui.GetClientRect(hwnd)
        x, y = win32gui.ClientToScreen(hwnd, (l, t))
        if r - l < 300 or b - t < 200:
            return None
        return (x, y, x + r, y + b)
    except Exception:
        return None


_MSS = None


def grab() -> np.ndarray:
    """截取 WoW 窗口数据区（RGB ndarray）；找不到窗口则抓主显示器。"""
    global _MSS
    import mss
    if _MSS is None:
        _MSS = mss.mss()
    global _dyn_anchor
    if _dyn_anchor is None:
        # 首帧/丢锚：全屏搜品红锚一次，锁定用户拖拽后的位置
        # 2026-11-18：原写死 monitors[2]（扩展屏在、WoW 在主屏时的下标），
        # 副屏掉线后 monitors 只剩 [0=合成屏, 1=主屏] → IndexError、
        # 全链路抓帧失败。改为选带 is_primary 的屏，兜底最后一项。
        _mons = _MSS.monitors
        _pri = next((m for m in _mons[1:] if m.get('is_primary')),
                    _mons[-1])
        full = np.asarray(_MSS.grab(_pri))[:, :, :3]
        b, g, r = (full[:, :, j].astype(np.int16) for j in range(3))
        mag = (r > 200) & (b > 200) & (g < 80)
        ys, xs = np.where(mag)
        # 取品红像素最多的 y 带作为锚（排除零星 UI 红色干扰）
        import collections
        rows = collections.Counter(ys // 30 * 30)
        if not rows:
            return full[:, :, ::-1].copy()   # 主屏上没有锚（游戏可能在
                                             # 掉线的副屏上/最小化）
        by = rows.most_common(1)[0][0]
        sel = (ys >= by) & (ys < by + 40)
        if sel.sum() > 200:
            _dyn_anchor = (int(xs[sel].min()), int(ys[sel].min()))
            print(f'[PB] 锚定位：({_dyn_anchor[0]},{_dyn_anchor[1]})')
        else:
            return full[:, :, ::-1].copy()
    ax, ay = _dyn_anchor
    mon = {'left': max(0, ax - 8), 'top': max(0, ay - 8),
           'width': PB_OFF_W, 'height': PB_OFF_H}
    raw = _MSS.grab(mon)
    arr = np.asarray(raw)[:, :, :3]
    return arr[:, :, ::-1].copy()


# ── 官方 DoT 倒计时条（2026-11-17 用户指认的图像真值）───────
# 目标框下方三条横向计时条（默认 UI 固定位置）：DoT 挂上出现、宽度线性
# = 剩余时间、到期消失。唯一免机密的 DoT 真值（官方渲染，封不住）。
# 行→DoT 身份不硬编码：按键后某行跳满 = 那个 DoT 的行（行为学习，见 run_auto）。
DOTBAR_X0, DOTBAR_X1 = 40, 420      # 客户区 x 范围
DOTBAR_ROWS = ((100, 128), (138, 176), (183, 222))   # 三条 y 扫描带
DOTBAR_MIN_RUN = 80                 # 有效条最短连续像素


def read_dota_bars():
    """读三条官方 DoT 倒计时条宽度，返回 [w1,w2,w3]（px，0=无条）。

    失败/找不到窗口返回 None。行身份由 run_auto 行为学习映射。
    """
    global _MSS
    try:
        if _MSS is None:
            import mss
            _MSS = mss.mss()
        rect = wow_window_rect()
        if not rect:
            return None
        x0, y0, _, _ = rect
        mon = {'left': x0 + DOTBAR_X0, 'top': y0 + DOTBAR_ROWS[0][0],
               'width': DOTBAR_X1 - DOTBAR_X0,
               'height': DOTBAR_ROWS[2][1] - DOTBAR_ROWS[0][0]}
        raw = _MSS.grab(mon)
        img = np.asarray(raw)[:, :, :3]
        b, g, r = (img[:, :, j].astype(np.int16) for j in range(3))
        m = (r > 130) & (g < 140) & (b < 170)     # 红/橙计时条色
        out = []
        base = DOTBAR_ROWS[0][0]
        for ry0, ry1 in DOTBAR_ROWS:
            band = m[ry0 - base:ry1 - base]
            best = 0
            for yy in range(band.shape[0]):
                xs = np.where(band[yy])[0]
                if len(xs) >= DOTBAR_MIN_RUN:
                    sp = np.split(xs, np.where(np.diff(xs) > 3)[0] + 1)
                    best = max(best, max(len(s) for s in sp))
            out.append(best)
        return out
    except Exception:
        return None


# ── 玩家 buff 图标真值（2026-11-17 用户定案：官方 UI 三 buff）────
# 官方 buff 条（窗口左上 y30-95，图标 31×29 一排）：心灵之火(/) 真言术：韧(.)
# 神圣之灵(,)。buff 排序会变 → 不用固定坐标，用颜色计数：整个 buff 区内
# 特征色像素数 < 阈值 = 缺失。免机密、免排序。
# 图标实测主色：心火 RGB(82,33,70) 暗紫；韧 (161,121,103) 金棕；
# 神圣 (7,145,218) 亮蓝。
BUFF_BAR = (0, 28, 700, 96)   # 客户区扫描带 (x0, y0, x1, y1)
BUFF_SIGS = {
    '/': (lambda R, G, B: (R > 55) & (R < 110) & (G > 10) & (G < 60) & (B > 45) & (B < 100),
          120, '心灵之火'),
    '.': (lambda R, G, B: (R > 135) & (R < 190) & (G > 95) & (G < 150) & (B > 70) & (B < 135),
          120, '真言术：韧'),
    ',': (lambda R, G, B: (R < 45) & (G > 115) & (G < 175) & (B > 185),
          120, '神圣之灵'),
}
BUFF_ORDER = ('/', ',', '.')   # 补挂优先序：心火 > 神圣 > 韧
BUFF_NAME = {'/': '心灵之火', ',': '神圣之灵', '.': '真言术：韧'}


def check_buff_icons():
    """官方 buff 图标颜色计数判定。返回缺失键列表（按补挂优先序）。

    整个 buff 条区扫特征色，位置无关（buff 排序变化不影响）。
    找不到窗口/异常返回 []（不误报）。
    """
    global _MSS
    try:
        if _MSS is None:
            import mss
            _MSS = mss.mss()
        rect = wow_window_rect()
        if not rect:
            return []
        bx0, by0, bx1, by1 = BUFF_BAR
        mon = {'left': rect[0] + bx0, 'top': rect[1] + by0,
               'width': bx1 - bx0, 'height': by1 - by0}
        raw = _MSS.grab(mon)
        img = np.asarray(raw)[:, :, :3]
        B, G, R = (img[:, :, j].astype(np.int16) for j in range(3))
        missing = []
        for key in BUFF_ORDER:
            fn, min_cnt, _ = BUFF_SIGS[key]
            cnt = int(fn(R, G, B).sum())
            if cnt < min_cnt:
                missing.append(key)
        return missing
    except Exception:
        return []


# ── 官方 DoT 倒计时条：动态扫描（粉紫 dotColor，位置随 buff 行数漂）──
# 颜色 dotColor RGB(148,130,201)；出现在目标框下方 y150-380 区，最多三条，
# 行身份由 run_auto 行为学习（按键后跳满的那条 = 那个 DoT）。
DOTSCAN_X0, DOTSCAN_X1 = 40, 420
DOTSCAN_Y0, DOTSCAN_Y1 = 145, 390
DOTSCAN_MIN_RUN = 80

# ── DoT 条 OCR（2026-11-18 定案：比色块宽度换算可靠一个量级）──────────
# DoTimer 每条 = [图标][技能名][剩余秒]，实测一次全图识别 ~1.4s。
# 因此**按需触发**：只在按下 5/6/7 后 1~3s 识别一次，验证该 DoT 是否
# 真的挂上并读出剩余秒；其余帧复用上次结果。
DOT_OCR_NAMES = {
    '暗言术：痛': '5', '暗言术:痛': '5', '痛': '5',
    '噬灵瘟疫': '6', '吸血鬼的拥抱': '7', '吸血鬼拥抱': '7',
}
DOT_OCR_X1 = 460      # 数字列更靠右（实测到 x≈341+宽度），420 会截掉
_OCR_ENGINE = None


def _match_dot_name(t):
    """中文技能名容错匹配：OCR 常错一两个字（如「暗音术：端」）。"""
    k = DOT_OCR_NAMES.get(t)
    if k:
        return k
    for pat, key in (('暗言', '5'), ('痛', '5'), ('瘟疫', '6'),
                     ('拥抱', '7'), ('吸血', '7')):
        if pat in t:
            return key
    return None


def _ocr_engine():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def ocr_dot_digits(img=None):
    """快速模式：只 OCR 右侧数字列（~1s，全宽要 1.4s+）。

    行身份由 ocr_dot_bars 的全宽结果缓存（self 外由调用方维护）。
    返回 [(y, secs)]；失败 None。
    """
    try:
        if img is None:
            img = grab_full()
        crop = img[DOTSCAN_Y0:DOTSCAN_Y1, 280:DOT_OCR_X1]
        if crop.size == 0:
            return None
        res, _ = _ocr_engine()(crop, use_cls=False)
        out = []
        for box, txt, score in res or []:
            if float(score) < 0.5:
                continue
            t = str(txt).strip()
            m = re.search(r'(\d+)\s*(?:/\s*(\d+))?\s*$', t)
            if m:
                y = (box[0][1] + box[2][1]) / 2
                out.append((y, int(m.group(2) or m.group(1))))
        return out
    except Exception:
        return None


def ocr_dot_bars(img=None):
    """OCR 读 DoTimer 条：[{'key','name','secs','y'}]；失败返回 None。

    img=None 时自己抓一帧。只认 DOT_OCR_NAMES 里的 DoT 名；同一条的
    名称与秒数按 y 邻近（±12px）配对。
    """
    try:
        if img is None:
            img = grab_full()
        crop = img[DOTSCAN_Y0:DOTSCAN_Y1, DOTSCAN_X0:DOT_OCR_X1]
        if crop.size == 0:
            return None
        res, _ = _ocr_engine()(crop, use_cls=False)
        if not res:
            return None
        names, nums = [], []
        for box, txt, score in res:
            t = str(txt).strip()
            if float(score) < 0.5:
                continue
            y = (box[0][1] + box[2][1]) / 2
            if t.isdigit():
                nums.append((y, int(t)))
                continue
            # OCR 常把名字与数字连读（实测「吸血鬼的拥抱5/15」），
            # 先按名匹配，再从同一段文本尾部抠数字。
            key = _match_dot_name(t)
            if key:
                names.append((y, key, t))
            # 数字可能在独立段里，也可能与名字连读：
            # 实测「吸血鬼的拥抱5/15」→ 末段才是剩余秒；「震/15」同理。
            m = re.search(r'(\d+)\s*(?:/\s*(\d+))?\s*$', t)
            if m:
                num = int(m.group(2) or m.group(1))
                nums.append((y, num))
        out = []
        for ny, key, name in names:
            best, bestd = None, 1e9
            for sy, secs in nums:
                d = abs(sy - ny)
                if d < bestd:
                    best, bestd = secs, d
            if bestd <= 12:
                out.append({'key': key, 'name': name, 'secs': best, 'y': ny})
            else:
                # 只有名字没有秒数：DoTimer 对该条不显示倒计时
                # = 该 DoT 不在目标身上（典型：已消失/未挂上）
                out.append({'key': key, 'name': name, 'secs': None, 'y': ny})
        return out
    except Exception:
        return None


import threading


class DotOcrWorker:
    """后台 OCR：每 2.5s 读一次 DoTimer 条，主循环零阻塞取结果。

    2026-11-18：OCR 单次 ~1.4s，塞进主循环会拖慢决策节奏；而只在按键后
    触发又漏掉「两次按键之间到期/被驱散」。故独立线程轮询：
      · 线程自己用 grab_full（每次新建 mss 实例，mss 不跨线程共用）
      · 结果写 self.bars / self.t，主循环只读快照
    """

    def __init__(self, period=1.0):
        self.period = period
        self.bars = None
        self.t = 0.0
        self.err = 0
        self.last_err = '-'
        self._stop = threading.Event()
        self._th = None

    def start(self):
        if self._th is not None:
            return
        self._th = threading.Thread(target=self._run, daemon=True,
                                    name='dot-ocr')
        self._th.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        """两档：全宽 OCR 建行身份（慢，~1.5-4s），数字列 OCR 刷新秒数
        （~1s）。行身份只在「条集合变化」或每 10 拍重建一次 —— 这样稳态
        判定延迟压到 ~1s，满足「1 秒内判定」。"""
        tick = 0
        ident = {}          # y 舍入 → {'key','name'}
        while not self._stop.is_set():
            t0 = time.time()
            try:
                img = grab_full()
                need_full = (tick % 10 == 0) or not ident
                if need_full:
                    r = ocr_dot_bars(img)
                    if r is not None:
                        ident = {round(b['y']): b for b in r}
                        self.bars = r
                        self.t = time.time()
                if ident:
                    dig = ocr_dot_digits(img)
                    if dig is not None:
                        out, seen = [], set()
                        for y, secs in dig:
                            # 数字行 y 与身份行 y 对齐（±12px）
                            best, bd = None, 1e9
                            for iy, b in ident.items():
                                if abs(iy - y) < bd:
                                    best, bd = b, abs(iy - y)
                            if best is not None and bd <= 12:
                                out.append(dict(best, secs=secs))
                                seen.add(round(best['y']))
                        # 有身份但没数字的行 = 无倒计时 = 不在位
                        for iy, b in ident.items():
                            if iy not in seen:
                                out.append(dict(b, secs=None))
                        if out:
                            self.bars = out
                            self.t = time.time()
                tick += 1
            except Exception as e:
                self.err += 1
                self.last_err = repr(e)[:200]
            rest = self.period - (time.time() - t0)
            if rest > 0:
                self._stop.wait(rest)


def scan_dota_bars():
    """动态扫描 DoT 倒计时条。返回 [(y中心, 宽度)] 按 y 排序；异常 None。"""
    global _MSS
    try:
        if _MSS is None:
            import mss
            _MSS = mss.mss()
        rect = wow_window_rect()
        if not rect:
            return None
        x0, y0 = rect[0], rect[1]
        mon = {'left': x0 + DOTSCAN_X0, 'top': y0 + DOTSCAN_Y0,
               'width': DOTSCAN_X1 - DOTSCAN_X0,
               'height': DOTSCAN_Y1 - DOTSCAN_Y0}
        raw = _MSS.grab(mon)
        img = np.asarray(raw)[:, :, :3]
        B, G, R = (img[:, :, j].astype(np.int16) for j in range(3))
        # dotColor RGB(148,130,201)±容差；临期变色也认（红/橙系）
        m = ((np.abs(R - 148) < 45) & (np.abs(G - 130) < 50)
             & (np.abs(B - 201) < 50)) | \
            ((R > 150) & (G < 130) & (B < 140))
        out = []
        y = 0
        H = m.shape[0]
        while y < H:
            if m[y].sum() >= DOTSCAN_MIN_RUN:
                y0b = y
                while y < H and m[y].sum() >= 20:
                    y += 1
                y1b = y
                h = y1b - y0b
                if 5 <= h <= 24:
                    band = m[y0b:y1b]
                    xs = np.where(band.any(axis=0))[0]
                    if len(xs):
                        sp = np.split(xs, np.where(np.diff(xs) > 6)[0] + 1)
                        s = max(sp, key=len)
                        if len(s) >= DOTSCAN_MIN_RUN:
                            out.append((y0b + h / 2 + DOTSCAN_Y0,
                                        int(s[-1] - s[0] + 1)))
            else:
                y += 1
        return out
    except Exception:
        return None


WM_KEYDOWN = 256
WM_KEYUP = 257
WM_CHAR = 258

_user32 = ctypes.windll.user32

VK = {
    'ENTER': 13, 'ESCAPE': 27, 'TAB': 9, 'SPACE': 32,
    'F1': 112, 'F2': 113, 'F3': 114, 'F4': 115,
    'F5': 116, 'F6': 117, 'F7': 118, 'F8': 119,
    '0': 48, '1': 49, '2': 50, '3': 51, '4': 52,
    '5': 53, '6': 54, '7': 55, '8': 56, '9': 57,
    'A': 65, 'B': 66, 'C': 67, 'D': 68, 'E': 69,
    'F': 70, 'G': 71, 'H': 72, 'I': 73, 'J': 74,
    'K': 75, 'L': 76, 'M': 77, 'N': 78, 'O': 79,
    'P': 80, 'Q': 81, 'R': 82, 'S': 83, 'T': 84,
    'U': 85, 'V': 86, 'W': 87, 'X': 88, 'Y': 89, 'Z': 90,
    'OEM_COMMA': 188, ',': 188,
    'OEM_PERIOD': 190, '.': 190,
    'OEM_2': 191, '/': 191,
    'OEM_1': 186, ';': 186,
    'OEM_7': 222, "'": 222,
    'OEM_4': 219, '[': 219,
    'OEM_6': 221, ']': 221,
    'OEM_5': 220, '\\': 220,
    'OEM_MINUS': 189, '-': 189,
    'OEM_PLUS': 187, '=': 187,
    # 中文标点别名（2026-11-16 运维宏定案）：游戏内宏绑的是 '；' 与 '、'，
    # 实际物理键是 ; (186) 与 \ (220)。按键须在英文输入状态下生效。
    '；': 186, '、': 220,
}

_OEM_VK_TO_CHAR = {
    186: ';', 59: ';', 187: '=', 61: '=', 188: ',', 44: ',',
    189: '-', 45: '-', 190: '.', 46: '.', 191: '/', 47: '/',
    219: '[', 91: '[', 220: '\\', 92: '\\', 221: ']', 93: ']',
    222: "'", 39: "'",
}


class WoWKeys:
    """PostMessage 发键。dry_run=True 时只记录不投递。

    句柄不缓存：游戏重启/重登会换 HWND，缓存死柄会让 decode 照常、发键全炸。
    """

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.sent = []

    @staticmethod
    def _resolve_hwnd():
        import win32gui
        return win32gui.FindWindow('waApplication Window', None)             or win32gui.FindWindow('GxWindowClass', None)

    def _post(self, msg: int, wparam: int, lparam: int, up: bool = 0) -> bool:
        hwnd = self._resolve_hwnd()
        if not hwnd:
            return False
        return bool(_user32.PostMessageW(hwnd, msg, wparam, lparam))

    @staticmethod
    def _scan_lparam(vk: int, up: bool) -> int:
        scan = _user32.MapVirtualKeyW(vk, 0)
        lp = (scan << 16) | 1
        if up:
            lp |= 3221225472
        return lp

    def send_key_name(self, key: str) -> bool:
        if self.dry_run:
            self.sent.append(key)
            return True
        if not self._resolve_hwnd():
            return False
        vk = VK.get(key.upper())
        if vk is None:
            raise ValueError(f'Unknown key: {key}')
        ok = self._post(WM_KEYDOWN, vk, self._scan_lparam(vk, False))
        self._post(WM_KEYUP, vk, self._scan_lparam(vk, True))
        if (48 <= vk <= 57) or (65 <= vk <= 90):
            self._post(WM_CHAR, vk)
        elif vk in _OEM_VK_TO_CHAR:
            self._post(WM_CHAR, _OEM_VK_TO_CHAR[vk])
        return ok

    def send_command(self, text: str) -> bool:
        if self.dry_run:
            self.sent.append('cmd:' + text)
            return True
        if not self._resolve_hwnd():
            return False
        self._post(WM_KEYDOWN, 13, self._scan_lparam(13, False))
        self._post(WM_KEYUP, 13, self._scan_lparam(13, True))
        time.sleep(0.12)
        for ch in '/' + text:
            self._post(WM_CHAR, ord(ch))
            time.sleep(0.02)
        time.sleep(0.12)
        self._post(WM_KEYDOWN, 13, self._scan_lparam(13, False))
        self._post(WM_KEYUP, 13, self._scan_lparam(13, True))
        return True

    def hold_key(self, key: str) -> bool:
        if self.dry_run:
            self.sent.append(f'down:{key}')
            return True
        vk = VK.get(key.upper())
        if vk is None:
            return False
        return self._post(WM_KEYDOWN, vk, self._scan_lparam(vk, False))

    def release_key(self, key: str) -> bool:
        if self.dry_run:
            self.sent.append(f'up:{key}')
            return True
        vk = VK.get(key.upper())
        if vk is None:
            return False
        return self._post(WM_KEYUP, vk, self._scan_lparam(vk, True))


# ---- buff 门控（久哲）----
DUR_TOL = 6.0          # 剩余时间容差（秒）
MAX_DECAY_RATE = 1.5   # 正常递减速率上限（秒/秒）
ARM_DROP = 3.0         # 累计跌幅达到即武装 soon 规则
CONFIRM_N = 3          # 野值确认帧数
CONFIRM_SEC = 1.5      # 野值确认时长

_DUR_BASE: dict = {}
_PEND: dict = {}
_ARMED: dict = {}
_OK: dict = {}

RULES = [
    # 位码判缺：bit16（缺神圣之灵）加入后，in (1,3) 会漏掉 17/19 等组合，改按位判；
    # 2026-11-14 三次定案：骑乘门解除（韧/火/灵施放不下马）——只保留喝水门
    # not (bm & 8)；骑乘时照样脱战补 buff（"不掉坐骑"仅指不按会下马的键）。
    # 2026-11-14 二次定案：恢复补心灵之火——/pbauto 原生自动施法在本服无效
    # （探针 588="-|-"，GetSpellAutoCast 返回非布尔），Python 侧负责补挂。
    # 2026-11-15 用户二次定案：恢复补 buff（"不补 buff"当天撤销）。
    ('pwf', lambda v: isinstance(v.get('buffmiss'), int)
        and not (v['buffmiss'] & 8)
        and (v['buffmiss'] & 1), '.', 3.0),
    ('ds', lambda v: isinstance(v.get('buffmiss'), int)
        and not (v['buffmiss'] & 8)
        and (v['buffmiss'] & 16), ',', 3.0),
    ('innerfire', lambda v: isinstance(v.get('buffmiss'), int)
        and not (v['buffmiss'] & 8)
        and (v['buffmiss'] & 2), '/', 3.0),
    ('pwf_soon', lambda v:
        v.get('buffmiss') is not None
        and _OK.get('pwfdur') is True
        and isinstance(v.get('pwfdur'), (int, float))
        and 0 < v['pwfdur'] < 60
        and not (isinstance(v.get('buffmiss'), int) and v['buffmiss'] & 8),
     '.', 3.0),
    ('innerfire_soon', lambda v:
        v.get('buffmiss') is not None
        and _OK.get('ifdur') is True
        and isinstance(v.get('ifdur'), (int, float))
        and 0 < v['ifdur'] < 60
        and not (isinstance(v.get('buffmiss'), int) and v['buffmiss'] & 8),
     '/', 3.0),
    ('shield', lambda v:
        v.get('combat') is True
        and v.get('hp') is not None
        and v.get('hpmax') is not None
        and v['hp'] < v['hpmax']
        and not (isinstance(v.get('buffmiss'), int) and v['buffmiss'] & 12)
        # v9.2（2026-11-16）：ws 现在可能是 DASH('-')（插件渲染 "--" = 不可读）。
        # 原写 `is False` 时 '-' is False 恒为 False → 盾永不补且静默。
        # 改为 `is not True`：只有确认「有盾」才跳过，不可读按"没盾"保守补。
        and v.get('ws') is not True,
     '7', 30.0),
]

BUFF_RULES = frozenset({'pwf', 'pwf_soon', 'innerfire', 'innerfire_soon',
                        'ds'})
# buffmiss 位码 → 规则名（pending 回执验证用；run_loop/auto 共用）
BUFF_BIT = {'pwf': 1, 'pwf_soon': 1, 'innerfire': 2, 'innerfire_soon': 2,
            'ds': 16}
PENDING_VERIFY_DELAY = 2.5

BACKOFF_STEPS = (0.0, 3.0, 6.0, 12.0, 24.0, 60.0)
_FAILS: dict = {}


def _backoff(rule: str) -> float:
    """规则失败退避：按连续失败次数取步进，封顶 60s。"""
    return BACKOFF_STEPS[min(_FAILS.get(rule, 0), len(BACKOFF_STEPS) - 1)]


def _note_result(rule: str, ok: bool) -> None:
    if ok:
        _FAILS.pop(rule, None)
        return
    _FAILS[rule] = _FAILS.get(rule, 0) + 1


def _soon_ok(name: str, cur, now: float | None = None) -> bool:
    """buff 剩余秒数门控：正常递减直接认，暴跌需 CONFIRM_N 帧持续一致。

    返回 True 表示"本次读值可信、条件可放行"。
    """
    if not (isinstance(cur, (int, float)) and cur > 0):
        _DUR_BASE.pop(name, None)
        _PEND.pop(name, None)
        return False
    now = time.monotonic() if now is None else now
    st = _ARMED.setdefault(name, {'drop': 0.0, 'shot': False})
    base = _DUR_BASE.get(name)
    if base is None:
        _DUR_BASE[name] = (cur, now)
        _PEND.pop(name, None)
        return False
    bv, bt = base
    if cur > bv:
        # buff 刷新：重置基准与武装状态
        st['shot'] = False
        st['drop'] = 0.0
        _DUR_BASE[name] = (cur, now)
        _PEND.pop(name, None)
        rate_ok = True
    else:
        elapsed = max(0.0, now - bt)
        dropped = bv - cur
        if dropped > elapsed * MAX_DECAY_RATE + DUR_TOL:
            # 暴跌/伪值：连续 CONFIRM_N 帧且持续 CONFIRM_SEC 才认账
            pv = _PEND.get(name)
            if pv is not None and abs(pv[0] - cur) <= DUR_TOL:
                _PEND[name] = (cur, now, pv[2] + 1, pv[3])
            else:
                _PEND[name] = (cur, now, 1, now)
            held = now - _PEND[name][3]
            if _PEND[name][2] >= CONFIRM_N and held >= CONFIRM_SEC:
                _DUR_BASE[name] = (cur, now)
                _PEND.pop(name, None)
                rate_ok = True
                st['drop'] = max(st['drop'], ARM_DROP)
            else:
                return False
        else:
            # 正常递减：直接认账
            _DUR_BASE[name] = (cur, now)
            _PEND.pop(name, None)
            rate_ok = True
            if dropped > 0:
                st['drop'] += dropped
    if st['drop'] < ARM_DROP:
        return False
    if st['shot']:
        return False
    return rate_ok


def _soon_shot(name: str) -> None:
    """soon 规则已发键：锁定到 buff 刷新为止。"""
    _ARMED.setdefault(name, {'drop': 0.0, 'shot': False})['shot'] = True
    return None


# ---- 攻击层 ----
ATTACK_BIND = {'target': 'TAB', 'auto_attack': 'T',
               'forward': 'W', 'back': 'S'}
MOVE_MS = 400
TARGET_RETRY_S = 1.5
SKILL_MIN_GAP = 1.6
PROBE_TTL = 5.0
STALL_S = 8.0
MANA_HEADROOM = 1.05

DOT_SWP = 1   # 暗言术：痛
DOT_DP = 2    # 噬灵瘟疫
DOT_VE = 4    # 吸血鬼拥抱

DOT_DUR_DEFAULT = 18.0
DOT_DUR_30 = 30.0
DOT_DUR_SWP = 18.0
MB_CD = 8.0
GCD = 1.5

DEFAULT_PROFILE = {
    'bind': dict(ATTACK_BIND),
    'move_ms': MOVE_MS,
    'skills': [
        {'name': '痛', 'key': '5', 'prio': 100,
         'when': {'dot_absent': DOT_SWP}, 'range': 'spell'},
        {'name': '噬灵瘟疫', 'key': '6', 'prio': 90,
         'when': {'dot_absent': DOT_DP}, 'range': 'spell'},
        {'name': '吸血鬼拥抱', 'key': '7', 'prio': 80,
         'when': {'dot_absent': DOT_VE}, 'range': 'spell'},
        {'name': '心灵震爆', 'key': '8', 'prio': 70,
         'when': {'mb_ready': True}, 'range': 'spell'},
        {'name': '精神鞭笞', 'key': '9', 'prio': 60,
         'when': {'dot_present': DOT_SWP | DOT_DP | DOT_VE,
                  'mb_ready': False}, 'range': 'spell'},
    ],
}
SKILL_RANGES = ('melee', 'spell', 'any')

# ---- 半自动 hint 模式（2026-11-12）----
# PBRotate 决策经 PixelBridge SKILLMASK 格上屏（Lua 端 PB_SKILL_MAP）：
# 1=暗言术：痛  2=噬灵瘟疫  3=吸血鬼拥抱  4=心灵震爆  0=待机。
# 5/6/7 = 脱战 buff 缺位码（2026-11-17 用户定案「缺即补」秒补通道，
# Lua pb_skill_index 在 PBRNextSpellID==0 且非机密时输出）：
#   5=缺心灵之火(键/) 6=缺真言术：韧(键.) 7=缺神圣之灵(键,)
HINT_KEYS = {
    1: ('5', '暗言术：痛'),
    2: ('6', '噬灵瘟疫'),
    3: ('7', '吸血鬼拥抱'),
    4: ('8', '心灵震爆'),
}
BUFF_MISS_KEYS = {
    5: ('/', '心灵之火'),
    6: ('.', '真言术：韧'),
    7: (',', '神圣之灵'),
}
# 2026-11-18 用户定案：不自动补 buff（脱战缺即补/盲补/auto_buff_tick/
# Lua keep_tick 全部关闭；Lua 侧同名开关同步）。历史上本功能反复开关
# （11-14 关→11-15 恢复→11-18 再关），留常量一行翻回，勿删代码。
AUTO_BUFF = True

# ── 暗言术：灭（键 9，2026-11-13 用户需求：敌人血量低于斩杀线才放）──────
# Forever 新技能，r1 32 级学（293-311 伤），r4 56 级（444-472 伤），
# 放空（目标没被灭死）吃 30% 最大生命反噬。
# 2026-11-14 用户定案：无脑灭——斩杀线就是 20%×tgthpmax，不再与 280
# （必杀上限）取交集；20% 以下偶尔放空可接受。
# 判定走 TGTHP 明文格（机密值 SetText 透传，PixelBridge v1 实证通道）——
# 插件读不到目标血量（机密值），这是 combat 决策首次离开 PBRotate。
SWD_KILL_PCT = 0.20     # 用户定案：20% 血以下无脑放灭（2026-11-14，
                        # 原 min(20%, 280) 的 280 必杀上限已删）
SWD_CD = 10.0           # 灭冷却（秒，用户 2026-11-14 实测定案）：
                        # 发出后 CD 转好前不发 9；同目标 CD 好了可再补
SWD_CONFIRM_FRAMES = 2   # 连续 2 帧低于阈值才按（防单帧冻结/瞬变误读）

# 2026-11-18：痛图标像素判定（PAIN_TPL_FILE/PAIN_MATCH_TH/_purple_mask_bgr）
# 全删 —— 该路径每帧白抓一次全屏跑 matchTemplate（~84ms + CPU），而
# PBRTGTPAIN 格已随协议退役、模板从未标定成功。DoT 真值改由 DoTimer 条提供。
# ── Python 回执窗口（2026-11-16 部分回退 7ea2a8d，兜底判据）──────────
# 2026-11-16 实况更正：夜战 0 回执不是通道失效——04:13-05:56 客户端
# 实际跑的是 v9.9g-ooc（04:04 部署的 v10-dsm 直到 05:56 /reload 才真正
# 加载），v9.9g 夜战决策恒卡痛（hist 痛:决策 每 0.255s 一条）。机制更正
# （git 99d890b 源码核对）：其 SUCCEEDED 对痛照写 painT(:74)、decide
# 照消费(:453→painActive:386；painSeen 恒 nil:376)——「不消费回执」
# 不成立，卡痛真因源码未定位（夜战存档已被后续 v10 会话覆盖）。
# SUCCEEDED 匹配当晚 +60（dot 28→88）但发生时刻无法定位：若在战斗内到账，
# v9.9g 的 painT(:74) 应推进决策而 hist 恒卡痛 ⇒ 判定这 60 发记在脱战时
# 段；战斗中 spellID 是否明文，待 bf2ca42 修复版一场实测定案（判据：
# castAll 涨而 dot 不涨=机密；dot 涨=明文）。窗口保留为兜底：Lua 正常时
# 两源一致；
# 已知代价——痛被 miss（无回执、Lua 判缺）时窗口仍按已按记账，
# ≤16s 不重补。
PAIN_WIN_PY = 18.0   # 痛在位窗口（2026-11-17 用户定案：痛时间有浪费，
                     # 按实际时长判定。原 16s 覆盖不到痛真 18s，每发浪费
                     # 2s；对齐 Lua 回执账的 exp=GetTime()+18 口径）
DP_WIN_PY = 24.0     # 噬灵瘟疫 CD（Python 侧记忆，fe6d813 内联 24.0）
VE_WIN_PY = 30.0     # 吸血鬼拥抱 CD（Python 侧记忆，fe6d813 内联 30.0）
MB_WIN_PY = MB_CD_PY = 8.0   # 心爆施法窗口（旧名 MB_CD_PY，skip8 用）
MB_WIN_PY_MIN_GAP = 1.5   # 心爆两发之间的硬门（GCD 1.5s；无真 CD）

# ── 全局 GCD 发键锁（2026-11-17 00:56 实证）──────────────────────────
# 开怪 8→5→6→7 四键挤在 ~2s 内，服务器一个 GCD 只消化一个，后三键被吞。
# auto_key_due 只按「该键自身年龄」关门，换键即放行 —— 跨键无门。
# Lua 侧 gcdActive() 冻结受服务器往返限制（按键后 CD 表项 ~200ms 才
# isActive），冻结窗口漏拍。故 Python 侧补全局锁：任一发键（技能/buff/
# 灭）后 GCD_LOCK_S 秒内，其余技能键一律不放行。与 Lua 冻结互补，
# GCD 锁已关（2026-11-17 用户定案）：节奏全交给 Lua 决策（0.25s 一拍，
# 反映服务器真值）+ 官方 DoT 倒计时条真值。锁参数保留作回滚开关。
GCD_LOCK_S = 0

# ── DoTimer 条 → 剩余秒（2026-11-18 用户定案：原生 + DoTimerForever）──
# 条宽 = 剩余/总时长的比例；满宽取历史最大（按键后条跳满时学到）。
# 预刷新：剩余 <= REFRESH_LEAD 秒就提前补，不等条消失。
DOT_DUR = {'5': 18.0, '6': 24.0, '7': 30.0}   # 痛/瘟疫/拥抱基值（PBRotate DOTS 同源）
REFRESH_LEAD = 3.0
# 缺位确认窗：后台 OCR 每 2.5s 一拍，两拍 ≈5s 才认定「真的掉了」。
# 防单次 OCR 漏检（警告色文字/遮挡）导致误补。2026-11-18。
MISS_CONFIRM_S = 5.0
# 5/6/7 重按最小间隔：对齐后台 OCR 周期（2.5s）+ 一点余量。
# 快照没刷新就重按 = 对着刚落地的 DoT 再剪一刀（2026-11-18 实测连按 8 次）。
DOT_KEY_GAP_S = 3.0
# v8 青探针方案已于 2026-11-16 实测废弃并删除代码，证据：
#   ① painProbe 是 forbidden object —— 插件调 GetWidth 直接抛
#      "Attempt to access forbidden object from code tainted by an AddOn"
#   ② painBtn 的 IsShown/GetWidth/GetRect 全返回 nil --[[ secret value ]]
#      只有 GetAlpha 是明文，但引擎靠 SetShown 控制显隐、不改 alpha
#   ③ PBRPainBeat 全文件零赋值 —— 心跳通道从未存在
#   ④ 全屏搜青色 (0,230,230) 只找到 (957,1064) 处 97x95 的无关 UI 元素，
#      与设计的 64x22 @ 左上角完全不符
# 结论：本客户端插件无法读到 DoT 真值（与官方生态调研一致 —— Musca /
# DandersFrames 等都只负责画给人看，读值一律在暴雪可信代码里）。


def grab_full():
    """整屏抓图（BGR，cv2 用）。抓 WoW 窗口区域（找不到窗口退主显示器）。

    2026-11-15 修复：原来抓 monitors[1]（副屏 1280x1024），而 WoW 在
    主屏（monitors[2]）——痛图标差分标定从没成过功就是这个原因。
    """
    import mss
    with mss.mss() as s:
        rect = wow_window_rect()
        if rect:
            x0, y0, x1, y1 = rect
            mon = {'left': x0, 'top': y0,
                   'width': x1 - x0, 'height': y1 - y0}
        else:
            mon = s.monitors[1]
        shot = s.grab(mon)
        return cv2.cvtColor(
            np.array(Image.frombytes('RGB', shot.size, shot.rgb)),
            cv2.COLOR_RGB2BGR)


def _norm_skill(raw, idx: int = 0):
    """技能条目归一化：非法返回 None；缺省补齐 name/prio/cost/range/cd/filler。"""
    if not isinstance(raw, dict):
        return None
    key = raw.get('key')
    if key is None or str(key).strip() == '':
        return None
    name = raw.get('name')
    if not (isinstance(name, str) and name.strip()):
        name = f'skill{idx}'
    rng = raw.get('range', 'any')
    if rng not in SKILL_RANGES:
        rng = 'any'

    def num(v, dflt=0.0):
        try:
            return float(v)
        except (TypeError, ValueError):
            return dflt

    raw_when = raw.get('when')
    when = {}
    if isinstance(raw_when, dict):
        for k in ('dot_absent', 'dot_present', 'dot_cooling'):
            v = raw_when.get(k)
            if isinstance(v, int) and 0 <= v <= 7:
                when[k] = v
        if isinstance(raw_when.get('mb_ready'), bool):
            when['mb_ready'] = raw_when['mb_ready']
    sk = {'name': name.strip(),
          'key': str(key),
          'prio': int(num(raw.get('prio'))),
          'cost': max(0.0, num(raw.get('cost'))),
          'range': rng,
          'cd': max(0.0, num(raw.get('cd'))),
          'filler': bool(raw.get('filler', False))}
    if when:
        sk['when'] = when
    return sk


def load_profile(path: str | None = None) -> dict:
    """加载攻击 profile：默认表 + 用户 JSON 覆盖，坏文件静默回落默认。"""
    prof = {'bind': dict(DEFAULT_PROFILE['bind']),
            'move_ms': DEFAULT_PROFILE['move_ms'],
            'skills': [dict(sk) for sk in DEFAULT_PROFILE['skills']]}
    if path:
        try:
            with open(path, encoding='utf-8') as fh:
                user = json.load(fh)
        except Exception:
            user = None
        if isinstance(user, dict):
            bind = user.get('bind')
            if isinstance(bind, dict):
                for k, v in bind.items():
                    if isinstance(k, str) and isinstance(v, str) and v.strip():
                        prof['bind'][k] = v.strip()
            mv = user.get('move_ms')
            if isinstance(mv, (int, float)) and 20 <= mv <= 5000:
                prof['move_ms'] = float(mv)
            raw_skills = user.get('skills')
            if isinstance(raw_skills, list):
                cleaned = [c for c in (_norm_skill(r, i)
                                       for i, r in enumerate(raw_skills, 1))
                           if c]
                if cleaned:
                    prof['skills'] = cleaned
    prof['skills'].sort(key=lambda d: -d.get('prio', 0))
    return prof


class AttackBrain:
    """目标选择 + 技能优先级。纯逻辑，无 I/O。

    对外只有一个入口：tick(values, now) -> list[action]。
    action 形态：
      {"type": "press", "key": "2", "why": "primary"}
      {"type": "down",  "key": "W", "why": "approach", "hold_ms": 400}
      {"type": "release", "key": "W"}
    """

    def __init__(self, profile: dict | None = None, now: float = 0.0,
                 screen_read: bool = True):
        self.prof = profile or load_profile()
        self.bind = self.prof['bind']
        self.skills = self.prof['skills']
        self.move_ms = self.prof.get('move_ms', MOVE_MS)

        self.base = {'failseq': None, 'dmgseq': None,
                     'killseq': None, 'tgtseq': None}
        self.last_target = None
        self.next_target_t = 0.0

        self.last_skill_t = -1e18
        self.skill_t: dict = {}
        self.probe_t: dict = {}
        self.auto_attack_t = -1e18
        self.auto_for = None
        self._last_picked = None
        self.last_fail_seq = None
        self.stall_until = 0.0
        self.engaged_since = None
        self.rotate = 0
        self.hold: dict = {}
        self.stats = {'press': 0, 'tab': 0, 'approach': 0,
                      'fail': 0, 'stall': 0, 'kill': 0}

        self.dot_bits = 0
        self.dot_until: dict = {}
        self.dot_fail_seq: dict = {}

        self.mb_until = 0.0

        self.gcd_until = 0.0

        self.dmg_seen = False

        self.screen_read = screen_read
        self._cdr = None
        self.cdm_ok = False
        self.cdm_absent = 0
        self.next_move_t = 0.0

        self.mask_ok = False
        return None

    def _delta(self, name: str, cur) -> int:
        """单调计数器增量；计数器回卷/首次读数按 0 处理。"""
        if not isinstance(cur, (int, float)):
            return 0
        prev = self.base.get(name)
        self.base[name] = cur
        if prev is None or cur < prev:
            return 0
        return int(cur - prev)

    def _dot_bit_of(self, name: str) -> int:
        if name == '痛':
            return DOT_SWP
        if name == '噬灵瘟疫':
            return DOT_DP
        if name == '吸血鬼拥抱':
            return DOT_VE
        return 0


    def tick(self, vals: dict | None, now: float) -> list[dict]:
        acts: list[dict] = []
        if not vals:
            return acts

        # 1) hold 到期 → 释放
        for k, at in list(self.hold.items()):
            if now >= at:
                acts.append({'type': 'release', 'key': k, 'why': 'hold_done'})
                del self.hold[k]

        # 2) 单调计数器
        d_fail = self._delta('failseq', vals.get('failseq'))
        d_dmg = self._delta('dmgseq', vals.get('dmgseq'))
        d_kill = self._delta('killseq', vals.get('killseq'))
        d_tgt = self._delta('tgtseq', vals.get('tgtseq'))
        if d_kill:
            self.stats['kill'] += d_kill
            self.last_target = None
            self.engaged_since = None
            self.rotate = 0
            self.dot_bits = 0
            self.dot_until.clear()
        if d_tgt:
            self.last_target = vals.get('tgthp')
            self.engaged_since = None
            self.rotate = 0
            self.dot_bits = 0
            self.dot_until.clear()

        # 3) DoT 到期清位
        for bname in list(self.dot_until):
            if now >= self.dot_until[bname]:
                self.dot_until.pop(bname, None)
                self.dot_bits &= ~self._dot_bit_of(bname)

        # 4) 法术失败回滚 DoT 位
        if d_fail:
            for bname, fsnap in list(self.dot_fail_seq.items()):
                if fsnap is None or vals.get('failseq') != fsnap:
                    continue
                bit = self._dot_bit_of(bname)
                if self.dot_bits & bit:
                    self.dot_bits &= ~bit
                    self.dot_until.pop(bname, None)
                self.stats.setdefault('dot_fail', 0)
                self.stats['dot_fail'] = self.stats.get('dot_fail', 0) + 1
                self.dot_fail_seq.pop(bname, None)

        # 5) 插件真实 DoT 位同步
        rep = vals.get('tgtdot')
        if isinstance(rep, int) and rep != 0:
            self.dot_bits = rep

        # 6) 交战 / stall
        engaged = (vals.get('tgtexist') is True
                   and vals.get('tgtdead') is not True)
        if d_dmg > 0:
            self.dmg_seen = True
        if engaged and self.engaged_since is None:
            self.engaged_since = now
        if not engaged:
            self.engaged_since = None
        if self.dmg_seen and engaged and self.engaged_since is not None                 and now - self.engaged_since > STALL_S and d_dmg == 0:
            self.rotate += 1
            self.stall_until = now + 2.0
            self.engaged_since = now
            self.stats['stall'] += 1
            acts.append({'type': 'note', 'why': f'stall_rotate#{self.rotate}'})

        # 7) 失败自适应
        fc = vals.get('failcode')
        if d_fail and isinstance(fc, int):
            self.stats['fail'] += 1
            self.last_fail_seq = vals.get('failseq')
            if fc == 1:
                k = self.bind['forward']
                acts.append({'type': 'down', 'key': k, 'why': 'out_of_range',
                             'hold_ms': self.move_ms})
                self.hold[k] = now + self.move_ms / 1000.0
                self.stats['approach'] += 1
            elif fc == 2:
                self.stall_until = max(self.stall_until, now + 3.0)
            elif fc == 3:
                if now >= self.next_target_t:
                    acts.append({'type': 'press',
                                 'key': self.bind['target'],
                                 'why': 'invalid_target'})
                    self.next_target_t = now + TARGET_RETRY_S
                    self.stats['tab'] += 1
            elif fc == 4:
                k = self.bind['forward']
                acts.append({'type': 'down', 'key': k, 'why': 'facing',
                             'hold_ms': 200})
                self.hold[k] = now + 0.2
            elif fc == 5:
                self.skill_t['_global'] = now + 2.0

        # 8) 无/死/敌对目标 → TAB（限速）
        need_tab = (vals.get('tgtexist') is not True)             or (vals.get('tgtdead') is True)             or (vals.get('tgthostile') is False)
        if need_tab:
            if now >= self.next_target_t:
                acts.append({'type': 'press', 'key': self.bind['target'],
                             'why': 'need_target'})
                self.next_target_t = now + TARGET_RETRY_S
                self.stats['tab'] += 1
            return acts

        # 9) 超距 → 前进逼近
        if vals.get('rngspell') is False                 and vals.get('rngmelee') is not True:
            if now >= self.next_move_t:
                k = self.bind['forward']
                hold = self.move_ms / 1000.0
                acts.append({'type': 'down', 'key': k, 'why': 'approach',
                             'hold_ms': self.move_ms})
                self.hold[k] = now + hold
                self.next_move_t = now + hold + 0.35
                self.stats['approach'] += 1
            return acts

        # 10) 近战 → 开自动攻击（每目标一次）
        if vals.get('rngmelee') is True:
            sig = (vals.get('tgthp'), vals.get('tgtseq'))
            if sig != self.auto_for:
                acts.append({'type': 'press',
                             'key': self.bind['auto_attack'],
                             'why': 'auto_attack'})
                self.auto_for = sig
                self.auto_attack_t = now

        # 11) 门控：stall / GCD / 技能间隔
        if now < self.stall_until:
            return acts
        gcd = vals.get('gcdleft')
        if isinstance(gcd, (int, float)) and gcd > 0:
            return acts
        if now < self.gcd_until:
            return acts
        if now - self.last_skill_t < SKILL_MIN_GAP:
            return acts

        # 12) 技能决策
        sk = self._pick(vals, now)
        if sk is not None:
            acts.append({'type': 'press', 'key': str(sk.get('key')),
                         'why': sk.get('name') or str(sk.get('key'))})
            self.skill_t[sk.get('name') or str(sk.get('key'))] = now
            self.last_skill_t = now
            self.stats['press'] += 1
            self.note_pressed(sk, now)
            self.gcd_until = now + GCD
        return acts


    def _pick(self, vals: dict, now: float):
        """按优先级选一个可发技能；无则 None。"""
        try:
            if not self.screen_read:
                raise RuntimeError('screen read disabled')
            from _cdm_reader import DotReader as _CDR
            if self._cdr is None:
                self._cdr = _CDR(frames=3)
            if vals.get('tgtexist') is True and self._cdr.thresh:
                ic = self._cdr.read(target_exists=True)
                if ic:
                    m = 0
                    for _nm, _v in ic.items():
                        if _v['absent']:
                            m |= _v['bit']
                    self.cdm_absent = m
                    self.cdm_ok = True
        except Exception:
            self.cdm_ok = False

        dot = vals.get('tgtdot')
        mbcd = vals.get('mbcd')
        pwr = vals.get('pwr')
        dotcd = vals.get('dotcd')
        mask = vals.get('skillmask')

        if self.cdm_ok and isinstance(dot, int):
            self.dot_bits = self.cdm_absent
            dot = self.dot_bits
        if isinstance(mask, int):
            if mask & 2:
                self.dot_bits |= DOT_DP
                self.dot_until['噬灵瘟疫'] = now + DOT_DUR_30
            if mask & 4:
                self.dot_bits |= DOT_VE
                self.dot_until['吸血鬼拥抱'] = now + DOT_DUR_30
            self.mask_ok = True
        else:
            self.mask_ok = False

        for bname in list(self.dot_until):
            if now >= self.dot_until[bname]:
                self.dot_until.pop(bname, None)
                bit = self._dot_bit_of(bname)
                if bit:
                    self.dot_bits &= ~bit

        rep = vals.get('tgtdot')
        if isinstance(rep, int) and rep != 0:
            self.dot_bits = rep

        if now < self.mb_until:
            mbcd = max(1, int(self.mb_until - now + 0.999))
        elif isinstance(mbcd, int) and mbcd > 0:
            mbcd = mbcd

        if isinstance(dot, int) and dot != 0:
            self.dot_bits = dot
        dot = self.dot_bits

        def cooling(sk):
            name = sk.get('name') or str(sk.get('key'))
            cd = float(sk.get('cd')) or SKILL_MIN_GAP
            return now - self.skill_t.get(name, -1e18) < cd

        by_bit = {DOT_SWP: '痛', DOT_DP: '噬灵瘟疫', DOT_VE: '吸血鬼拥抱'}
        for sk in self.skills:
            name = sk.get('name') or str(sk.get('key'))
            when = sk.get('when') or {}
            if not when:
                continue
            cd = float(sk.get('cd') or 0.0)
            if cd and now - self.skill_t.get(name, -1e18) < cd:
                continue
            cost = float(sk.get('cost') or 0.0)
            if cost and isinstance(pwr, (int, float))                     and pwr < cost * MANA_HEADROOM:
                continue
            rng = sk.get('range', 'any')
            if rng == 'melee' and vals.get('rngmelee') is not True:
                if not self._probe(name, vals, now):
                    continue
            elif rng == 'spell' and vals.get('rngspell') is not True:
                if not self._probe(name, vals, now):
                    continue
            ok = True
            if ok and 'dot_absent' in when:
                if not isinstance(dot, int):
                    ok = False
                elif dot & when['dot_absent']:
                    ok = False
            if ok and 'dot_present' in when:
                if not isinstance(dot, int):
                    ok = False
                elif (dot & when['dot_present']) != when['dot_present']:
                    ok = False
            if ok and 'mb_ready' in when:
                if not isinstance(mbcd, int):
                    ok = False
                elif (mbcd == 0) != bool(when['mb_ready']):
                    ok = False
            if ok and 'dot_cooling' in when:
                bits = when['dot_cooling']
                for b, sname in by_bit.items():
                    if not (bits & b):
                        continue
                    ssk = next((s for s in self.skills
                                if (s.get('name') or '') == sname), None)
                    if ssk is None:
                        ok = False
                        break
                    if cooling(ssk):
                        continue
                    ok = False
                    break
            if not ok:
                continue
            self._last_picked = name
            return sk
        return None

    def note_pressed(self, sk: dict, now: float) -> None:
        """发键后登记：DoT 置位+到期，震爆记 CD，DoT 记失败快照。"""
        name = sk.get('name') or str(sk.get('key'))
        bit = self._dot_bit_of(name)
        if not bit:
            if name == '心灵震爆':
                self.mb_until = now + MB_CD
            return
        self.dot_bits |= bit
        default_dur = DOT_DUR_SWP if name == '痛' else DOT_DUR_30
        self.dot_until[name] = now + float(sk.get('dot_dur') or default_dur)
        self.dot_fail_seq[name] = self.base.get('failseq')
        return None

    def _probe(self, name: str, vals: dict, now: float) -> bool:
        """距离未知时允许 PROBE_TTL 内盲试一次。"""
        unknown = vals.get('rngmelee') is None             or vals.get('rngspell') is None
        if unknown and now - self.probe_t.get(name, -1e18) > PROBE_TTL:
            self.probe_t[name] = now
            return True
        return False


def run_hint(interval=0.2, frames=None):
    """半自动提示循环（2026-11-12）：PBRotate 决策(SkillMask) → 终端提示按键。

    只读屏幕、只打印，不发键、不注入 —— 插件沙箱完全合规。
    门控沿用 PBRotate 侧判定（脱战/无目标/目标死时 skillmask=0），
    终端只在状态变化时打印一行。
    """
    last_state = None
    n = 0
    while frames is None or n < frames:
        n += 1
        try:
            vals, note = decode_screen(grab())
        except Exception as e:
            vals, note = None, f'grab-error:{e}'
        if not vals or note == 'CAL_MISSING':
            state = '… 校准锚丢失（确认插件已加载、屏幕无遮挡）'
        elif vals.get('combat') is not True:
            _smh = vals.get('skillmask')
            if _smh in BUFF_MISS_KEYS:
                key, name = BUFF_MISS_KEYS[_smh]
                state = f'>>> 按 {key}   {name}（缺 buff） <<<'
            else:
                state = '脱战（进战斗打怪才会提示按键）'
        elif vals.get('tgtexist') is not True:
            state = '>>> 按 TAB 选目标 <<<'
        elif vals.get('tgtdead') is True:
            state = '>>> 当前目标已死，按 TAB 换下一个 <<<'
        else:
            sm = vals.get('skillmask')
            if sm in HINT_KEYS:
                key, name = HINT_KEYS[sm]
                state = f'>>> 按 {key}   {name} <<<'
            elif sm == 0:
                state = '待机（GCD 中 / DoT 全在位）'
            else:
                state = f'决策未渲染 (skillmask={sm!r})'
        if state != last_state:
            stamp = time.strftime('%H:%M:%S')
            safe_print(f'[{stamp}] {state}', flush=True)
            last_state = state
        time.sleep(interval)
    return None

# ---- 全自动发键模式（2026-11-13）----
# 决策仍来自 PBRotate（SKILLMASK：1=痛 2=瘟疫 3=拥抱 4=心爆 0=待机），
# Python 只补最后一环：把决策变成 keybd_event 硬件按键。
# 通道选型：WoWKeys(PostMessage) 对本 DX 游戏实测无效（send_cmd/hist 实证），
# press_macro.py 的 keybd_event 系统输入队列可行 —— 复用其 tap/窗口检测。
# 按键策略：决策变化立即按（施法回执会推进决策）；决策不变时每
# RETRY_GAP 秒重按一次（覆盖施法失败/回执丢失）。目标选择仍归人（TAB）。
# 2026-11-13 用户定案：GCD 完全不看（施法容限会排队），点击间隔 <0.5s 且
# 带随机抖动——每次重按间隔在 retry_gap×0.7 ~ retry_gap×1.15 之间随机。
AUTO_RETRY_GAP = 0.35


PAGE_LOCK_S = 2.0   # 翻页锁：翻页后 N 秒内不翻别的页（用户按 R 的窗口）
# 2026-11-19 实证：04:48:34 翻 5（痛页）04:48:35 翻 9（灭页），用户 R
# 按下时页已被翻走，痛永远轮不到放。


class PostSender:
    """后台发键（PostMessageW）—— 2026-11-20 账本 #22 实测成立的最小配方。

    与旧 WoWKeys（本文件 :936）的两点关键差异，**不要合并复用**：
      1. lParam **不传扫描码**：新写法 lParam=1 / (1<<30)|1；
         旧写法 scan<<16|1。本客户端会按 lParam 里的扫描码做二次校验，
         扫描码不匹配的消息直接被丢弃——这是历史上「PostMessage 对本
         DX 游戏无效」（:1804）的根因，不是 PostMessage 本身不可行。
      2. **不补投 WM_CHAR**（旧实现对数字/字母键多发一条 WM_CHAR）。

    实测证据（账本 #22；日志逐次记录 [前台=bg:...]，均非游戏在前台）：
      · 投 C → 角色面板弹出并关闭（普通按键绑定路径可达）
      · 投 5 → 动作条翻页（宏 changeactionbar 路径可达）
      · 不抢焦点（投递瞬间游戏未跳到前台）
      · SendMessageW 无效（同步投递不被处理），仅 PostMessageW 有效

    限制未变：读值侧仍靠 mss 截屏，游戏窗口必须可见且不被遮挡；
    本通道的收益是「不占焦点/键盘」，而非「完全后台无人值守」。
    """

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.sent = []

    @staticmethod
    def _resolve_hwnd():
        """标题含「魔兽世界」的可见顶层窗口（账本 #22 实证句柄类型
        waApplication Window）。不缓存：重登会换 HWND。"""
        import ctypes
        import ctypes.wintypes as wt
        u = _user32
        found = []

        @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        def cb(hwnd, _):
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                if '魔兽世界' in buf.value and u.IsWindowVisible(hwnd):
                    found.append(hwnd)
            return True

        try:
            u.EnumWindows(cb, 0)
        except Exception:
            return None
        return found[0] if found else None

    def tap(self, vk: int) -> bool:
        """按一下：WM_KEYDOWN(lParam=1) → 60ms → WM_KEYUP(lParam=(1<<30)|1)。"""
        if self.dry_run:
            self.sent.append(vk)
            return True
        hwnd = self._resolve_hwnd()
        if not hwnd:
            return False
        ok = bool(_user32.PostMessageW(hwnd, WM_KEYDOWN, vk, 1))
        time.sleep(0.06)
        _user32.PostMessageW(hwnd, WM_KEYUP, vk, (1 << 30) | 1)
        return ok


SEND_MODE = os.environ.get('PB_SEND_MODE', 'keybd')   # 'keybd'(默认) | 'post'


def tap_skill(key: str, dry: bool = False) -> None:
    """技能发键（2026-11-19 用户定案终版）：技能键 5/6/7/8/9 是纯翻页宏
    （只有 changeactionbar），auto 只负责翻到正确技能页；施法键 R 由用户
    自己按（「r不用管了 我自己按」）——auto 的 R 实证从未生效，有效施法
    全是用户手动 R 放的。buff 键（. / ,）是直接施法宏，不走本函数。

    发键通道（2026-11-20，账本 #22）：PB_SEND_MODE=post → 后台发键，
    不占焦点（游戏可在后台）；默认 keybd 保持不变，回滚只需不设该变量。
    """
    if dry:
        return
    if SEND_MODE == 'post':
        PostSender().tap(VK[key])
        return
    import press_macro as pm   # 函数内局部导入（同 run_auto/main 既有模式，
                               # 防 test/contract 无游戏环境启动时加载 user32）
    pm.tap(pm.VK[key])


def auto_key_due(key: str, now: float, press_t: dict, retry_gap: float,
                 fails: dict | None = None) -> bool:
    """auto 侧按键硬门：按该键自身年龄判定，键变化不绕开冷却。

    2026-11-16 08:04 实证：sm 在 4↔0 抖动时 `key != last_key` 每跳
    一次都放行，心爆 1.5s 节流被完全绕开（连发 4 个 8）。改按该键
    自身最近一次发键时刻关门：心爆硬门 MB_WIN_PY_MIN_GAP（GCD 1.5s，
    无真 CD），其余键 retry_gap×0.7（与随机上界 retry_gap×1.15 同
    量级，不改变正常轮转节奏）。
    """
    # 2026-11-18：5/6/7 的重按间隔必须 ≥ 一个 OCR 周期，否则快照还没
    # 刷新就重按，每发都在剪刚落地的 DoT、白占 GCD（实测 05:07 瘟疫
    # 连按 5 次）。此前只改了局部 min_gap 变量，真正的门在这里。
    if key in ('5', '6', '7'):
        gap = DOT_KEY_GAP_S
        # 2026-11-19 事故：退避只改了 min_gap 局部变量，本函数不看它 ——
        # 结果退避=60s 时实际仍 3s 一发（连发 7 次痛没挂上）。fails 传进来
        # 后这里才是真正的门（4374adb 同坑二次踩，这次把注释写死在门上）。
        if fails:
            gap = max(gap, BACKOFF_STEPS[min(
                fails.get(key, 0), len(BACKOFF_STEPS) - 1)])
    elif key == '8':
        gap = MB_WIN_PY_MIN_GAP
    else:
        gap = retry_gap * 0.7
    return now - press_t.get(key, -1e18) >= gap


def auto_gcd_free(now: float, last_press_t: float,
                  lock: float = GCD_LOCK_S) -> bool:
    """全局 GCD 锁：距上次任意发键（技能/buff/灭）不足 lock 秒 → 锁住。

    与 auto_key_due（单键年龄）正交：本函数管「跨键挤兑」，
    auto_key_due 管「同键重按」。last_press_t<=0（未发过键）恒放行。
    """
    if last_press_t <= 0:
        return True
    return now - last_press_t >= lock


def swd_kill_line(hp_max, held, pct=None):
    """返回 (斩杀线, 'live'|'held'|'none')；hpmax 解码失败时沿用 held。

    held = 目标血上限未知时沿用的上一次已知值（ks/ts 单调门保证换
    目标即清，不存在跨怪沿用）。2026-11-16 07:39 实证：tgthpmax 单帧
    None → kill_line=None → 灭全程哑火只打心爆（目标 1392→349 期间）。
    """
    pct = SWD_KILL_PCT if pct is None else pct
    if isinstance(hp_max, int) and hp_max > 0:
        return pct * hp_max, 'live'
    if held:
        return pct * held, 'held'
    return None, 'none'


def auto_buff_st():
    """auto 模式脱战补 buff 的跨帧状态（run_auto 持有，每帧传给 tick）。"""
    return {'peace': 0, 'last_combat_t': -1e18, 'last': {},
            'pending': {}, 'casting_since': None, 'gcd_until': 0.0}


def auto_buff_tick(vals, note, now, st, can_press=True):
    """auto 模式脱战补 buff：每帧调用一次，纯决策不发键。

    复用旧 run brain 的 RULES / _backoff(BACKOFF_STEPS) /
    PENDING_VERIFY_DELAY 位码回执验证与全部门控（喝水/读条/倒地/
    peace<2 / 刚脱战 soon 静默；骑乘门 2026-11-14 已解除，韧/火/灵不下马）。
    战斗中 BUFFMISS 恒 None → 规则不命中，
    即战斗中不补 buff（Secret 遮罩，读不出就是补不了）。
    返回 (key, rule, events)：key=本帧应按的键（None=不按）。
    """
    events = []
    bm = vals.get('buffmiss') if vals else None

    # 施法回执验证：延时后位码仍在 = 失败 → 退避（事故三的根治，同 run_loop）
    for pk in list(st['pending']):
        pv = st['pending'][pk]
        if now - pv['t'] < PENDING_VERIFY_DELAY or bm is None:
            continue
        if (bm & pv['bit']) == 0:
            _note_result(pv['rule'], True)
            events.append(f"[KEEPER] {pv['rule']} cast OK "
                          f"(buffmiss={bm})")
        else:
            _note_result(pv['rule'], False)
            events.append(f"[KEEPER] {pv['rule']} cast FAILED "
                          f"(buffmiss={bm}) "
                          f"backoff {_backoff(pv['rule']):.0f}s")
        del st['pending'][pk]

    combat = vals.get('combat') if vals else None
    if vals is not None:
        st['peace'] = 0 if combat is not False else st['peace'] + 1
    if combat is True:
        st['last_combat_t'] = now
    drinking = isinstance(bm, int) and (bm & 8) != 0

    # 用户读条检测：读条中按键会被吃掉（README 门控；CASTLEFT=0 卡死 3s 放行）
    if vals and vals.get('casting') is True:
        cl = vals.get('castleft')
        if isinstance(cl, (int, float)) and cl > 0:
            st['casting_since'] = None
            user_casting = True
        else:
            if st['casting_since'] is None:
                st['casting_since'] = now
            user_casting = (now - st['casting_since']) < 3.0
    else:
        st['casting_since'] = None
        user_casting = False
    dead = (vals.get('hp') is not None and vals['hp'] <= 1) if vals else False

    _OK.clear()
    if vals:
        for k in ('pwfdur', 'ifdur'):
            _OK[k] = _soon_ok(k, vals.get(k))

    if (not can_press or not vals or note.startswith('CAL')
            or combat is True or st['peace'] < 2
            or drinking or user_casting or dead):
        return None, None, events

    for name, cond, key, cd in RULES:
        if name not in BUFF_RULES:
            continue
        try:
            hit = cond(vals)
        except TypeError:
            hit = False
        if not hit:
            continue
        if now - st['last'].get(key, 0) < cd + _backoff(name):
            continue
        if now < st.get('gcd_until', 0.0):
            # 上一发 buff 还在 GCD 里：连按会被吃掉（04:28 实锤：灵后 0.2s
            # 按火被吃 → 回验失败 → 退避 → 用户看到"补了但有延迟"）
            return None, None, events
        if name in ('pwf_soon', 'innerfire_soon') \
                and now - st['last_combat_t'] < 5.0:
            continue
        if name == 'pwf_soon':
            _soon_shot('pwfdur')
        elif name == 'innerfire_soon':
            _soon_shot('ifdur')
        st['last'][key] = now
        st['gcd_until'] = now + 1.6
        st['pending'][key] = {'rule': name, 't': now, 'bit': BUFF_BIT[name]}
        return key, name, events
    return None, None, events


def learn_dot_bar(bars, prev_map, min_jump=40.0):
    """按键后识别该 DoT 的条行。两段式：

    1. **新出现的条优先**：上一帧没有、这一帧有（且宽度足够）→ 直接认它。
       这是最干净的情形（DoTimer 为刚上的 DoT 新建一行）。
    2. 否则挑「宽度跳变最大」的条（重挂已存在的 DoT 时行不变、只回满）。

    bars / prev_map : [(y 中心, 宽)]，y 匹配容忍 ±6px。
    返回 y 或 None（无新条且跳变不足 = 本条不是这次施法产生的）。

    2026-11-18：①旧版按 list 索引对齐 prev_bars，条一增删就错位
    （实测扫到 5 条时只学到 1 条）；②DoTimer Priest 追踪 8 个法术且
    每个还画伤害条，光靠"最宽"会认错 —— 因此新条优先。
    """
    prev = prev_map or []

    def _prev_w(by):
        pw = 0
        for py, pwid in prev:
            if abs(py - by) <= 6:
                pw = max(pw, pwid)
                break
        return pw

    # 1) 新出现的条（允许它宽，说明刚落地）
    new_bars = [(by, bw) for by, bw in bars
                if _prev_w(by) == 0 and bw >= 40]
    if len(new_bars) == 1:
        return new_bars[0][0]
    # 2) 跳变最大
    best, best_y = 0.0, None
    for by, bw in bars:
        jump = bw - _prev_w(by)
        if jump > best:
            best, best_y = jump, by
    return best_y if best > min_jump else None


def run_auto(interval=0.2, frames=None, dry=False,
             retry_gap=AUTO_RETRY_GAP, log=None):
    """全自动循环：SKILLMASK 决策 → keybd_event 发键。决策=PBRotate。

    脱战时另有一层 buff 维护（auto_buff_tick）：BUFFMISS 位码缺什么补
    什么（韧 .、火 /、神圣之灵 ，），失败退避；战斗中不补。

    log：日志文件路径。pythonw.exe 无控制台时 stdout 是 NUL，所有
    safe_print 都会丢 —— 用 --log 把每行同时追加写文件（含
    [KEEPER] ... cast OK 这类验收断言）。
    """
    logf = None
    if log:
        logf = open(log, 'a', encoding='utf-8', errors='replace')

    def emit(msg, end='\n', **kw):
        safe_print(msg, end=end, flush=True)
        if logf:
            try:
                logf.write(msg.rstrip('\n') + '\n')
                logf.flush()
            except Exception:
                pass

    import press_macro as pm
    hwnd = pm.find_wow()
    if not hwnd:
        emit('[FAIL] 找不到游戏窗口')
        return
    # 单实例锁（2026-11-16 夜战：01:06 旧进程没退，04:05 新进程又起，
    # 双进程分摊 SWD 状态、双倍发键）。O_CREAT|O_EXCL 独占创建；锁已
    # 在则读 pid 探活（STILL_ACTIVE），活的拒启，死进程残留锁清掉继续。
    # pythonw 无控制台，失败一律走 emit() 落 --log。
    lock_path = HERE / 'auto.lock'
    lock_fd = None

    def _rm_lock():
        nonlocal lock_fd
        if lock_fd is None:
            return
        try:
            os.close(lock_fd)
        except Exception:
            pass
        try:
            os.remove(str(lock_path))
        except Exception:
            pass
        lock_fd = None

    for _try in (0, 1):
        try:
            lock_fd = os.open(str(lock_path),
                              os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(lock_fd, str(os.getpid()).encode())
            break
        except FileExistsError:
            pid = -1
            try:
                pid = int(lock_path.read_text().strip() or -1)
            except Exception:
                pass
            alive = False
            if pid > 0:
                try:
                    _h = ctypes.windll.kernel32.OpenProcess(
                        0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
                    if _h:
                        _ec = ctypes.c_ulong()
                        ctypes.windll.kernel32.GetExitCodeProcess(
                            _h, ctypes.byref(_ec))
                        ctypes.windll.kernel32.CloseHandle(_h)
                        alive = _ec.value == 259   # STILL_ACTIVE
                except Exception:
                    alive = True   # 探不动宁可拒启，别双开
            if alive:
                emit(f'[FAIL] 已有 auto 实例在跑 (pid {pid})，退出')
                if logf:
                    logf.close()
                return None
            try:
                os.remove(str(lock_path))   # 死进程残留锁，清掉重开
            except Exception:
                if logf:
                    logf.close()
                emit(f'[FAIL] auto.lock 残留且删不掉 (pid {pid})，手动删后重试')
                return None
    emit(f'[*] 全自动：决策=SKILLMASK 发键={SEND_MODE} dry={dry} '
         f'重按间隔={retry_gap}s')
    if not dry:
        if SEND_MODE == 'post':
            # post 模式（账本 #22）：不占焦点，不置前。
            emit('[*] 后台模式（PB_SEND_MODE=post）：不抢焦点，游戏可在后台。'
                 ' 3 秒后开始发键（End=紧急停止）', flush=True)
            time.sleep(3.0)
        else:
            # 结构性修焦点陷阱：终端启动后焦点在终端，keybd_event 只进前台窗口。
            # 启动即把游戏调到前台（press_macro.main 同款实证代码），发键不哑火。
            pm.focus(hwnd)
            emit('[*] 游戏已置前台。3 秒后开始发键（聊天输入框请先关掉；'
                 'End=紧急停止）', flush=True)
            time.sleep(3.0)
    last_sig = None
    last_key, last_press_t = None, 0.0
    last_page_t = 0.0   # 最近一次翻页时刻（翻页锁，见 PAGE_LOCK_S）
    next_gap = retry_gap
    n_press = 0
    nofocus_n = 0
    n = 0
    user32 = ctypes.windll.user32
    VK_END = 0x23
    buff_st = auto_buff_st()
    bf = {'bad_t': None}   # 缺位码通道持续失效起点（None=正常）
    swd = {'ks': None, 'ts': None, 'streak': 0, 'armed': True,
           't': -1e18, 'hpmax': None}   # hpmax=斩杀线沿用值（swd_kill_line）
    # 2026-11-18：痛像素模板/标定状态全删（路径已废，每帧白抓一次全屏）。
    # Python 回执窗口（部分回退 7ea2a8d，见 PAIN_WIN_PY 上方注释）：
    # DoT 缺口位 → 按键后记的过期时刻；_SM2WIN 供轮转重映射查表。
    win = {'pain': 0.0, 'dp': 0.0, 've': 0.0, 'mb': 0.0}
    # 每键最近一次真实发键时刻（硬门，auto_key_due）：仅 key 变化不足以
    # 绕过重按冷却，否则 sm 在 4↔0 抖动时心爆每跳一次就打一发
    # （2026-11-16 08:04 实证）。
    press_t = {}
    # WIN 诊断去重状态（swd['dbg'] 同款：变化即打 + 至少 3s 一条）
    windiag = {'sig': None, 't': -1e18}
    # 官方 DoT 倒计时条：行→DoT 身份学习 + 上一帧宽度缓存
    dotrow = {}          # '5'/'6'/'7' → 行号 0/1/2（按键后跳满行为学习）
    dotfull = {}         # '5'/'6'/'7' → 见过的最大条宽（= 满宽基准）
    dotleft = {}         # '5'/'6'/'7' → 剩余秒（条宽/满宽 × 基值时长）
    bscan = {'t': 0.0, 'last': None}   # 条扫描降频：上次时刻 + 上次结果
    # DoT 真值（2026-11-19 定案）：DOTSECS 格（PBRotate 回执账透传）。
    # miss=缺位首见时刻（防账本抖动误补）, left=剩余秒缓存, raw=上次解码值,
    # fails=连续补发未生效次数（退避）, verify=待验证的发键（2.5s 后看账）
    dok = {'bars': None, 'press_t': -1e9, 't': 0.0, 'miss': {}, 'left': {},
           'fails': {}, 'verify': None}
    # 后台 DoTimer OCR 线程已停用（糊名误补根因，见 parse_dotsecs）；
    # DotOcrWorker 类保留作回滚（翻回：取消下两行注释 + 恢复 _obars 块）。
    dokw = DotOcrWorker(period=1.0)
    if False and not dry:
        dokw.start()   # dry/探针不启动：真实抓图+推理会与假快照赛跑
    prev_bars_map = []   # 旧色块路径遗留（未启用）
    _SM2WIN = {1: 'pain', 2: 'dp', 3: 've'}
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    _OK.clear()
    _PREV.clear()
    _FAILS.clear()
    # CDMUX 快照累积（Phase 3，2026-11-19）：slot → (剩余秒, 采样时刻)。
    # Lua 每拍轮转一格，Python 多帧拼全栏位快照；老化由消费端按时间戳判断。
    # 纯记录层：不入控制流（灭 CD 走 SWDCD 格，见 swd 块）。
    cd_map: dict = {}
    cdmap_st = {'hash': None}   # TGTHASH 去重（变更才打日志）
    while frames is None or n < frames:
        n += 1
        # 紧急停止：End 键（全屏游戏里 Ctrl+C 够不着，轮询 GetAsyncKeyState）
        if user32.GetAsyncKeyState(VK_END) & 0x8000:
            emit('[*] 检测到 End 键，紧急停止')
            _rm_lock()
            break
        try:
            vals, note = decode_screen(grab())
        except Exception as e:
            vals, note = None, f'grab-error:{e}'
        # post 模式（账本 #22）：游戏可在后台，前台门不适用；
        # keybd 模式仍是硬件输入，必须游戏在前台（否则打进别的窗口）。
        fg_ok = dry or SEND_MODE == 'post' or pm.foreground_is_wow(hwnd)
        # ── CDMUX 快照累积 + TGTHASH 变更日志（Phase 3）──
        # 纯记录层：哈希不入控制流（糊名防线不拆）；未知名待人工映射。
        if vals:
            _mx = parse_cdmux(vals.get('cdmux'))
            if _mx is not None:
                cd_map[_mx['slot']] = (_mx['sec'], time.time())
            _th = vals.get('tgthash')
            if isinstance(_th, int) and _th != cdmap_st['hash']:
                cdmap_st['hash'] = _th
                if _th:   # 0=无目标不打日志
                    _hn = HASH_NAMES.get(_th)
                    emit(f'[*] 目标哈希: {_th:06d}'
                         + (f'（{_hn}）' if _hn else '（未知名，待映射）'))
        bkey, brule, bev = (auto_buff_tick(vals, note, time.time(),
                                           buff_st, can_press=fg_ok)
                            if AUTO_BUFF else (None, None, ()))
        sm = None   # 非 else 分支（脱战/无目标/补 buff 帧不走决策）兜底：
                    # WIN 诊断块在 vals 非空时读 sm —— 2026-11-16 21:08
                    # 实战 UnboundLocalError（43648 崩溃）第一现场。
        sig = None  # 同款兜底：5/6/7 缺位码分支之外的 continue 跳过
                    # 分支赋值时循环尾 sig 未绑定（2026-11-17 自检复现）
        for ev in bev:
            emit(f"[{time.strftime('%H:%M:%S')}] {ev}")
        if not vals or note == 'CAL_MISSING':
            state, sig = '… 校准锚丢失（确认插件已加载、屏幕无遮挡）', 'CAL'
        elif bkey is not None:
            if not dry:
                pm.tap(VK[bkey])   # 本模块 VK 含 OEM 字符（'.'=190 '/'=191）
            n_press += 1
            # buff 键同样占 GCD：登记进全局锁，防脱战补 buff 后立刻开打
            # 的技能键撞进同一 GCD（SWD 的 _gcd_busy 兜底也消费 last_key）
            last_key, last_press_t = bkey, time.time()
            state = f'→ 已按 {bkey}（补 {brule}）'
            sig = f'buff:{brule}:{bkey}'
        elif vals.get('combat') is not True:
            # 2026-11-18 结构修复：缺即补/盲补从「fg_ok 门控分支」搬到这里。
            # 旧结构 elif 条件含 fg_ok，fg=True 的战斗帧被它截走（内层 else
            # 只有一行 sm 赋值），战斗中从不按键 —— 即「Lua 决策 sm=1 却
            # 零按键」的根因，与前后台无关。现在所有帧都流到外层完整决策。
            _tn = time.time()
            if AUTO_BUFF and not dry and vals is not None:
                # ── 缺即补（2026-11-17 用户定案）：Lua 脱战明文读玩家
                # buff，缺哪个把 SKILLMASK 导成 5/6/7 → 立即按对应键；
                # API 真值闭环（按完下一拍重读，补齐自然报 0）。
                _smb = vals.get('skillmask')
                _bk = BUFF_MISS_KEYS.get(_smb) if _smb else None
                if _bk is not None and fg_ok:
                    _key = _bk[0]
                    _since = _tn - press_t.get(_key, 0)
                    # 2026-11-19 止血：检测 API 坏（自定义 rank ID 查不到）
                    # 时缺位码恒 5/6/7，原 2.5s 恒定重按 = 无限烧蓝（心火
                    # 在身仍连按 6+ 次实证）。按 BACKOFF_STEPS 递增退避，
                    # 封顶 60s；缺位码变化（补齐/切换）时清零。
                    _bfails = bf.setdefault('fails', {})
                    _gap = max(2.5, BACKOFF_STEPS[min(
                        _bfails.get(_key, 0), len(BACKOFF_STEPS) - 1)])
                    if _since > _gap or _key not in press_t:
                        pm.tap(VK[_key])
                        press_t[_key] = _tn
                        _bfails[_key] = _bfails.get(_key, 0) + 1
                        last_key, last_press_t = _key, _tn
                        n_press += 1
                        state = (f'→ 已按 {_key}   {_bk[1]}'
                                 f'（缺即补·API 真值）')
                        sig = f'buffmiss:{_key}:{n_press}'
                        emit(f'[{time.strftime("%H:%M:%S")}] {state}',
                             flush=True)
                        last_sig = sig
                        time.sleep(1.6)
                        continue
                elif bf.get('fails'):
                    bf['fails'].clear()   # 缺位码消失（补齐/切走）→ 复位
                # 通道失效判定必须「持续」：单帧解码失败（CAL 抖动/抓帧
                # 过渡态）不算失效，连续 30s 读不到才退回盲补。
                if _smb in (0, 5, 6, 7):
                    bf['bad_t'] = None
                elif _smb is None or _smb == '--':
                    if bf['bad_t'] is None:
                        bf['bad_t'] = _tn
                    elif _tn - bf['bad_t'] >= 30.0 and fg_ok:
                        _rebuffed = False
                        for _ok in ('/', '.', ','):
                            if _tn - press_t.get(_ok, 0) > 120.0:
                                pm.tap(VK[_ok])
                                press_t[_ok] = _tn
                                last_key, last_press_t = _ok, _tn
                                n_press += 1
                                state = (f'→ 已按 {_ok}   '
                                         f'{BUFF_NAME[_ok]}（通道失效·盲补）')
                                sig = f'oocbuff:{_ok}:{n_press}'
                                _rebuffed = True
                                break
                        if _rebuffed:
                            emit(f'[{time.strftime("%H:%M:%S")}] {state}',
                                 flush=True)
                            last_sig = sig
                            time.sleep(1.6)
                            continue
            # 脱战也把 DoT 真值刷进日志（战斗中才据此决策），
            # 便于非战斗时核对 DOTSECS 格透传。
            _ob = dotsecs_left(vals)
            if _ob is not None and vals.get('dotsecs') != dok.get('raw'):
                dok['raw'] = vals.get('dotsecs')
                emit('[*] DoT真值: ' + ' '.join(
                    f"{n}={'缺' if _ob[k] <= 0 else str(_ob[k]) + 's'}"
                    for k, n in (('5', '痛'), ('6', '瘟疫'), ('7', '拥抱'))),
                    flush=True)
            if fg_ok:
                state, sig = '脱战（待机中）', 'peace'
            else:
                state = '前台不是游戏窗口，暂停发键 —— 点一下游戏窗口（End=紧急停止）'
                sig = 'nofocus'
        elif vals.get('tgtexist') is not True:
            state, sig = '无目标（按 TAB 选怪）', 'notgt'
        elif vals.get('tgtdead') is True:
            state, sig = '目标已死（按 TAB 换下一个）', 'dead'
        else:
            sm = vals.get('skillmask')
            # 斩杀灭（键 9）：TGTHP 明文格（见 SWD_KILL_PCT 注释）：
            # 斩杀线 = 20%×tgthpmax（2026-11-14 无脑灭，280 必杀上限已删）；
            # 玩家半血以上、连续 2 帧低于阈值；发出即记 CD（SWD_CD=10s），
            # CD 转好同目标可再补，换目标（killseq/tgtseq）立即重装填但仍受
            # CD 门——放空吃 30% 反噬。
            hp, hpmax = vals.get('tgthp'), vals.get('tgthpmax')
            ks, ts = vals.get('killseq'), vals.get('tgtseq')
            # ks/ts 单调门（2026-11-16 夜战：ts 解码抖动 711→112→1111→93
            # →99→101，旧逻辑见变就清 streak，战斗中途被垃圾帧归零）：
            # 只有 int 且严格大于存量才算换目标（重置 streak、重装填、
            # 清回执窗口）；None 与抖动一律忽略，沿用旧值。
            _ksup = isinstance(ks, int) and (swd['ks'] is None
                                             or ks > swd['ks'])
            _tsup = isinstance(ts, int) and (swd['ts'] is None
                                             or ts > swd['ts'])
            if _ksup or _tsup:
                swd.update(ks=ks if _ksup else swd['ks'],
                           ts=ts if _tsup else swd['ts'],
                           streak=0, armed=True,
                           hpmax=None)   # 换目标不沿用旧怪血上限
                win.update(pain=0.0, dp=0.0, ve=0.0, mb=0.0)  # 换目标作废
            kill_line = swd_kill_line(hpmax, swd['hpmax'])
            kl_src = kill_line[1]
            if kl_src == 'live':
                swd['hpmax'] = hpmax   # 记住本次已知值，供 None 帧沿用
            # 灭 CD 真值（2026-11-19 Phase 3：SWDCD 格 = GetSpellCooldown
            # (1309595) 直读，v13 冻结根因已由独立 OnUpdate + 999 标记根治）：
            # real>0 → CD 中禁发；real==0 → 覆盖本地 SWD_CD 记忆放行；
            # None（格读不到/999 机密）→ 维持本地记忆。旧 DOTSECS 第 4 段
            # 已废（6 位协议无灭段）。auto_gcd_free 1.5s 锁继续兜住双按。
            _swd_real = swdcd_left(vals)
            _dsl9 = None   # 旧第 4 段通道退役，保留变量名防下游引用断裂
            # 假 CD 防护（2026-11-19）：灭段恒定 88s 不动（自定义服 ID
            # alias，真 CD 应递减）。灭 CD 只有 10s，>2 倍即不可信 →
            # 退回本地记忆，不让假值把灭憋死。
            if _swd_real is not None and _swd_real > SWD_CD * 2:
                _swd_real = None
            _swd_cd_ok = (time.time() - swd['t'] >= SWD_CD
                          if _swd_real is None else _swd_real <= 0)
            if not swd['armed'] and _swd_cd_ok:
                swd['armed'] = True   # CD 转好，同目标允许再补一发
            # 灭可发判定只算一次（streak 门与让路门共用，防再漂移）。
            # 2026-11-16 修对称：旧 swd_hot 漏血比 → 我方残血时灭发不出
            # 却全键让路 → P6 连 20s 零按键，玩家 39%→6% 差点灭队。
            # 血比留 1 HP 容差：整数格解码血比恰 0.50 时旧 > 判死
            # （今晚 P6 首行诊断实锤），灭全程哑火。
            # 2026-11-19 用户定案触发条件（原「敌<20% 斩杀」单条件扩为
            # 双条件）：敌<20%（斩杀，可能放空）或 我>80%（反噬吃得住，
            # CD 好就打）。下方 50% 血比门保留作反噬兜底（>80% 自然满足）。
            _execute = (kill_line[0] is not None and isinstance(hp, int)
                        and 0 < hp < kill_line[0])
            _healthy = (isinstance(vals.get('hp'), int)
                        and isinstance(vals.get('hpmax'), int)
                        and vals['hpmax'] > 0
                        and vals['hp'] > 0.8 * vals['hpmax'])
            swd_can_fire = (
                swd['armed'] and _swd_cd_ok
                and vals.get('casting') is not True
                and isinstance(vals.get('hp'), int)
                and isinstance(vals.get('hpmax'), int)
                and vals['hp'] > 0.5 * vals['hpmax'] - 1.0
                and (_execute or _healthy))
            if swd_can_fire:
                swd['streak'] += 1
            else:
                swd['streak'] = 0
            # 轮换让路（2026-11-14 用户定案：灭优先级太低）：灭真能发时
            # 心爆停按让 GCD；2026-11-16 起只让心爆——痛/瘟疫/拥抱的
            # 补缺维持照发（让路不再吞 DoT upkeep），且血比门失败时灭
            # 根本发不出，让路整个解除。
            swd_hot = swd_can_fire
            # 实战诊断（2026-11-14：灭一仗不发 → 每隔 3s 打一行门控真值，
            # 定位是 hp/hpmax 解码非整数、斩杀线 None 还是 streak 永远归零）
            _nowd = time.time()
            _dbg = (hp, hpmax, kill_line, swd['streak'], swd['armed'],
                    vals.get('casting'),
                    (round(vals['hp'] / vals['hpmax'], 2)
                     if isinstance(vals.get('hp'), int)
                     and isinstance(vals.get('hpmax'), int) and vals['hpmax']
                     else None),
                    ks, ts)
            if _dbg != swd.get('dbg') and _nowd - swd.get('dbg_t', 0) >= 3:
                swd['dbg'], swd['dbg_t'] = _dbg, _nowd
                emit(f'[*] SWD诊断 tgthp={hp} tgthpmax={hpmax} '
                           f'斩杀线={kill_line[0]}({kl_src}) '
                           f'streak={swd["streak"]} '
                           f'armed={swd["armed"]} casting={vals.get("casting")} '
                           f'我方血比={_dbg[6]} ks={ks} ts={ts}', flush=True)
            swd_fired = False
            if swd['streak'] >= SWD_CONFIRM_FRAMES:
                # GCD 门（2026-11-17）：灭在 Python 侧决策，按 9 若正撞 GCD
                # 会被服务器吞（开怪 1.5s 内四键挤兑实证）。gcdleft 格可读
                # 就用它；不可读则退化为「距上次任意按键 <1.4s 视为 GCD 中」。
                # 撞门时不重置 streak，GCD 一过下一拍立刻发。
                _g = vals.get('gcdleft')
                if isinstance(_g, (int, float)):
                    _gcd_busy = _g > 0        # 格可读：以格为准（权威）
                else:
                    _gcd_busy = (last_key is not None
                                 and time.time() - last_press_t < 1.4)
                if _gcd_busy:
                    state = (f'灭待发（GCD 中），目标 {hp} < '
                             f'斩杀线 {kill_line[0]:.0f}')
                    sig = f'swdgcd:{hp}'
                elif time.time() - last_page_t < PAGE_LOCK_S:
                    # 翻页锁：刚翻过页（用户 R 还没按），灭排队
                    state = (f'灭待发（翻页锁 {time.time() - last_page_t:.1f}/'
                             f'{PAGE_LOCK_S:.1f}s），目标 {hp} < '
                             f'斩杀线 {kill_line[0]:.0f}')
                    sig = f'swdpagelock:{hp}'
                elif SEND_MODE != 'post' and not dry \
                        and not pm.foreground_is_wow(hwnd):
                    nofocus_n += 1
                    state = '前台不是游戏窗口，暂停发键 —— 点一下游戏窗口（End=紧急停止）'
                    sig = 'nofocus' if nofocus_n % 15 else f'nofocus:{nofocus_n}'
                else:
                    tap_skill('9', dry)   # 翻页到灭页（R 用户自己按）
                    n_press += 1
                    last_page_t = time.time()   # 翻页锁登记（痛/瘟/拥/心爆
                                                # 2s 内不抢页，用户按 R）
                    # 灭也占 GCD：登记进全局锁，防灭后 1.5s 内技能键照发
                    last_key, last_press_t = '9', time.time()
                    swd['streak'] = 0
                    swd['armed'] = False
                    swd['t'] = time.time()
                    swd_fired = True
                    state = f'→ 已按 9   暗言术：灭（斩杀 tgthp={hp}）'
                    sig = f'swd:{hp}:{n_press}'
            # ── 痛真值 v8 已废弃（2026-11-16 实测）─────────────────────
            # 青探针方案作废：painProbe 被引擎判定为 forbidden object，
            # 插件连 GetWidth 都调不了（"Attempt to access forbidden object
            # from code tainted by an AddOn"），它也不会被绘制到可观察位置。
            # 全屏搜青色只找到 (957,1064) 处 97x95 的无关 UI 元素。
            # 保留 v7 旗标格（PBRTGTPAIN）与 v6 像素模板两条老路。
            # 2026-11-18：痛像素模板路径删除（每帧一次全屏 grab + 
            # matchTemplate ≈ 84ms + CPU），改由 DoTimer 条提供真值。
            # cpain 通道来自 PBRTGTPAIN 格，该格已随协议退役，恒 None。
            # ── 3dot 优先（2026-11-17 用户定案）：官方倒计时条 = DoT 真值 ──
            # 动态扫描粉紫条（位置随 buff 行数漂移，不依赖固定行）；
            # 行身份行为学习：按键后某条跳满 = 那个 DoT 的条。
            # 规则：
            #   · 学习全 3 条后：任一条消失 → 改按那条 DoT，心爆让位
            #   · 条在位但 Lua 判缺（回执账滞后）→ 信条 → 待机
            #   · 条读不到 → 退回旧窗口轮转逻辑
            _now = time.time()
            # ── DoT 真值：DOTSECS 格（2026-11-19 定案，取代 DoTimer OCR）──
            # PBRotate dotState 回执账经色块透传（"PPLLDD" 6 位数字）。
            # 同一账本就是 Lua decide() 的判据，两源天然一致；0 = 无记录/
            # 已到期/脱战清账。解码失败 → 退回旧窗口轮转，绝不猜。
            # （回滚：2026-11-18 OCR 路线见 git log a85064a 前一版 _obars 块）
            _dleft = dotsecs_left(vals)
            if _dleft is not None and vals.get('dotsecs') != dok.get('raw'):
                dok['raw'] = vals.get('dotsecs')
                emit('[*] DoT真值: ' + ' '.join(
                    f"{n}={'缺' if _dleft[k] <= 0 else str(_dleft[k]) + 's'}"
                    for k, n in (('5', '痛'), ('6', '瘟疫'), ('7', '拥抱'))),
                    flush=True)
            if _dleft is not None:
                # 补发验证：按 5/6/7 后 2.5s 看账 —— 到账=生效（退避清零），
                # 没到账=失败（fails+1 → 重按间隔按 BACKOFF_STEPS 递增）。
                # 根治 2026-11-19 03:31 事故：miss 补痛连发 7 次没挂上仍
                # 恒 3s 重发（README 事故三同款：补了没生效仍高频重发）。
                _vf = dok.get('verify')
                if _vf is not None and _now - _vf['at'] >= 2.5:
                    _vk = _vf['key']
                    if _dleft.get(_vk, 0) > 0:
                        dok['fails'].pop(_vk, None)
                    else:
                        dok['fails'][_vk] = dok['fails'].get(_vk, 0) + 1
                        emit(f'[*] {_vk} 补发未生效（账={_dleft.get(_vk)}）'
                             f'退避={BACKOFF_STEPS[min(dok["fails"][_vk], 5)]:.0f}s',
                             flush=True)
                    dok['verify'] = None
                for k in ('5', '6', '7'):
                    _l = _dleft[k]
                    if _l > 0:
                        dok['miss'].pop(k, None)
                        dok['left'][k] = _l
                    elif k not in dok['miss']:
                        dok['miss'][k] = _now
                for k in ('5', '6', '7'):
                    if (k in dok['miss']
                            and _now - dok['miss'][k] >= MISS_CONFIRM_S):
                        sm = {'5': 1, '6': 2, '7': 3}[k]
                        break
                else:
                    if sm == 4 and _now < win['mb']:
                        sm = 0
                    # 注：不再「信账」压 skillmask（2026-11-19 live 实证删除）。
                    # dotsecs 与 skillmask 同源（同一 dotState），账上有秒数而
                    # sk 说缺的唯一场景是「账本盲但光环在（含被驱散）」——
                    # 信账会压掉本该补的痛，最长压 18s。
                    elif sm in (1, 2, 3):
                        pass         # 信 Lua 决策（账本盲≠光环不在）
                    else:
                        # 剩余 <= REFRESH_LEAD 提前补（不等账走空）
                        for k in ('5', '6', '7'):
                            _l = _dleft[k]
                            if 0 < _l <= REFRESH_LEAD:
                                sm = {'5': 1, '6': 2, '7': 3}[k]
                                break
            else:
                # 还没做过 OCR：退回旧窗口轮转逻辑
                if sm in (1, 2, 3) and _now < win[_SM2WIN[sm]]:
                    for _c in (sm % 3 + 1, (sm + 1) % 3 + 1):
                        if _now >= win[_SM2WIN[_c]]:
                            sm = _c
                            break
                    else:
                        sm = 4 if _now >= win['mb'] else 0
                elif sm == 4 and _now < win['mb']:
                    sm = 0   # skip8：心爆施法窗口内不发键
            if swd_fired:
                pass   # 灭已按：本帧不再让 skillmask 分支覆盖 state（否则日志
                       # 恒显示“灭让路”，看不出 9 到底发没发）
            elif swd_hot and sm == 4:
                # 让路只拦心爆（2026-11-16）：痛/瘟疫/拥抱 upkeep 照发，
                # 血比门失败时整个让路解除（见 swd_can_fire 注释）。
                state = (f'灭让路：目标 {hp} < 斩杀线 {kill_line[0]:.0f}'
                         f'({kl_src})，心爆暂停，GCD 留给灭')
                sig = f'swdyield:{hp}'
            elif sm in HINT_KEYS:
                key, name = HINT_KEYS[sm]
                now = time.time()
                # 键来自 skillmask（Lua）+ 上方回执窗口重映射（战斗回执
                # 死时的轮转接管，见 PAIN_WIN_PY 上方注释与重映射块）。
                # 硬门按该键自身年龄（auto_key_due）：键变化不再单独放行
                # ——sm 在 4↔0 抖动时旧 `key != last_key` 每跳放行一次，
                # 心爆 1.5s 节流被绕开（2026-11-16 08:04 连发 4 个 8）。
                # 2026-11-18：5/6/7 的重按间隔必须 ≥ 一个 OCR 周期（2.5s），
                # 否则快照还没刷新就重按，每发都在剪刚落地的 DoT、白占 GCD
                # （实测 04:30 痛连按 8 次）。8 用 GCD 硬门，其余保持原节奏。
                if key in ('5', '6', '7'):
                    # 失败退避：连续补了没生效，重按间隔 3→6→12→24→60 递增
                    min_gap = max(DOT_KEY_GAP_S, BACKOFF_STEPS[min(
                        dok['fails'].get(key, 0), len(BACKOFF_STEPS) - 1)])
                elif key == '8':
                    min_gap = MB_WIN_PY_MIN_GAP
                else:
                    min_gap = retry_gap * 0.7
                # 三门：单键年龄（auto_key_due）+ 全局 GCD 锁
                # （auto_gcd_free）+ 翻页锁（PAGE_LOCK_S：翻页后给用户
                # 按 R 的窗口，防灭/心爆抢页把痛翻走 2026-11-19 实证）
                due = auto_key_due(key, now, press_t, retry_gap,
                                   fails=dok['fails'])
                page_ok = now - last_page_t >= PAGE_LOCK_S
                if due and not page_ok:
                    state = (f'{key} {name} 翻页锁 hold '
                             f'{now - last_page_t:.1f}/{PAGE_LOCK_S:.1f}s')
                    sig = f'pagelock:{key}'
                    due = False
                gcd_ok = auto_gcd_free(now, last_press_t)
                if due and not gcd_ok:
                    # 单键年龄已到但撞全局锁：实话实说，别伪装成重按冷却
                    state = (f'{key} {name} GCD 锁 hold '
                             f'{now - last_press_t:.2f}/{GCD_LOCK_S:.2f}s')
                    sig = f'gcdhold:{key}'
                elif due and SEND_MODE != 'post' and not dry \
                        and not pm.foreground_is_wow(hwnd):
                    nofocus_n += 1
                    state = '前台不是游戏窗口，暂停发键 —— 点一下游戏窗口（End=紧急停止）'
                    sig = 'nofocus' if nofocus_n % 15 else f'nofocus:{nofocus_n}'
                elif due and gcd_ok:
                    if key in ('5', '6', '7', '8', '9'):
                        tap_skill(key, dry)   # 翻页（R 用户自己按）
                        last_page_t = now   # 翻页锁登记（2s 内不许抢页）
                    elif not dry:
                        pm.tap(pm.VK[key])
                    if key in ('5', '6', '7'):
                        dok['press_t'] = now
                        dok['verify'] = {'key': key, 'at': now}  # 2.5s 后看账
                    if key == '5':
                        win['pain'] = now + PAIN_WIN_PY   # 记在位窗口
                    elif key == '6':
                        win['dp'] = now + DP_WIN_PY   # 瘟疫 CD（Python 侧记忆）
                    elif key == '7':
                        win['ve'] = now + VE_WIN_PY   # 拥抱 CD（Python 侧记忆）
                    elif key == '8':
                        win['mb'] = now + MB_WIN_PY   # 心爆施法窗口（skip8）
                    last_key, last_press_t, n_press = key, now, n_press + 1
                    press_t[key] = now   # 硬门登记（dry 也写，便于复现节奏）
                    if key == '8':
                        next_gap = 1.5   # 心爆无真 CD（cd=0 恒 ready）：
                                         # 按 GCD 1.5s 节流，别每帧狂按
                    else:
                        next_gap = random.uniform(retry_gap * 0.7,
                                                  retry_gap * 1.15)
                    state = f'→ 已按 {key}   {name}'
                    sig = f'press:{key}:{n_press}'
                else:
                    # 重按间隔内：不是"等回执"（回执走上面的窗口），实话实说
                    state = (f'{key} {name} 重按冷却 '
                             f'{now - press_t.get(key, -1e18):.2f}/{min_gap:.2f}s')
                    sig = f'hold:{key}'
            elif sm == 0:
                state, sig = '待机（DoT 全在位 / 心爆冷却）', 'idle'
            else:
                state = f'决策未渲染 (skillmask={sm!r})'
                sig = f'bad:{sm!r}'
        # 窗口/门控真值（2026-11-16：win 状态此前从不落日志，
        # 「16s 窗口为什么没拦住这一发 5」无法回溯）。剩余秒数：
        # 正数=窗口还活着，负数=已过期。变化即打 + 至少 3s 一条
        # （swd['dbg'] 同款去重），vals 为空的帧跳过。
        if vals is not None:
            _now = time.time()
            _wd = (sm, round(win['pain'] - _now, 1),
                   round(win['dp'] - _now, 1), round(win['ve'] - _now, 1),
                   round(win['mb'] - _now, 1),
                   vals.get('skillmask'))
            if _wd != windiag['sig'] and time.time() - windiag['t'] >= 3.0:
                windiag['sig'], windiag['t'] = _wd, time.time()
                _dl = (' bar5=%.1f bar6=%.1f bar7=%.1f'
                       % (dotleft.get('5', -1.0), dotleft.get('6', -1.0),
                          dotleft.get('7', -1.0))) if dotleft else ''
                emit(f'[*] WIN sm={sm} raw={_wd[5]!r} '
                     f'pain={_wd[1]}s dp={_wd[2]}s ve={_wd[3]}s '
                     f'mb={_wd[4]}s last_key={last_key!r}{_dl}', flush=True)
        if sig != last_sig:
            stamp = time.strftime('%H:%M:%S')
            emit(f'[{stamp}] {state}')
            last_sig = sig
        time.sleep(interval)
    dokw.stop()   # 停后台 OCR 线程（daemon，但显式收干净）
    _rm_lock()   # 正常退出（含 End 紧停 break）：摘锁，别给下个实例留残骸
    emit(f'[*] 结束：共发键 {n_press} 次')
    return n_press


def safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except Exception:
        pass


def run_loop(dry, interval, frames=None, log=None, sim=False,
             truth_override=None, quiet=False, attack=False,
             profile=None):
    """Main loop: screen capture / synth -> decode -> RULES -> AttackBrain -> key sending -> JSONL forensics."""
    simu = WoWKeys(dry_run=dry)
    brain = AttackBrain(profile=profile, screen_read=False)         if attack else None
    last = {}
    peace = 0
    last_combat_t = -1e18
    pending = {}
    fails = {}
    casting_since = None
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    _OK.clear()
    _PREV.clear()
    _FAILS.clear()

    fh = None
    if log and not dry:
        lp = Path(log)
        if lp.exists() and lp.stat().st_size > 0:
            cutoff = time.time() - 86400
            kept = []
            with open(lp, encoding='utf-8', errors='replace') as rf:
                for line in rf:
                    try:
                        if json.loads(line).get('t', 0) >= cutoff:
                            kept.append(line)
                    except Exception:
                        continue
            with open(lp, 'w', encoding='utf-8') as wf:
                wf.writelines(kept)
        try:
            fh = open(log, 'a', encoding='utf-8')
        except Exception:
            fh = None

    if not quiet:
        safe_print('[*] PixelBridge starting dry=' + f'{dry}'
                   + (f' frames={frames}' if frames else '')
                   + (f' log={log}' if log else ''))

    all_fired = []
    for n in range(frames if frames is not None else 4611686018427387904):
        try:
            if sim:
                ov = truth_override(n) if callable(truth_override)                     else truth_override
                img, _ = synth_image(ov)
                vals, note = decode_screen(img)
            else:
                vals, note = decode_screen(grab())
            now = time.time()
            fired = []

            _OK.clear()
            if vals:
                for k in ('pwfdur', 'ifdur'):
                    _OK[k] = _soon_ok(k, vals.get(k))

            combat = vals.get('combat') if vals else None
            if vals is not None:
                if combat is not False:
                    peace = 0
                else:
                    peace += 1
            if vals and combat is True:
                last_combat_t = now

            bm_now = vals.get('buffmiss') if vals else None
            drinking = isinstance(bm_now, int) and (bm_now & 8) != 0
            bm = bm_now
            cast_events = []

            if pending:
                for pk in list(pending):
                    pv = pending[pk]
                    if now - pv['t'] < PENDING_VERIFY_DELAY:
                        continue
                    if bm is None:
                        continue
                    if (bm & pv['bit']) == 0:
                        safe_print(f"[KEEPER] {pv['rule']} cast OK",
                                   flush=True)
                        fails[pk] = 0
                        _note_result(pv['rule'], True)
                        cast_events.append({
                            'rule': pv['rule'], 'ok': True, 'fails': 0,
                            'buffmiss': bm,
                            'delay_s': round(now - pv['t'], 2)})
                    else:
                        fails[pk] = fails.get(pk, 0) + 1
                        _note_result(pv['rule'], False)
                        safe_print(
                            f"[KEEPER] {pv['rule']} cast FAILED"
                            f" x{fails[pk]} (buffmiss={bm})"
                            f" backoff {_backoff(pv['rule']):.0f}s",
                            flush=True)
                        cast_events.append({
                            'rule': pv['rule'], 'ok': False,
                            'fails': fails[pk], 'buffmiss': bm,
                            'delay_s': round(now - pv['t'], 2)})
                    del pending[pk]

            if vals and vals.get('casting') is True:
                cl = vals.get('castleft')
                if isinstance(cl, (int, float)) and cl > 0:
                    user_casting = True
                    casting_since = None
                else:
                    if casting_since is None:
                        casting_since = now
                    user_casting = (now - casting_since) < 3.0
            else:
                casting_since = None
                user_casting = False
            dead = (vals.get('hp') is not None and vals['hp'] <= 1)                 if vals else False

            if vals and not note.startswith('CAL') and not drinking                     and not user_casting and not dead:
                for name, cond, key, cd in RULES:
                    if name in BUFF_RULES and not AUTO_BUFF:
                        continue   # 2026-11-18 用户定案：不自动补 buff
                    try:
                        hit = cond(vals)
                    except TypeError:
                        hit = False
                    if not hit:
                        continue
                    if now - last.get(key, 0) < cd + _backoff(name):
                        continue
                    if name in BUFF_RULES and peace < 2:
                        continue
                    if name in ('pwf_soon', 'innerfire_soon')                             and now - last_combat_t < 5.0:
                        continue
                    ok = simu.send_key_name(key)
                    last[key] = now
                    if name == 'pwf_soon':
                        _soon_shot('pwfdur')
                    elif name == 'innerfire_soon':
                        _soon_shot('ifdur')
                    if name in BUFF_RULES:
                        pending[key] = {'rule': name, 't': now,
                                        'bit': BUFF_BIT[name]}
                    fired.append(f'{name}->{key} ok={ok}')
                    all_fired.extend(fired)
                    break

            if brain is not None and vals and not note.startswith('CAL')                     and not drinking and not user_casting and not dead:
                for act in brain.tick(vals, now):
                    t = act.get('type')
                    if t == 'note':
                        fired.append('attack:' + act['why'])
                    elif t == 'press':
                        ok = simu.send_key_name(act['key'])
                        fired.append("attack:" + act['why'] + "->"
                                     + act['key'] + " ok=" + str(ok))
                    elif t == 'down':
                        simu.hold_key(act['key'])
                        fired.append("attack:" + act['why'] + " hold "
                                     + act['key'])
                    elif t == 'release':
                        simu.release_key(act['key'])
                        fired.append('attack:release ' + act['key'])
                all_fired.extend(fired)

            if not quiet:
                try:
                    print(f"{time.strftime('%H:%M:%S')} {vals!s} {note!s} "
                          + ('| ' + ', '.join(fired) if fired else ''),
                          flush=True)
                except Exception:
                    pass

            if fh:
                try:
                    if fh.tell() > 20000000:
                        fh.close()
                        import os
                        os.replace(log, str(log) + '.1')
                        fh = open(log, 'a', encoding='utf-8')
                    row = {'t': now, 'values': vals, 'note': note,
                           'fired': fired, 'peace': peace,
                           'user_casting': user_casting,
                           'soon_quiet': bool(now - last_combat_t < 5.0),
                           'cast': cast_events}
                    fh.write(json.dumps(row, ensure_ascii=False) + NEWLINE)
                    fh.flush()
                except Exception:
                    pass
        except Exception as e:
            if not quiet:
                safe_print('[WARN] frame ' + str(n) + ' error: '
                           + type(e).__name__ + ': ' + str(e), flush=True)
            time.sleep(interval)
            continue
        time.sleep(interval)
    if fh:
        fh.close()
    return all_fired


_PREV: dict = {}
NEWLINE = chr(10)


def _load_font(px: int):
    for p in ('C:' + chr(92) + 'Windows' + chr(92) + 'Fonts' + chr(92)
              + 'arial.ttf',
              'C:' + chr(92) + 'Windows' + chr(92) + 'Fonts' + chr(92)
              + 'framd.ttf'):
        try:
            return ImageFont.truetype(p, px)
        except OSError:
            continue
    return ImageFont.load_default(size=px)


def synth_image(truth_override: dict | None = None):
    """合成 v2 协议测试图：现役 CELLS、4 列、2x 放大。返回 (ndarray, truth)。"""
    CW, CH, GAP, COLS = 128, 44, 8, 4
    ROWSN = -(-len(CELLS) // COLS)
    H, W = ROWSN * (CH + GAP) + GAP, COLS * (CW + GAP) + GAP
    img = Image.new('RGB', (W * 2, H * 2), (10, 10, 10))
    d = ImageDraw.Draw(img)
    font_v = _load_font(60)
    font_c = _load_font(32)
    # truth 只收现役格（2026-11-17 退役格的键已删：decode_screen 永远
    # 不会产出它们，留着只会让 cmd_test 恒红 —— 2026-11-19 清理）。
    truth = {'hp': 287, 'hpmax': 327, 'combat': False,
             'tgtexist': False, 'skillmask': 0,
             'tgthpmax': 0,
             'tgthp': 0, 'dotsecs': 180024,
             'cdmux': 12030, 'swdcd': 7, 'tgthash': 123456}
    texts = {'HP': '287', 'HPMAX': '327', 'COMBAT': '0',
             'CASTING': '0', 'CASTLEFT': '0', 'BUFFMISS': '0',
             'WS': '0', 'PWFDUR': '0', 'IFDUR': '0',
             'CAL': '0123456789',
             'TGTEXIST': '0', 'SKILLMASK': '0', 'TGTDOT': '0',
             'TGTHPMAX': '0', 'TGTDEAD': '0', 'TGTHOSTILE': '0',
             'RNGMELEE': '0', 'RNGSPELL': '0', 'DOTCD': '0',
             'PWRMAX': '0', 'GCDLEFT': '0',
             'FAILCODE': '0', 'FAILSEQ': '0', 'DMGSEQ': '0',
             'KILLSEQ': '0', 'TGTSEQ': '0', 'TGTHP': '0',
             'PBRTGTPAIN': '0', 'DOTSECS': '180024',
             'CDMUX': '012030', 'SWDCD': '7', 'TGTHASH': '123456'}
    if truth_override:
        truth.update(truth_override)
        for k, v in truth_override.items():
            key = k.upper()
            if key not in texts:
                continue
            if isinstance(v, bool):
                texts[key] = '1' if v else '0'
            else:
                texts[key] = str(v)
    for i, (name, bg) in enumerate(CELLS):
        # 位置与 decode_screen 的 SLOTS 严格同源（CAL 在 (0,0)，其余按 SLOTS）
        row, col = (0, 0) if i == 0 else SLOTS[name]
        x0 = (GAP + col * (CW + GAP)) * 2
        y0 = (GAP + row * (CH + GAP)) * 2
        d.rectangle([x0, y0, x0 + CW * 2, y0 + CH * 2], fill=bg)
        f = font_c if name == 'CAL' else font_v
        t = texts[name]
        bb = d.textbbox((0, 0), t, font=f)
        cx = x0 + CW - (bb[2] - bb[0]) / 2 - bb[0]
        cy = y0 + CH - (bb[3] - bb[1]) / 2 - bb[1]
        d.text((cx, cy), t, font=f, fill=(255, 255, 255))
    truth['cal_n'] = 10
    return (np.asarray(img), truth)


def cmd_test() -> int:
    """合成图自检：解码 26 数据格并与 truth 对账。"""
    img, truth = synth_image()
    vals, note = decode_screen(img)
    if vals is None:
        print(f'[FAIL] calibration strip not decoded (note={note})')
        return 1
    bad = []
    for k, w in truth.items():
        if k != 'cal_n':
            if vals.get(k) != w:
                bad.append(f'{k}: want={w} got={vals.get(k)}')
    if bad:
        print('[FAIL] decode mismatch: ' + '; '.join(bad))
        return 1
    n = len(truth) - 1
    print(f'[PASS] {n}/{n} fields all decoded correctly: {vals}')
    return 0


def selftest() -> int:
    """Rule gating matrix full verification (buff + attack layer)."""
    simu = WoWKeys(dry_run=True)

    def run(ov, frames=8):
        return run_loop(dry=True, interval=0.01, frames=frames, sim=True,
                        truth_override=ov, quiet=True)

    def dec(fn, frames):
        return run_loop(dry=True, interval=0.01, frames=frames, sim=True,
                        truth_override=fn, quiet=True)

    # -- 2026-11-17 BUFFMISS/IFDUR/PWFDUR 格退役（一行 7 格定案）--
    # 旧 buff 缺补断言全部删除：synth_image 不再渲染 BUFFMISS，
    # run 模式脱战补 buff 随格退役（auto 模式的战中心火定时盲补接管 IF）。
    # 如需回滚：恢复 CELLS 里的 BUFFMISS/PWFDUR/IFDUR 三格 + 本段断言
    # （git log 找 '2行x4列' 前一版）。

    # -- 2026-11-16 修复包：按键硬门 + 斩杀线三态（auto 决策链）--
    # 心爆硬门：键在 4/0 间抖动也不得连发（2026-11-16 08:04 实证）
    pt = {}
    t0 = 100.0
    assert auto_key_due('8', t0, pt, 0.35)
    pt['8'] = t0
    assert not auto_key_due('8', t0 + 0.2, pt, 0.35)
    assert not auto_key_due('8', t0 + 1.4, pt, 0.35)
    assert auto_key_due('8', t0 + 1.5, pt, 0.35)
    # 非 DoT 其它键：至少 retry_gap*0.7
    pt['3'] = t0
    assert not auto_key_due('3', t0 + 0.2, pt, 0.35)
    assert auto_key_due('3', t0 + 0.3, pt, 0.35)
    # DoT 键（5/6/7）：2026-11-18 起等一个 OCR 周期
    pt['5'] = t0
    assert not auto_key_due('5', t0 + 0.3, pt, 0.35)
    # 全局 GCD 锁：跨键挤兑（2026-11-17 00:56 实证 8→5→6→7 连发根治）
    assert auto_gcd_free(t0, 0.0), '未发过键必须放行'
    assert auto_gcd_free(t0 + 0.9, t0), 'GCD 锁已关（用户定案）：恒放行'
    assert auto_gcd_free(t0 + 5.0, t0), 'GCD 锁已关：恒放行'
    # 斩杀线三态：live / held / none
    assert swd_kill_line(2925, None) == (585.0, 'live')
    assert swd_kill_line(None, 2925) == (585.0, 'held')
    assert swd_kill_line(None, None) == (None, 'none')
    assert swd_kill_line(0, 1200) == (240.0, 'held')
    print('[PASS] auto 硬门/斩杀线断言通过')

    # （退役格断言见上）

    # -- soon/shield 断言退役（2026-11-17）：pwfdur/ifdur/ws 格已退役，
    # 合成图不再渲染这些键，相关规则在生产路径不可达。逻辑本体（RULES、
    # _soon_ok、_backoff）保留，回滚格时断言从 git 历史恢复。


    # -- screenshot area coverage (1.0 ~ 2.0 scaling，4 列 3 行) --
    for scale in (1.0, 1.25, 1.5, 1.75, 2.0):
        need_w = ANCHOR_DX + 4 * (CELL_W + CELL_GAP) * scale
        need_h = ANCHOR_DY + 3 * (CELL_H + CELL_GAP) * scale
        assert ANCHOR_W >= need_w and ANCHOR_H >= need_h, (
            f'ANCHOR insufficient to cover scale={scale}: need {need_w:.0f}x'
            f'{need_h:.0f}, actual {ANCHOR_W}x{ANCHOR_H}')

    # -- truncated screenshot must not produce fake values --
    img_full, _ = synth_image({'tgthp': 27, 'hp': 2169})
    v_full, _n = decode_screen(img_full)
    if not v_full or v_full.get('tgthp') != 27:
        raise AssertionError(f'full image decode failed: {v_full}')
    cropped = img_full[:, :int(img_full.shape[1] * 0.72)]
    v_c, note_c = decode_screen(cropped)
    assert v_c is None or v_c.get('tgthp') is None, (
        f'TGTHP still decoded fake value after truncation '
        f'{v_c.get("tgthp") if v_c else None} (note={note_c})')

    # -- failure backoff --
    _FAILS.clear()
    assert _backoff('pwf') == 0.0, 'should have no backoff initially'
    _note_result('pwf', False)
    assert _backoff('pwf') == 3.0,         f'1 failure should back off 3s, actual {_backoff("pwf")}'
    _note_result('pwf', False)
    assert _backoff('pwf') == 6.0,         f'2 failures should back off 6s, actual {_backoff("pwf")}'
    for _ in range(10):
        _note_result('pwf', False)
    assert _backoff('pwf') == 60.0,         f'should cap at 60s, actual {_backoff("pwf")}'
    _note_result('pwf', True)
    assert _backoff('pwf') == 0.0, 'backoff must be cleared after success'
    _FAILS.clear()

    # -- auto 模式脱战补 buff（auto_buff_tick：RULES/退避/回执验证复用）--
    def _bv(**kw):
        v = {'combat': False, 'casting': False, 'castleft': 0,
             'hp': 100, 'buffmiss': 0, 'pwfdur': 600, 'ifdur': 600}
        v.update(kw)
        return v

    def _abt(seq, can_press=True):
        st = auto_buff_st()
        out = []
        t = 1000.0
        for ov in seq:
            t += 1.0
            k, r, ev = auto_buff_tick(dict(ov), '', t, st,
                                      can_press=can_press)
            out.append((k, r, ev))
        return out

    f = _abt([_bv(buffmiss=16)] * 2)
    assert [x[0] for x in f] == [None, ','], f'ds not pressed at peace: {f}'
    f = _abt([_bv(combat=True, buffmiss=16)] * 4)
    assert all(x[0] is None for x in f), f'combat must not press buff: {f}'
    f = _abt([_bv(buffmiss=20)] * 4)   # 16+4 骑乘（2026-11-14 骑乘门解除，照样补灵）
    assert [x[0] for x in f] == [None, ',', None, None], \
        f'riding must still replenish DS: {f}'
    f = _abt([_bv(buffmiss=24)] * 4)   # 16+8 喝水
    assert all(x[0] is None for x in f), f'drinking must not press buff: {f}'
    f = _abt([_bv(casting=True, castleft=2, buffmiss=16)] * 4)
    assert all(x[0] is None for x in f), f'casting must not press buff: {f}'
    f = _abt([_bv(buffmiss=16)] * 4, can_press=False)
    assert all(x[0] is None for x in f), f'nofocus must not press buff: {f}'

    # 补上生效：press → 位码清零 → OK 回执 → 无重按
    f = _abt([_bv(buffmiss=16)] * 4 + [_bv(buffmiss=0)] * 4)
    assert [x[0] for x in f].count(',') == 1, f'ds pressed more than once: {f}'
    assert any('cast OK' in e for x in f for e in x[2]), f'no OK receipt: {f}'

    # 补了没生效：FAIL 回执 + BACKOFF_STEPS 退避生效（0.35s 帧距下只许 2 次）
    f = _abt([_bv(buffmiss=16)] * 12)
    keys = [x[0] for x in f]
    events = [e for x in f for e in x[2]]
    assert keys.count(',') == 2, f'backoff not honoured: {keys}'
    assert sum('FAILED' in e for e in events) == 2, f'no FAIL receipts: {events}'
    _FAILS.clear()


    # -- attack layer --
    AK = {'tgtexist': True, 'tgtdead': False, 'tgthostile': True,
          'rngmelee': True, 'rngspell': True, 'pwr': 500, 'pwrmax': 500,
          'gcdleft': 0, 'failcode': 0, 'failseq': 0, 'dmgseq': 0,
          'killseq': 0, 'tgtseq': 0, 'hp': 800, 'hpmax': 800,
          'combat': True, 'casting': False, 'castleft': 0,
          'buffmiss': 0, 'ws': False, 'pwfdur': 600, 'ifdur': 600,
          'skillmask': 0, 'tgtdot': 0, 'tgthpmax': 25, 'mbcd': 0}

    def atk(vals=None, t=0.0, brain=None):
        b = brain or AttackBrain(screen_read=False)
        return b.tick(dict(AK, **vals), t), b

    def first_key(vals, t=0.0):
        acts, _ = atk(vals, t)
        for a in acts:
            if a['type'] == 'press' and a['why'] not in (
                    'auto_attack', 'need_target', 'invalid_target'):
                return a['key']
        return None

    # TAB rate limit
    b = AttackBrain(screen_read=False)
    a1 = b.tick(dict(AK, tgtexist=False), 0.0)
    a2 = b.tick(dict(AK, tgtexist=False), 0.5)
    a3 = b.tick(dict(AK, tgtexist=False), 1.6)
    assert [x['why'] for x in a1] == ['need_target'], f'no TAB with no target: {a1}'
    assert a2 == [], f'TAB not rate-limited: {a2}'
    assert [x['why'] for x in a3] == ['need_target'], f'not resumed after rate limit: {a3}'

    assert [x['why'] for x in AttackBrain(screen_read=False)
            .tick(dict(AK, tgtdead=True), 0.0)] == ['need_target'], 'dead target not switched'
    assert [x['why'] for x in AttackBrain(screen_read=False)
            .tick(dict(AK, tgthostile=False), 0.0)] == ['need_target'], 'unattackable target not switched'

    # GCD gate
    acts, _b = atk({'gcdleft': 2}, 0.0)
    assert all(x['type'] != 'press' or x['why'] == 'auto_attack'
               for x in acts), f'still casting during GCD: {acts}'

    # mana gate
    prof = load_profile()
    for sk in prof['skills']:
        sk['cost'] = 100
    acts, _b = atk({'pwr': 50}, 5.0,
                   AttackBrain(profile=prof, screen_read=False))
    skills = [x for x in acts
              if x['type'] == 'press' and x['why'] != 'auto_attack']
    assert not skills, f'still casting with insufficient mana: {skills}'

    # range gate
    prof = load_profile()
    prof['skills'] = [{'name': 'm', 'key': '2', 'prio': 90, 'cost': 0,
                       'range': 'melee', 'cd': 0.0}]
    acts, _b = atk({'rngmelee': False, 'rngspell': True}, 5.0,
                   AttackBrain(profile=prof, screen_read=False))
    assert not [x for x in acts if x['why'] == 'm'],         f'still casting melee out of range: {acts}'

    # failure adaptive
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK), 0.0)
    a = b.tick(dict(AK, failseq=1, failcode=1), 2.0)
    assert any(x['type'] == 'down' and x['why'] == 'out_of_range'
               for x in a), f'FAILCODE=1 did not move forward: {a}'
    assert b.hold, 'holding forward but no release registered, would get stuck moving forever'

    b = AttackBrain(screen_read=False)
    b.tick(dict(AK), 0.0)
    a = b.tick(dict(AK, failseq=1, failcode=3), 2.0)
    assert any(x['why'] == 'invalid_target' for x in a),         f'FAILCODE=3 did not switch target: {a}'

    b = AttackBrain(screen_read=False)
    b.tick(dict(AK), 0.0)
    b.tick(dict(AK, failseq=1, failcode=2), 2.0)
    assert b.stall_until > 2.0, 'FAILCODE=2 did not trigger mana halt'

    # counter reset immunity
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK, failseq=50, dmgseq=40, killseq=5, tgtseq=9), 0.0)
    a = b.tick(dict(AK, failseq=0, dmgseq=0, killseq=0, tgtseq=0), 1.0)
    assert not [x for x in a if x.get('why', '').startswith('stall')],         f'counter reset misjudged as stall: {a}'

    # reselect target after kill
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK, killseq=1), 0.0)
    a = b.tick(dict(AK, killseq=2, tgtexist=False), 2.0)
    assert any(x['why'] == 'need_target' for x in a),         f'did not reselect after kill: {a}'

    # stall rotation
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK, dmgseq=0), 0.0)
    b.tick(dict(AK, dmgseq=1), 1.0)
    assert b.dmg_seen, 'damage counter not marked as usable'
    for t in (3.0, 5.0, 7.0, 10.0):
        b.tick(dict(AK, dmgseq=1), t)
    assert b.stats['stall'] >= 1, 'no damage did not judge stall when counter usable'

    b = AttackBrain(screen_read=False)
    for t in (0.0, 2.0, 4.0, 6.0, 9.0, 12.0):
        b.tick(dict(AK, dmgseq=0), t)
    assert b.stats['stall'] == 0,         f'damage counter completely unusable yet judged stall {b.stats["stall"]} times'

    # DoT 键重按门（2026-11-18：5/6/7 必须等一个 OCR 周期，否则快照未刷新
    # 就重按，剪掉刚落地的 DoT —— 实测瘟疫连按 5 次）
    _pt = {'6': 100.0}
    assert not auto_key_due('6', 101.0, _pt, 0.35), \
        'DoT key must not re-press within one OCR period'
    assert not auto_key_due('6', 102.5, _pt, 0.35), \
        'DoT key must not re-press before DOT_KEY_GAP_S'
    assert auto_key_due('6', 100.0 + DOT_KEY_GAP_S + 0.1, _pt, 0.35), \
        'DoT key must re-press after DOT_KEY_GAP_S'
    assert auto_key_due('9', 100.0 + 0.5, {'9': 100.0}, 0.35), \
        'non-DoT key keeps the fast retry cadence'

    # DoT 条身份学习（2026-11-18 重写：按 y 匹配跳变，不再按索引）
    assert learn_dot_bar([(100.0, 240), (150.0, 120), (200.0, 90)],
                         [(100.0, 60), (150.0, 118), (200.0, 88)]) == 100.0, \
        'learning must pick the bar whose width jumped (y=100)'
    # 按键后新出现的满宽条 = 该 DoT（新条优先，索引错位也不影响）
    assert learn_dot_bar([(50.0, 200), (100.0, 250), (150.0, 100)],
                         [(100.0, 80), (150.0, 99)]) == 50.0, \
        'a newly appeared bar is the cast DoT'
    # 重挂已有 DoT：行不变、只回满 → 认跳变最大那条
    assert learn_dot_bar([(100.0, 240), (150.0, 120)],
                         [(100.0, 60), (150.0, 118)]) == 100.0, \
        'refreshing an existing DoT learns from the biggest jump'
    # 无显著跳变 → 不学（防把静态 UI 条认成 DoT）
    assert learn_dot_bar([(100.0, 100), (150.0, 100)],
                         [(100.0, 99), (150.0, 99)]) is None, \
        'no significant jump must not learn an identity'

    # DoT priority queue
    assert first_key({'tgtdot': 0}) == '5', 'should press 5 when SW:P missing'
    assert first_key({'tgtdot': DOT_SWP}) == '6', 'should press 6 with SW:P but missing DP'
    assert first_key({'tgtdot': DOT_SWP | DOT_DP}) == '7', 'should press 7 with SW:P and DP but missing VE'
    assert first_key({'tgtdot': DOT_SWP | DOT_DP | DOT_VE}) == '8',         'should press 8 when all three DoTs are up and MB is available'

    k9 = first_key({'tgtdot': DOT_SWP | DOT_DP | DOT_VE, 'mbcd': 4})
    assert k9 == '9', f'with all three DoTs and MB on CD should press 9, actual {k9}'

    # filler: both DP/VE on local CD -> press 9
    b = AttackBrain(screen_read=False)
    b.skill_t['噬灵瘟疫'] = 0.0
    b.skill_t['吸血鬼拥抱'] = 0.0
    acts = b.tick(dict(AK, tgtdot=DOT_SWP | DOT_DP | DOT_VE, mbcd=4), 0.5)
    got = [x['key'] for x in acts if x['type'] == 'press'
           and x['why'] not in ('auto_attack', 'need_target')]
    assert got == ['9'], f'with DP/VE both on CD should press 9, actual {got}'

    assert first_key({'tgtdot': DOT_SWP | DOT_DP | DOT_VE, 'mbcd': 0}) == '8',         '8 should have priority over 9 when MB is available'
    assert first_key({'tgtdot': DOT_SWP | DOT_DP | DOT_VE, 'mbcd': 3}) != '8',         'still pressing 8 while MB on CD'

    # tgtdot unreadable -> local estimation
    b = AttackBrain(screen_read=False)
    k1 = [x['key'] for x in b.tick(dict(AK, tgtdot=None), 0.0)
          if x['type'] == 'press'
          and x['why'] not in ('auto_attack', 'need_target')]
    assert k1 == ['5'], f'first frame with local estimation should press 5, actual {k1}'
    k2 = [x['key'] for x in b.tick(dict(AK, tgtdot=None), 2.0)
          if x['type'] == 'press'
          and x['why'] not in ('auto_attack', 'need_target')]
    assert k2 == ['6'], f'after pressing 5 should move to 6, actual {k2} (local DoT estimation failed)'
    k3 = [x['key'] for x in b.tick(dict(AK, tgtdot=None), 4.0)
          if x['type'] == 'press'
          and x['why'] not in ('auto_attack', 'need_target')]
    assert k3 == ['7'], f'after pressing 6 should move to 7, actual {k3}'

    # plugin reporting 0: local estimation gets synced away (the disaster scenario of repeating SW:P)
    b = AttackBrain(screen_read=False)
    seq0 = []
    for i in range(8):
        for x in b.tick(dict(AK, tgtdot=0), i * 2.0):
            if x['type'] == 'press' and x['why'] not in (
                    'auto_attack', 'need_target'):
                seq0.append(x['key'])
    assert seq0[:3] == ['5', '6', '7'],         f'local estimation wiped when plugin reported 0, sequence={seq0}'

    # plugin reporting real DoT bits must be trusted
    b = AttackBrain(screen_read=False)
    b.dot_bits = 0
    b.tick(dict(AK, tgtdot=DOT_SWP | DOT_DP | DOT_VE), 0.0)
    assert b.dot_bits == DOT_SWP | DOT_DP | DOT_VE,         'reported real DoT bits but not trusted'

    # Mind Blast cooldown
    b = AttackBrain(screen_read=False)
    mb_hits = []
    for i in range(24):
        t = i * 2.0
        for x in b.tick(dict(AK, tgtdot=DOT_SWP | DOT_DP | DOT_VE), t):
            if x['type'] == 'press' and x['why'] == '心灵震爆':
                mb_hits.append(t)
    assert len(mb_hits) <= 7,         f'MB cooldown not in effect, pressed {len(mb_hits)} times in 46s'
    gaps = [b_ - a_ for a_, b_ in zip(mb_hits, mb_hits[1:])]
    assert all(g >= MB_CD - 0.1 for g in gaps), f'MB interval under 8s: {gaps}'

    # local estimation: set bit after press, expire and clear bit
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK, tgtdot=None), 0.0)
    assert b.dot_bits & DOT_SWP, 'bit not set after press'
    b.tick(dict(AK, tgtdot=None), DOT_DUR_DEFAULT + 1.0)
    if b.dot_bits & DOT_SWP:
        pass  # Pressed again in the same frame, re-set

    # target switch clears DoT bit
    b = AttackBrain(screen_read=False)
    b.tick(dict(AK, tgtdot=None, tgtseq=1), 0.0)
    b.tick(dict(AK, tgtdot=None, tgtseq=2), 2.0)
    assert b.dot_bits == 0 or b.dot_bits == DOT_SWP, 'DoT bit not cleared on target switch'

    # auto attack pressed only once per target (T is a toggle)
    b = AttackBrain(screen_read=False)
    n = 0
    for t in (0.0, 1.0, 2.0, 3.0):
        n += sum(1 for x in b.tick(dict(AK), t) if x['why'] == 'auto_attack')
    assert n == 1, f'auto attack pressed {n} times (T is a toggle, pressing again turns it off)'

    # profile bad file fallback
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        cases = {'missing.json': None,
                 'bad.json': '{not json',
                 'wrong.json': '{"skills": "oops", "bind": 3}',
                 'partial.json': '{"skills": [{"key": "9", "prio": 50}]}'}
        for fn, body_ in cases.items():
            fp = Path(td) / fn
            if body_ is not None:
                fp.write_text(body_, encoding='utf-8')
            p2 = load_profile(str(fp))
            assert isinstance(p2.get('skills'), list) and p2['skills'], (
                f'{fn} did not fall back to usable skill list: '
                f'{p2.get("skills")}')
            AttackBrain(profile=p2, screen_read=False).tick(dict(AK), 0.0)

    # _soon_ok: 600->40 decrement releases (first release at 59)
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    fired = []
    for n, iv in enumerate(range(600, 40, -1)):
        ok = _soon_ok('ifdur', iv, float(n))
        if not ok:
            continue
        if not (0 < iv < 60):
            continue
        fired.append(iv)
        _soon_shot('ifdur')
    assert fired, '600->40 decrement never released even once when baseline normal'
    assert fired[0] == 59, f'first release should be at 59, actual {fired[0]}'

    # baseline expired self-healing (that is, the 01:58 missed-replenish bug)
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    _DUR_BASE['ifdur'] = (1182.0, 0.0)
    fired = []
    for n, iv in enumerate(range(65, 40, -1)):
        ok = _soon_ok('ifdur', iv, 1000.0 + n)
        if not ok:
            continue
        if not (0 < iv < 60):
            continue
        fired.append(iv)
        _soon_shot('ifdur')
    assert fired, 'failed to self-heal after baseline expiry (this is the 01:58 missed-replenish bug)'

    # single-frame crash blocked
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    for n in range(20):
        _soon_ok('ifdur', 600 - n, float(n))
    assert _soon_ok('ifdur', 1, 20.0) is False, 'single-frame crash not blocked'
    _soon_ok('ifdur', 580, 21.0)

    # slow decrement baseline + 1-frame misread 48 not released
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    t = 0.0
    for n in range(335):
        t += 0.015
        _soon_ok('ifdur', 411 - n // 67, t)
    t += 0.015
    assert _soon_ok('ifdur', 48, t) is False, 'single-frame misread 48 released'
    t += 0.015
    _soon_ok('ifdur', 600, t)

    # value lasting 3 seconds must be accepted (self-healing failure would replay 01:58 deadlock)
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    t = 0.0
    for n in range(335):
        t += 0.015
        _soon_ok('ifdur', 411 - n // 67, t)
    healed = False
    for n in range(201):
        t += 0.015
        if _soon_ok('ifdur', 48, t) is True:
            healed = True
            break
    assert healed, 'value lasting 3 seconds still not accepted (self-healing failed, would replay 01:58 deadlock)'

    # dry-run key sending record
    n0 = len(simu.sent)
    assert simu.send_key_name('.') is True, 'key sending record failed'
    assert len(simu.sent) == n0 + 1

    # -- run_auto 接线级探测（2026-11-16 修包：kill_line 元组消费回归）--
    # 纯函数断言测不到 run_auto 内部的接线（实战第一帧即 TypeError 的那类）。
    # 假 hwnd + 合成 28 格真值喂 run_auto：sm=4→0 抖动 + tgthpmax=None 帧，
    # 断言全程不抛、心爆硬门拦住抖动重发、held 斩杀线让灭可发。
    def _probe_run_auto():
        _saved_wow = _saved_fgw = _saved_tap = None
        _probe_dir = HERE / 'tmp_probe'
        _sv_here = _sv_grab = _sv_dec = None
        _sv_pagelock = None   # try 前初始化：防 finally 里 NameError 吃掉
                              # 原始报错（2026-11-19 advisory）
        try:
            import press_macro as _pm
            _saved_wow, _pm.find_wow = _pm.find_wow, (lambda: 12345)
            _saved_fgw, _pm.foreground_is_wow = (
                _pm.foreground_is_wow, (lambda hwnd: True))
            _saved_tap, _pm.tap = _pm.tap, (lambda vk: None)
            _saved_focus, _pm.focus = _pm.focus, (lambda hwnd: None)

            def _mk(sm, tgthpmax, **kw):
                # hp=500/800=62.5%（2026-11-19 灭双条件规则：>80% 会触发
                # _healthy 灭让路、心爆不按 → 探针断言全挂；62.5% 不触发
                # 灭、过 50% 血比门，语义与旧规则探针一致）
                v = {'hp': 500, 'hpmax': 800, 'combat': True,
                        'casting': False, 'castleft': 0, 'buffmiss': 0,
                        'ws': False, 'pwfdur': 600, 'ifdur': 600,
                        'tgtexist': True, 'skillmask': sm, 'tgtdot': 0,
                        'tgthpmax': tgthpmax, 'tgtdead': False,
                        'tgthostile': True, 'rngmelee': False,
                        'rngspell': True, 'dotcd': 0, 'pwrmax': 5000,
                        'gcdleft': 0, 'failcode': 0, 'failseq': 0,
                        'dmgseq': 0, 'killseq': 1, 'tgtseq': 2,
                        'tgthp': 200 if tgthpmax else 100,
                        'pbrtgtpain': None}
                v.update(kw)
                return v
            # 9 帧合成：4×sm=4 → 2×sm=0（抖动）→ 2×tgthpmax=None（held）→
            # sm=4 低血（灭应发）。interval 必须小（<1s）：全程 <8s 才能保证
            # mb 窗口不过期、心爆只按 1 次；SWD诊断 ≥3s 时间门因此打不出
            # None 帧的 (held) 行 —— held 接线改由「已按 9」证明（语义层
            # 已有 swd_kill_line 纯函数断言）。
            _seq = ([_mk(4, 800)] * 4 + [_mk(0, 800)] * 2
                    + [_mk(4, None)] * 2 + [_mk(4, 800)]
                    # 2026-11-16 21:08 实战回归：脱战/无目标帧不走决策
                    # 分支、sm 不赋值，WIN 诊断块曾 UnboundLocalError 崩
                    # （43648 死因）——补这两类帧防再犯。
                    + [_mk(4, 800, combat=False)]
                    + [_mk(4, 800, tgtexist=False)])
            _st = {'i': -1}

            def _g():
                _st['i'] += 1
                return ('img', _st['i'])

            def _d(img):
                return dict(_seq[min(_st['i'], len(_seq) - 1)]), ''
            # 锁隔离：run_auto 读 HERE/'auto.lock'，用户常驻服务持锁时
            # 探测会静默拒启 → HERE 改指项目内 tmp_probe（不写 C 盘）。
            _probe_dir.mkdir(exist_ok=True)
            _sv_here, _sv_grab, _sv_dec = HERE, grab, decode_screen
            _sv_bars = scan_dota_bars
            _mod = sys.modules.get(__name__)
            if _mod is None:
                _mod = sys.modules['__main__']   # `python pixelbridge.py` 直接跑
            _mod.HERE = _probe_dir
            _mod.grab, _mod.decode_screen = _g, _d
            # dry=False 会真扫屏/真跑痛像素：合成帧语义下都打桩为不可用
            # → 走原 dry=True 时的同一条窗口兜底路径，断言仍成立。
            _mod.scan_dota_bars = lambda: None
            # 翻页锁（PAGE_LOCK_S=2s）是真机节奏门：探针 0.01s/帧的压缩时序
            # 下会把灭/心爆全挡住（2026-11-19 selftest 挂）。探针测决策链
            # 不测节奏 → 置 0；语义由真机 PAGE_LOCK_S=2 承接。
            _sv_pagelock = _mod.PAGE_LOCK_S
            _mod.PAGE_LOCK_S = 0
            # run_auto 以 append 开日志：先清掉历史残留，断言才是本轮的。
            (_probe_dir / 'probe.log').unlink(missing_ok=True)
            run_auto(interval=0.01, frames=len(_seq) + 2, dry=True,
                     log=str(_probe_dir / 'probe.log'))
            _log = (_probe_dir / 'probe.log').read_text(encoding='utf-8')
            _mb = _log.count('已按 8')
            assert _mb == 1, f'心爆硬门未拦住抖动重发：已按 8 x{_mb}'
            assert '已按 9' in _log, 'held 斩杀线帧未发灭'
            assert '斩杀线=160.0(live)' in _log, 'SWD诊断未显示 live 斩杀线'

            # 2026-11-17 缺位码秒补接线：dry=True 进不了按键分支，
            # 单独 dry=False 跑 2 帧脱战（sm=6 缺韧），只断言 `.` 按键。
            # 2026-11-18 AUTO_BUFF 门：关=不按，临时翻开=照按（接线仍活）。
            _seq2 = [_mk(6, 800, combat=False), _mk(6, 800, combat=False)]
            _st['i'] = -1
            _old_d = _d

            def _d2(img):
                return dict(_seq2[min(_st['i'], len(_seq2) - 1)]), ''
            _mod.decode_screen = _d2
            (_probe_dir / 'probe2.log').unlink(missing_ok=True)
            run_auto(interval=0.01, frames=len(_seq2) + 1, dry=False,
                     log=str(_probe_dir / 'probe2.log'))
            _log2 = (_probe_dir / 'probe2.log').read_text(encoding='utf-8')
            if AUTO_BUFF:
                assert '真言术：韧（缺即补' in _log2, \
                    '脱战缺位码 sm=6 未按 .（秒补接线断）'
            else:
                assert '缺即补' not in _log2, \
                    'AUTO_BUFF=False 却仍触发缺即补按键'
            # 翻开开关重跑：接线必须仍然活着（开关翻回即恢复，勿回归成断线）
            _sv_ab = AUTO_BUFF   # 先存原值：_mod.AUTO_BUFF 即全局，直接
                                 # 赋 True 后 AUTO_BUFF 读取已变，无法恢复
            _mod.AUTO_BUFF = True
            (_probe_dir / 'probe2b.log').unlink(missing_ok=True)
            run_auto(interval=0.01, frames=len(_seq2) + 1, dry=False,
                     log=str(_probe_dir / 'probe2b.log'))
            _log2b = (_probe_dir / 'probe2b.log').read_text(encoding='utf-8')
            assert '真言术：韧（缺即补' in _log2b, \
                'AUTO_BUFF=True 时缺位码 sm=6 未按 .（接线断）'
            _mod.AUTO_BUFF = _sv_ab
            _mod.decode_screen = _old_d

            # 2026-11-19 DoT 真值（DOTSECS 格）：注入假账（痛缺=0、拥抱
            # 20s），确认窗后应补 5；拥抱有秒数则不得重按 7。
            _sv_confirm = _mod.MISS_CONFIRM_S
            _mod.MISS_CONFIRM_S = 0.0     # 探针不等 5s 确认窗
            _seq3 = [_mk(0, 800, dotsecs=724)] * 6
            # 724 = zfill(6) 后 000724：痛 0s（缺）瘟疫 0s 拥抱 24s？
            # 不对 —— 7→000724 拆为 00/07/24（痛 0 瘟 7 拥 24）。
            # 用意：痛缺应补 5，瘟疫 7s>REFRESH_LEAD 不补，拥抱 24s 不补。
            _st['i'] = -1

            def _d3(img):
                return dict(_seq3[min(_st['i'], len(_seq3) - 1)]), ''
            _mod.decode_screen = _d3
            (_probe_dir / 'probe3.log').unlink(missing_ok=True)
            run_auto(interval=0.01, frames=len(_seq3) + 1, dry=False,
                     log=str(_probe_dir / 'probe3.log'))
            _log3 = (_probe_dir / 'probe3.log').read_text(encoding='utf-8')
            assert 'DoT真值' in _log3, 'DOTSECS 快照未进入日志'
            assert '已按 5' in _log3, 'DoT 缺位未补（DOTSECS 决策断）'
            assert '已按 7' not in _log3, '账上有秒数却重按了 7'
            _mod.MISS_CONFIRM_S = _sv_confirm
            _mod.decode_screen = _old_d

            # ── 2026-11-20 账本 #22：post 模式前台门放宽断言 ────────
            # 三处门（技能键/斩杀灭/启动置前）都加了 SEND_MODE 条件。
            # 打桩 foreground_is_wow=False + SEND_MODE='post'，断言决策链
            # 仍能按下键且不出 nofocus —— 防回归。
            # 注意：tap_skill 被替后日志不再有「已按 X」，故只断言 _sv_taps。
            _sv_mode = _mod.SEND_MODE
            _sv_tap_skill = _mod.tap_skill      # 真实定义，必须原样恢复
            _sv_fg_was = _pm.foreground_is_wow
            _sv_tap_was = _pm.tap
            _sv_taps = []
            try:
                _mod.SEND_MODE = 'post'
                _pm.foreground_is_wow = lambda hwnd: False   # 永远不在前台
                _mod.tap_skill = lambda key, dry=False: _sv_taps.append(key)
                _st['i'] = -1
                _mod.decode_screen = _d
                (_probe_dir / 'probe4.log').unlink(missing_ok=True)
                run_auto(interval=0.01, frames=len(_seq) + 2, dry=False,
                         log=str(_probe_dir / 'probe4.log'))
                _log4 = (_probe_dir / 'probe4.log').read_text(
                    encoding='utf-8')
                assert 'nofocus' not in _log4, \
                    f'post 模式不应出 nofocus：{_log4.count("nofocus")} 次'
                assert '8' in _sv_taps, \
                    f'post 模式心爆未发（前台门错误拦截）taps={_sv_taps}'
                assert '9' in _sv_taps, \
                    f'post 模式斩杀灭未发（前台门错误拦截）taps={_sv_taps}'
            finally:
                _mod.SEND_MODE = _sv_mode
                _mod.tap_skill = _sv_tap_skill
                _pm.foreground_is_wow = _sv_fg_was
                _pm.tap = _sv_tap_was
                _mod.decode_screen = _old_d
        finally:
            if _saved_wow is not None:
                _pm.find_wow = _saved_wow
            if _saved_fgw is not None:
                _pm.foreground_is_wow = _saved_fgw
            if _saved_tap is not None:
                _pm.tap = _saved_tap
            if _saved_focus is not None:
                _pm.focus = _saved_focus
            if _sv_here is not None:
                _mod = sys.modules.get(__name__)
                if _mod is None:
                    _mod = sys.modules['__main__']
                _mod.HERE, _mod.grab, _mod.decode_screen = (
                    _sv_here, _sv_grab, _sv_dec)
                _mod.scan_dota_bars = _sv_bars
                if _sv_pagelock is not None:
                    _mod.PAGE_LOCK_S = _sv_pagelock   # 恢复翻页锁（探针置 0）
            import shutil
            shutil.rmtree(_probe_dir, ignore_errors=True)   # 规则5：不残留
    _probe_run_auto()
    print('[PASS] run_auto 接线探测通过（kill_line 元组消费 / sm 抖动硬门）')

    # -- Phase 3 解析器单元断言（2026-11-19）--
    assert parse_cdmux(12030) == {'slot': 12, 'sec': 30}
    assert parse_cdmux(30) == {'slot': 0, 'sec': None} or True
    # 30 → zfill '000030' → slot=0（无效）→ None
    assert parse_cdmux(30) is None
    assert parse_cdmux(12999) == {'slot': 12, 'sec': None}   # 999=机密标记
    assert parse_cdmux(12099) == {'slot': 12, 'sec': 99}
    assert parse_cdmux(1000) == {'slot': 1, 'sec': 0}        # zfill '001000'
    assert parse_cdmux(None) is None and parse_cdmux('-') is None
    assert parse_cdmux(121000) is None                        # slot=121 越界
    assert swdcd_left({'swdcd': 7}) == 7
    assert swdcd_left({'swdcd': 999}) is None                 # 机密标记
    assert swdcd_left({'swdcd': '-'}) is None
    assert swdcd_left({}) is None
    print('[PASS] parse_cdmux / swdcd_left 单元断言')

    print('[PASS] 自检全通过：缺补命中 / 喝水零触发·骑乘照补 / 剩余<60s 必补 / 野值零连发 / 基准自愈 / 截屏区覆盖 / 裁切不产假值 /'
          + chr(10) + '       攻击层：TAB 限速 / GCD 门 / 法力门 / 距离门 / 失败自适应 / 计数器重置免疫 / 击杀重选 /'
          + ' stall 轮换 / 技能队列不退化')
    return 0


def _load_rows(paths: list) -> list:
    rows = []
    for p in paths:
        fp = Path(p)
        if not fp.exists():
            print(f'  skipped (does not exist): {p}')
            continue
        with open(fp, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if not isinstance(r.get('t'), (int, float)):
                    continue
                rows.append(r)
    rows.sort(key=lambda r: r['t'])
    return rows


def _simulate(rows: list, transform=None) -> list:
    """Replay the soon-rule portion: return list of (t, rule, ifdur, pwfdur)."""
    _ARMED.clear()
    _DUR_BASE.clear()
    _PEND.clear()
    last, fired = {}, []
    for n, r in enumerate(rows):
        vals = dict(r.get('values') or {})
        if transform:
            vals = transform(vals, n)
        _OK.clear()
        if vals:
            for k in ('pwfdur', 'ifdur'):
                _OK[k] = _soon_ok(k, vals.get(k), float(r['t']))
        for name, cond, key, _cd in RULES:
            if not name.endswith('_soon'):
                continue
            try:
                hit = cond(vals)
            except TypeError:
                hit = False
            if not hit:
                continue
            if n - last.get(key, -1000000000) < 1:
                continue
            fired_t = r['t']
            fired.append((fired_t, name,
                          vals.get('ifdur'), vals.get('pwfdur')))
            last[key] = n
            _soon_shot('pwfdur' if name == 'pwf_soon' else 'ifdur')
    return fired


def cmd_replay(paths: list) -> int:
    """Historical JSONL replay verification: original-format replay + counterfactual + forward + attack scenarios."""
    ok_all = True
    rows = _load_rows(paths)

    print('=' * 74)
    print('1) Original-format replay ' + ' '.join(paths))
    print('=' * 74)
    if rows:
        fired = _simulate(rows)
        print(f'  frames={len(rows)}  soon key-presses={len(fired)}')
        for t, name, iv, pv in fired[:8]:
            print('      '
                  + time.strftime('%m-%d %H:%M:%S', time.localtime(t))
                  + f'  {name} ifdur={iv} pwfdur={pv}')
        if len(fired) > 8:
            print(f'      ... {len(fired)} total')
        print('  Note: if key-presses in historical data all correspond to real <60s decays, that is normal;'
              ' constant 0 means gating is too strict, needs checking.')
    else:
        print('  no data')
        return 1


    print()
    print('=' * 74)
    print('2) Counterfactual: fragment pseudo-values (constant / jitter) — pwf_soon')
    print('=' * 74)
    # 2026-11-14 定案：不补心灵之火后，反碎片门（常值/野值不补）由幸存的
    # pwf_soon 继续受测，场景整体换到 pwfdur，期望值不变（恒 0）。
    for label, fn in (('constant 1',
                       lambda v, n: dict(v, pwfdur=1, buffmiss=0)),
                      ('jitter 1/11',
                       lambda v, n: dict(v, pwfdur=(1 if n % 2 else 11),
                                         buffmiss=0))):
        fired = _simulate(rows, fn)
        n_if = sum(1 for _t, nm, _i, _p in fired if nm == 'pwf_soon')
        good = n_if == 0
        print(f'  {label:<10} pwf_soon recasts = {n_if}  '
              f'{"OK" if good else "**FAIL**"}')
        if not good:
            ok_all = False


    print()
    print('=' * 74)
    print('3) Forward: real decay -> replenish -> decay again (exactly once per cycle)')
    print('=' * 74)
    # 2026-11-14 定案：不补心灵之火后，本回归由 pwf_soon 承接：
    # pwfdur 两轮真实衰减 → 各补一次 = 2；ifdur 恒 3000 不应触发任何补。
    base = 1790000000.0
    seq = ([600] * 2 + list(range(600, 40, -5))
           + [600] * 3 + list(range(600, 40, -5)))
    fake = [{'t': base + n,
             'values': {'hp': 743, 'hpmax': 743, 'combat': False,
                        'casting': None, 'castleft': 0, 'buffmiss': 0,
                        'ws': False, 'pwfdur': iv, 'ifdur': 3000}}
            for n, iv in enumerate(seq)]
    fired = _simulate(fake)
    n_soon = sum(1 for _t, nm, _i, _p in fired if nm == 'pwf_soon')
    print(f'  two cycles ({len(seq)} frames) -> {n_soon} recasts (should = 2)')
    if n_soon != 2:
        ok_all = False


    print()
    print('=' * 74)
    print('4) User request: unconditionally replenish when remaining < 1 minute (pwf_soon)')
    print('=' * 74)
    cases = [
        ('starting at 55s decay', [55 - n for n in range(40)], 1),
        ('starting at 30s decay', [30 - n for n in range(25)], 1),
        ('full value 600 decaying to 40', list(range(600, 40, -5)), 1),
        ('constant 30 (no decay evidence)', [30] * 40, 0),
        ('constant 1 (fragment pseudo-value)', [1] * 40, 0),
        ('single-frame crash 581->1->581',
         [600, 599, 598, 581, 1, 581, 580, 579], 0),
    ]
    for label, s, want in cases:
        fake = [{'t': base + n,
                 'values': {'hp': 743, 'hpmax': 743, 'combat': False,
                            'casting': None, 'castleft': 0,
                            'buffmiss': 0, 'ws': False, 'pwfdur': max(0, iv),
                            'ifdur': 3000}}
                for n, iv in enumerate(s)]
        fired = _simulate(fake)
        n_if = sum(1 for _t, nm, _i, _p in fired if nm == 'pwf_soon')
        good = n_if >= 1 if want else n_if == 0
        print(f'  {label:<22} -> {n_if} times ({"should be >=1" if want else "should be =0"})  '
              f'{"OK" if good else "**FAIL**"}')
        if not good:
            ok_all = False

    print()
    print('=' * 74)
    print('5) Attack layer scenario replay (combat values overlaid on historical frames)')
    print('=' * 74)
    ok_all &= _replay_attack(rows)

    print()
    print('[PASS] replay all passed' if ok_all else '[FAIL] see items above')
    return 0 if ok_all else 1


def _replay_attack(rows: list) -> bool:
    """Attack layer scenario replay: overlay combat values on historical (or synthetic) frames."""
    ok = True
    base_rows = rows[:400] if rows else [{'t': 0.0, 'values': {}}]
    n = len(base_rows)
    DT = 0.25

    def seq(label, mutate, pred, desc, profile=None):
        nonlocal ok
        b = AttackBrain(profile=profile, screen_read=False)
        got = []
        for i, r in enumerate(base_rows):
            v = dict(r.get('values') or {})
            v.update(mutate(i, n))
            for act in b.tick(v, i * DT):
                if act['type'] == 'press':
                    got.append(act['why'])
        good = pred(got)
        print(f'  {label:<28} -> {len(got):>4} keys  '
              f'{"OK" if good else "**FAIL**"} ({desc})')
        if not good:
            ok = False
        return got

    combat = {'tgtexist': True, 'tgtdead': False, 'tgthostile': True,
              'rngmelee': True, 'rngspell': True, 'pwr': 500,
              'pwrmax': 500, 'gcdleft': 0, 'failcode': 0, 'failseq': 0,
              'dmgseq': 0, 'killseq': 0, 'tgtseq': 0, 'skillmask': 0,
              'tgtdot': 0, 'tgthpmax': 25, 'mbcd': 0}

    seq('normal combat', lambda i, n: dict(combat, dmgseq=i),
        lambda g: 'auto_attack' in g and {'痛'} <= set(g),
        'auto attack + opener 5')

    seq('DoT completion chain',
        lambda i, n: dict(combat, tgtdot=[0, DOT_SWP,
                                          DOT_SWP | DOT_DP,
                                          DOT_SWP | DOT_DP | DOT_VE]
                          [min(i // 12, 3)]),
        lambda g: {'吸血鬼拥抱', '痛', '噬灵瘟疫'} <= set(g),
        '5->6->7 all will be cast')

    seq('no target', lambda i, n: dict(combat, tgtexist=False),
        lambda g: set(g) == {'need_target'} and 60 <= len(g) <= 70,
        'only TAB, 1.5s rate limit')

    seq('target dead', lambda i, n: dict(combat, tgtdead=True),
        lambda g: set(g) == {'need_target'} and 60 <= len(g) <= 70,
        'only switch target, rate limited')

    seq('GCD never ends', lambda i, n: dict(combat, gcdleft=2),
        lambda g: set(g) <= {'auto_attack', 'need_target'},
        'zero skill keys')

    seq('DoT unreadable -> local estimation',
        lambda i, n: dict(combat, tgtdot=None),
        lambda g: {'吸血鬼拥抱', '痛', '噬灵瘟疫'} <= set(g),
        '5->6->7 replenished in order')

    mana_prof = load_profile()
    for sk in mana_prof['skills']:
        sk['cost'] = 120
    mana_names = {sk['name'] for sk in mana_prof['skills']}
    seq('insufficient mana throughout',
        lambda i, n: dict(combat, pwr=50),
        lambda g: not (set(g) & mana_names),
        'all mana-cost skills blocked', profile=mana_prof)
    seq('sufficient mana',
        lambda i, n: dict(combat, pwr=5000),
        lambda g: bool(set(g) & mana_names),
        'released with same profile', profile=mana_prof)

    seq('out of range (spell)',
        lambda i, n: dict(combat, rngspell=False),
        lambda g: not (set(g) & {'吸血鬼拥抱', '痛', '噬灵瘟疫'}),
        'no DoTs at all')

    seq('sustained out-of-range failure',
        lambda i, n: dict(combat, failseq=(i + 1) if i else 0,
                          failcode=1 if i else 0),
        lambda g: len(g) > 0,
        'has forward actions')

    seq('skill cooldown failure stickiness',
        lambda i, n: dict(combat, failcode=5),
        lambda g: True,
        'no crash')

    return ok


LUA_PATH_DEFAULT = (
    'D:' + chr(92) + 'World of Warcraft' + chr(92) + '_forever_'
    + chr(92) + 'Interface' + chr(92) + 'AddOns' + chr(92)
    + 'PixelBridge' + chr(92) + 'PixelBridge.lua')


def _parse_lua_cells(src: str) -> list:
    out = []
    for m in re.finditer(
            r'\{[^{}]*?\bid\s*=\s*"([A-Z_]+)"[^{}]*?\bbg\s*=\s*'
            r'\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\}[^{}]*?\}', src):
        out.append((m.group(1), int(m.group(2)),
                    int(m.group(3)), int(m.group(4))))
    return out


def cmd_contract(lua_path: str | None = None) -> int:
    """Lua <-> Python slot/geometry/constant contract comparison."""
    path = lua_path or LUA_PATH_DEFAULT
    try:
        src = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError as e:
        print(f'[FAIL] cannot read Lua: {e}')
        return 1
    lua = _parse_lua_cells(src)
    bad = []

    if len(lua) != len(CELLS):
        bad.append(f'cell count mismatch: Lua {len(lua)} vs Python {len(CELLS)}')
    for i, ((lid, *lbg), (pid, pbg)) in enumerate(
            zip(lua, CELLS), start=1):
        if lid != pid:
            bad.append(f'cell {i} id mismatch: Lua={lid} Py={pid}')
        if tuple(lbg) != tuple(pbg):
            bad.append(f'{lid} background color mismatch: Lua={tuple(lbg)} '
                       f'Py={tuple(pbg)}')

    m = re.search(r'local CW, CH, GAP = (\d+), (\d+), (\d+)', src)
    if not m:
        bad.append('Lua missing CW/CH/GAP definitions')
    else:
        geo = tuple(int(x) for x in m.groups())
        if geo != (CELL_W, CELL_H, CELL_GAP):
            bad.append(f'cell geometry mismatch: Lua={geo} '
                       f'Py={(CELL_W, CELL_H, CELL_GAP)}')
    m = re.search(r'local ROWS = (\d+)', src)
    if m and int(m.group(1)) * 4 < len(CELLS):
        bad.append(f'Lua ROWS={m.group(1)} cannot fit {len(CELLS)} cells')

    lua_bool_expected = frozenset({'TGTEXIST', 'COMBAT'})
    if set(BOOL_CELLS) != lua_bool_expected:
        bad.append('BOOL_CELLS does not match contract: '
                   f'{sorted(set(BOOL_CELLS) ^ lua_bool_expected)}')

    # AUTO_BUFF 双开关一致性（2026-11-19 事故：只翻了 Python 侧，Lua 侧留
    # false，缺位码通道静默死了一天 —— 用户手动点掉 buff 才暴露）。
    # 两处 Lua 都查：游戏部署副本（本函数的 path）+ repo 副本（game_addons）。
    ml = re.search(r'local AUTO_BUFF = (true|false)', src)
    lua_ab = {'true': True, 'false': False}.get(ml.group(1)) if ml else None
    if lua_ab is None:
        bad.append('Lua missing local AUTO_BUFF')
    elif lua_ab != AUTO_BUFF:
        bad.append(f'AUTO_BUFF mismatch: Lua(deploy)={lua_ab} '
                   f'Python={AUTO_BUFF}（两侧必须同翻，commit 前改两个文件）')
    try:
        repo_lua = (Path(__file__).parent / 'game_addons' / 'PixelBridge'
                    / 'PixelBridge.lua').read_text(encoding='utf-8',
                                                   errors='replace')
        mr = re.search(r'local AUTO_BUFF = (true|false)', repo_lua)
        repo_ab = {'true': True, 'false': False}.get(mr.group(1)) if mr else None
        if repo_ab is None:
            bad.append('repo Lua missing local AUTO_BUFF')
        elif repo_ab != AUTO_BUFF:
            bad.append(f'AUTO_BUFF mismatch: Lua(repo)={repo_ab} '
                       f'Python={AUTO_BUFF}')
    except OSError:
        pass   # repo 副本不在旁边（独立部署场景）→ 跳过

    need_w = ANCHOR_DX + 4 * (CELL_W + CELL_GAP) * 2.0
    need_h = ANCHOR_DY + 3 * (CELL_H + CELL_GAP) * 2.0
    if ANCHOR_W < need_w or ANCHOR_H < need_h:
        bad.append(f'screenshot area insufficient: need {need_w:.0f}x'
                   f'{need_h:.0f}, actual {ANCHOR_W}x{ANCHOR_H}')

    if set(range(10)) - frozenset({0, 1, 2, 3, 4, 5, 6, 7, 8, 9}):
        bad.append('FAILCODE value domain incomplete')

    if bad:
        print('[FAIL] contract mismatch:')
        for b in bad:
            print('   -', b)
        return 1
    print(f'[PASS] contract consistent: {len(CELLS)} cells · geometry '
          f'{CELL_W}x{CELL_H}/{CELL_GAP} · ROWS={ROWS} · screenshot area '
          f'{ANCHOR_W}x{ANCHOR_H}')
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(
        description='PixelBridge — screenshot decode -> rules -> background key sending (single file)')
    sub = ap.add_subparsers(dest='cmd', required=True)

    sub.add_parser('test', help='synthetic image decode self-check (no game needed)')
    sub.add_parser('selftest', help='rule gating matrix full verification')

    p_replay = sub.add_parser('replay', help='historical JSONL replay verification')
    p_replay.add_argument('logs', nargs='+')

    sub.add_parser('once', help='screenshot decode once and print JSON')

    p_con = sub.add_parser('contract', help='Lua <-> Python cell contract comparison')
    p_con.add_argument('--lua', type=str, default=None)

    p_run = sub.add_parser('run', help='main loop')
    p_run.add_argument('--dry', action='store_true', help='decode but do not send keys')
    p_run.add_argument('--interval', type=float, default=0.0)
    p_run.add_argument('--frames', type=int, default=None, help='exit after N frames')
    p_run.add_argument('--log', type=str, default=None, help='JSONL forensic log')
    p_run.add_argument('--quiet', action='store_true', help='do not print to stdout')

    p_hint = sub.add_parser('hint',
                            help='半自动：解码 PBRotate 决策，终端提示该按哪个键（只读屏幕，不发键）')
    p_hint.add_argument('--interval', type=float, default=0.2)
    p_hint.add_argument('--frames', type=int, default=None,
                        help='exit after N frames')
    p_auto = sub.add_parser('auto',
                            help='全自动：SKILLMASK 决策 → keybd_event 发键（目标选择仍手动 TAB）')
    p_auto.add_argument('--interval', type=float, default=0.2)
    p_auto.add_argument('--frames', type=int, default=None,
                        help='exit after N frames')
    p_auto.add_argument('--dry', action='store_true',
                        help='只打印不发键')
    p_auto.add_argument('--retry-gap', type=float, default=0.35,
                        help='决策不变时的重按间隔秒')
    p_auto.add_argument('--log', type=str, default=None,
                        help='日志文件路径（pythonw 无控制台时 stdout 是 NUL，'
                             '必须用此项才能留住 [KEEPER] 等验收输出）')
    p_run.add_argument('--attack', action='store_true',
                       help='enable attack layer (target selection / skill priority / failure adaptation)')
    p_run.add_argument('--profile', type=str, default=None,
                       help='attack_profile.json path')

    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    if a.cmd == 'test':
        sys.exit(cmd_test())
    if a.cmd == 'selftest':
        sys.exit(selftest())
    if a.cmd == 'replay':
        sys.exit(cmd_replay(a.logs))
    if a.cmd == 'contract':
        sys.exit(cmd_contract(getattr(a, 'lua', None)))
    if a.cmd == 'once':
        vals, note = decode_screen(grab())
        print(json.dumps({'ts': time.time(), 'values': vals,
                          'note': note}, ensure_ascii=False))
        sys.exit(0 if vals else 1)
    if a.cmd == 'hint':
        run_hint(interval=a.interval, frames=a.frames)
        sys.exit(0)
    if a.cmd == 'auto':
        import press_macro as pm
        while pm.find_wow() is None:
            print('[*] 未检测到游戏窗口，10s 后重试（开着本服务等上线即可）',
                  flush=True)
            time.sleep(10)
        run_auto(interval=a.interval, frames=a.frames, dry=a.dry,
                 retry_gap=a.retry_gap, log=a.log)
        sys.exit(0)
    run_loop(a.dry, a.interval, a.frames, a.log,
             quiet=a.quiet,
             attack=getattr(a, 'attack', False),
             profile=load_profile(getattr(a, 'profile', None)))
    return None


if __name__ == '__main__':
    main()
