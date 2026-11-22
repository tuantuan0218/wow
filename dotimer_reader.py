# -*- coding: utf-8 -*-
"""dotimer_reader —— 读 DoTimer Forever 渲染条（别人造好的轮子）。

服务端战斗中一切 aura API 均为机密（勿再尝试 C_UnitAuras），像素不可封锁。
显示层改用现成插件 DoTimer Forever（v0.9.4，Interface 16001，已装入 AddOns），
本模块只做一件事：从 grab_full() 的 BGR 整窗帧里读出它的 DoT 计时条。

──── 源码结论（tmp_ref/dtsrc，2026-11-16 分析）────
* 帧结构：锚点 DoTimerForeverAnchor（默认屏幕 CENTER, 0,0，180x24 半透明黑底）。
  每个有 DoT 的目标一个块，块按"施法先后"从锚点下方往下排（growUp=false），
  首块顶部距锚点顶 28px，块间距 4px。
* 块内（默认设置，scale=1，bars 模式）自上而下：
    名字行 15px（当前目标名两侧有红 ">>" "<<"，|cffff2020 → RGB(255,32,32)）
    血量线 3px（绿 0.25,0.85,0.25）
    伤害线 3px（粉 0.85,0.35,1.00）
    headerOffset=25 后开始 DoT 条
* 每条 DoT 条：宽 barLength=140 × 高 barHeight=14，行高 16（条高+2）；
  条左 3px 处是 14x14 法术图标（图标列占块左 18px）；条右端内侧是白色
  倒计时文字；剩余时间 = StatusBar 填充长度（SetValue(remaining)），
  另有淡黄 tick 竖线把条按 tick 数等分（可做时长佐证，不作为主判据）。
* 条内法术排序（每块内）：诅咒 → DoT（按名字字母序）→ 引导。
  牧师 DoT 字母序：Devouring Plague < Shadow Word: Pain < Vampiric Touch
  < Void Plague（全部在场时痛是第 2 条）。
* 配色：所有 DoT 条共用 dotColor RGB(148,130,201)（BGR 201,130,148），
  没有痛条专属颜色。临期（最后 1 个 tick 窗口，痛=3s）整条变
  warningColor RGB(255,89,51) 且透明度 0.55~1.0 脉动 —— 像素上表现为
  主色漂移，fill_ratio 仍有效。
* 图标模式（displayMode="icons"）没有条，本模块只支持默认 bars 模式；
  用户若改过 barLength/barHeight/scale/锚点，用 --calibrate 重新标定即可。

──── 痛条判据（pain_on_target 的依据）────
所有 DoT 条同色，位置随块内其他法术增减漂移，"最上条"不可靠。
最稳判据优先级：
  1. PAIN_ICON_SIG 已标定：比对每条条左侧 14x14 图标区的主色签名
     （痛图标 Spell_Shadow_ShadowWordPain：深紫底白面，与噬灵瘟疫/
     吸血鬼之触的图标主色差异明显）；
  2. 未标定且区域内只有 1 条条：必是痛（本循环对单目标通常只挂痛）；
  3. 其余情况返回 None（无法判定，不猜）。

用法：
  python dotimer_reader.py --calibrate x0 y0 x1 y1   # 抓帧存 _dtf_calib.png 并打印行聚类预览
  from dotimer_reader import read_dtf_bars, pain_on_target
"""

import sys
import cv2
import numpy as np

# ───────────────────────── 配置区 ─────────────────────────
# DoTimer 框架在 grab_full() 整窗帧里的 (x0, y0, x1, y1)，用户标定后填。
# None 时 read_dtf_bars / pain_on_target 直接返回 None。
DTF_FRAME_RECT = None

# DoT 条主色阈值（dotColor RGB 148,130,201 → BGR；临期变 BGR 51,89,255 也认）。
BAR_BGR = (201, 130, 148)      # 紫条（BGR）
BAR_TOL = 45                   # 每通道容差（纹理调制+伽马，宁宽勿漏）
WARN_BGR = (51, 89, 255)       # 临期橙红条（BGR）
WARN_TOL = 55

# 条几何（源码默认值，标定校验用）
BAR_MIN_RUN = 60               # 一行内连续条色像素 ≥ 此值才算条（条宽 140）
ROW_GAP = 1                    # 行聚类允许的连续空行数：真实条间距恰 2 空行，>1 才会切开两条
ICON_PAD = 4                   # 图标区再往左的留白
PAIN_ICON_SIG = None           # 痛图标 14x14 区 BGR 均值，标定后填，如 (60,20,80)
ICON_SIG_TOL = 40
# ──────────────────────────────────────────────────────────


def _bar_mask(crop: np.ndarray) -> np.ndarray:
    """条色像素掩码（紫条或临期橙红条），任何异常返回全 False。"""
    try:
        b, g, r = crop[:, :, 0].astype(np.int16), crop[:, :, 1].astype(np.int16), crop[:, :, 2].astype(np.int16)
        purple = (abs(b - BAR_BGR[0]) <= BAR_TOL) & (abs(g - BAR_BGR[1]) <= BAR_TOL) & (abs(r - BAR_BGR[2]) <= BAR_TOL)
        warn = (abs(b - WARN_BGR[0]) <= WARN_TOL) & (abs(g - WARN_BGR[1]) <= WARN_TOL) & (abs(r - WARN_BGR[2]) <= WARN_TOL)
        return purple | warn
    except Exception:
        return np.zeros(crop.shape[:2], dtype=bool)


def _rows_clusters(mask: np.ndarray):
    """按行聚类：返回 [(y0, y1), ...]，条所在行段。"""
    rows = mask.sum(axis=1) >= BAR_MIN_RUN // 2
    out, start = [], None
    gap = 0
    for y, on in enumerate(rows):
        if on:
            if start is None:
                start = y
            gap = 0
        elif start is not None:
            gap += 1
            if gap > ROW_GAP:
                out.append((start, y - gap + 1))
                start, gap = None, 0
    if start is not None:
        out.append((start, len(rows)))
    return out


def read_dtf_bars(img_bgr, frame_rect=None):
    """在给定矩形内按行聚类找 DoTimer 的横向长条。

    返回 list[dict]，每条：{y_center, x0, x1, fill_ratio, color_bgr, warn}；
    找不到/异常/未标定返回 None，不抛。img_bgr 为 grab_full() 的整窗 BGR。
    """
    try:
        rect = frame_rect if frame_rect is not None else DTF_FRAME_RECT
        if img_bgr is None or rect is None:
            return None
        x0, y0, x1, y1 = [int(v) for v in rect]
        crop = img_bgr[y0:y1, x0:x1]
        if crop.size == 0:
            return None
        mask = _bar_mask(crop)
        bars = []
        for ry0, ry1 in _rows_clusters(mask):
            band = mask[ry0:ry1]
            cols = band.sum(axis=0) > 0
            xs = np.where(cols)[0]
            if len(xs) == 0:
                continue
            # 只保留最长连续段（倒计时文字同色像素会零星出现，用长段过滤）
            runs, s = [], xs[0]
            for i in range(1, len(xs)):
                if xs[i] != xs[i - 1] + 1:
                    runs.append((s, xs[i - 1]))
                    s = xs[i]
            runs.append((s, xs[-1]))
            rx0, rx1 = max(runs, key=lambda r: r[1] - r[0])
            if rx1 - rx0 < BAR_MIN_RUN:
                continue
            seg = crop[ry0:ry1, rx0:rx1 + 1]
            pix = seg[mask[ry0:ry1, rx0:rx1 + 1]]
            if len(pix) == 0:
                continue
            mean = pix.mean(axis=0)
            is_warn = abs(mean[0] - WARN_BGR[0]) < abs(mean[0] - BAR_BGR[0])
            bars.append({
                "y_center": y0 + (ry0 + ry1) / 2.0,
                "x0": x0 + rx0,
                "x1": x0 + rx1 + 1,
                "fill_ratio": round((rx1 - rx0 + 1) / 140.0, 3),  # 条满宽=140（默认 barLength）
                "color_bgr": tuple(int(round(c)) for c in mean),
                "warn": bool(is_warn),
            })
        return bars or None
    except Exception:
        return None

def _icon_region_mean(img_bgr, bar):
    """取条左侧图标区（条左 3px、宽高=条高 14 的方块）BGR 均值。"""
    try:
        h = 14
        ix1 = int(bar["x0"]) - 3
        ix0 = ix1 - h
        iy0 = int(bar["y_center"]) - h // 2
        return img_bgr[iy0:iy0 + h, ix0:ix1].reshape(-1, 3).mean(axis=0)
    except Exception:
        return None


def pain_on_target(img_bgr, frame_rect=None):
    """痛（Shadow Word: Pain，589 系）条是否在画面上。

    True/False/None（无法判定或异常）。判据见模块头注释：
    优先图标签名比对，未标定时退化为"区域内只有一条条"规则。
    """
    try:
        bars = read_dtf_bars(img_bgr, frame_rect)
        if not bars:
            return False if bars is not None else None
        if PAIN_ICON_SIG is not None:
            for bar in bars:
                m = _icon_region_mean(img_bgr, bar)
                if m is not None and all(abs(m[i] - PAIN_ICON_SIG[i]) <= ICON_SIG_TOL for i in range(3)):
                    return True
            return False
        if len(bars) == 1:
            return True   # 单条：本循环当前目标通常只挂痛，见模块头判据 2
        return None
    except Exception:
        return None


# ───────────────────────── 校准模式 ─────────────────────────
def _grab_bgr():
    """整窗抓帧（BGR）。原用 pixelbridge.grab_full()，该函数随死代码清理
    删除（commit ab92732），本地实现同款（mss 抓 WoW 窗口，找不到退主屏）。"""
    import mss
    from PIL import Image
    import pixelbridge
    with mss.mss() as s:
        rect = pixelbridge.wow_window_rect()
        mon = ({'left': rect[0], 'top': rect[1],
                'width': rect[2] - rect[0], 'height': rect[3] - rect[1]}
               if rect else s.monitors[1])
        shot = s.grab(mon)
        return np.asarray(Image.frombytes('RGB', shot.size, shot.rgb))[:, :, ::-1]


def _calibrate(x0, y0, x1, y1):
    import pixelbridge
    img = _grab_bgr()
    if img is None:
        print("_grab_bgr() 失败：WoW 窗口不在？")
        return 1
    crop = img[y0:y1, x0:x1]
    if crop.size == 0:
        print(f"空矩形 {x0},{y0},{x1},{y1}（帧尺寸 {img.shape[1]}x{img.shape[0]}）")
        return 1
    cv2.imwrite("_dtf_calib.png", crop)
    print(f"已存 _dtf_calib.png（{x1 - x0}x{y1 - y0}，帧 {img.shape[1]}x{img.shape[0]}）")
    mask = _bar_mask(crop)
    clusters = _rows_clusters(mask)
    print(f"行聚类：{len(clusters)} 组")
    for i, (ry0, ry1) in enumerate(clusters):
        band = mask[ry0:ry1]
        cols = np.where(band.sum(axis=0) > 0)[0]
        if len(cols) == 0:
            continue
        run_x0, run_x1 = int(cols[0]), int(cols[-1])
        pix = crop[ry0:ry1, run_x0:run_x1 + 1][band[:, run_x0:run_x1 + 1]]
        mean = pix.mean(axis=0) if len(pix) else None
        fill = (run_x1 - run_x0 + 1) / 140.0
        icon = None
        if run_x0 >= 17:
            icon = crop[(ry0 + ry1) // 2 - 7:(ry0 + ry1) // 2 + 7, run_x0 - 17:run_x0 - 3]
            icon = icon.reshape(-1, 3).mean(axis=0) if icon.size else None
        print(f"  条{i}: y[{y0 + ry0},{y0 + ry1}) x[{x0 + run_x0},{x0 + run_x1 + 1}) "
              f"fill={fill:.2f} BGR均值={tuple(int(round(c)) for c in mean) if mean is not None else '-'} "
              f"左侧图标区BGR均值={tuple(int(round(c)) for c in icon) if icon is not None else '(条太靠左,无图标区)'}")
    if not clusters:
        print("  未发现条色行：确认 DoTimer 在 bars 模式、矩形框住了条，或调大 BAR_TOL。")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--calibrate":
        if len(sys.argv) != 6:
            print("用法: python dotimer_reader.py --calibrate x0 y0 x1 y1")
            sys.exit(2)
        sys.exit(_calibrate(*[int(v) for v in sys.argv[2:6]]))
    print("用法: python dotimer_reader.py --calibrate x0 y0 x1 y1")
    sys.exit(2)
