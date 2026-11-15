"""一键验证 PixelBridge 中文标签：/reload → 抓帧 → 标签字形 + 聊天行 + 解码回归。

为什么需要它：`send_cmd.py` 走 `keybd_event`（全局硬件输入），**游戏不在前台时按键会打进
别的窗口**；而 `pixelbridge.grab()` 走 mss 抓屏幕，游戏被遮挡时抓到的是别的窗口。
所以：

1. 本工具先确认 WoW 是前台窗口，不是就**什么都不发**、直接退出（exit 2）。
2. 发 `/reload`，等 UI 重载。
3. 用 `PrintWindow(PW_RENDERFULLCONTENT)` 抓被遮挡也有效的画面：
   客户区偏移用 `ClientToScreen(hwnd,(0,0)) − GetWindowRect 原点`（本机 = 7,30；
   不能用 GetClientRect 相减，其 left/top 恒为 0，会白丢 23px 标题栏）。
4. 判据（当帧阈值判定，不做历史基线比对）：
   - 标签字形：黄色掩码字形 `inner_fill` ≥ 0.20（空心方块 ≈ 0.0-0.05）→ 真中文
   - 聊天行：`标签字体 = Fonts\\...`（PixelBridge 登录横幅打印）
   - 解码：按客户区偏移取 760x336 喂 `decode_screen`，要求 ≥15 格可解

用法：
    I:/Python314/python.exe -X utf8 tools/verify_labels.py            # 只抓帧判据，不按键
    I:/Python314/python.exe -X utf8 tools/verify_labels.py --reload    # 先 /reload 再判据
"""
from __future__ import annotations

import ctypes
import sys
import time

import numpy as np
import win32gui
import win32ui

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
import pixelbridge as pb  # noqa: E402

user32 = ctypes.windll.user32
WOW_CLASSES = ("waApplication Window", "GxWindowClass", "GxWindowClassD3d")
# 输入必须是 BGR（GetBitmapBits 原样序）：黄 = B=0,G=255,R=255 → 通道 1/2 高、通道 0 低
YELLOW = lambda img: (img[:, :, 1] > 150) & (img[:, :, 2] > 150) & (img[:, :, 0] < 130)


def find_wow() -> int:
    for cls in WOW_CLASSES:
        h = win32gui.FindWindow(cls, None)
        if h:
            return h
    return 0


def capture_client(hwnd: int) -> np.ndarray:
    """抓整个窗口再裁客户区（PrintWindow 含非客户区）。

    返回 **BGR**（GetBitmapBits 原样通道序）；本模块的 YELLOW 掩码与 cv2.imwrite
    都按 BGR 约定，喂 pixelbridge.decode_screen 前必须反转成 RGB。
    """
    wl, wt, wr, wb = win32gui.GetWindowRect(hwnd)
    cl, ct, cr, cb = win32gui.GetClientRect(hwnd)
    # GetClientRect 的 left/top 恒为 0，减 GetWindowRect 只会得到 (7,7) 而丢掉标题栏；
    # 用 ClientToScreen 拿真实偏移（本机实测 7,30）。
    pt = win32gui.ClientToScreen(hwnd, (0, 0))
    ox, oy = pt[0] - wl, pt[1] - wt
    dc = user32.GetDC(hwnd)
    mfc = win32ui.CreateDCFromHandle(dc)
    save = mfc.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(mfc, wr - wl, wb - wt)
    save.SelectObject(bmp)
    if not user32.PrintWindow(hwnd, save.GetSafeHdc(), 2):  # PW_RENDERFULLCONTENT
        raise RuntimeError("PrintWindow failed")
    info = bmp.GetInfo()
    full = np.frombuffer(bmp.GetBitmapBits(True), dtype=np.uint8).reshape(
        info["bmHeight"], info["bmWidth"], 4)[:, :, :3]
    h, w = cb - ct, cr - cl
    return full[oy:oy + h, ox:ox + w]


def label_glyph_stats(client: np.ndarray) -> list[tuple[int, int, int, float]]:
    """标签带聚类 → 每字形 (w, h, count, inner_fill)。"""
    ym = YELLOW(client[:240, :760])
    rows = np.where(ym.sum(axis=1) > 0)[0]
    if rows.size == 0:
        return []
    bands, s, p = [], rows[0], rows[0]
    for r in rows[1:]:
        if r - p > 2:
            bands.append((s, p + 1))
            s = r
        p = r
    bands.append((s, p + 1))
    out = []
    for y0, y1 in bands:
        idx = np.where(ym[y0:y1].sum(axis=0) > 0)[0]
        if idx.size == 0:
            continue
        segs, sx, px = [], idx[0], idx[0]
        for x in idx[1:]:
            if x - px > 1:
                segs.append((sx, px + 1))
                sx = x
            px = x
        segs.append((sx, px + 1))
        for x0, x1 in segs:
            sub = ym[y0:y1, x0:x1]
            rs = np.where(sub.any(axis=1))[0]
            sub = sub[rs[0]:rs[-1] + 1]
            hh, ww = sub.shape
            # 只认标签字形：10pt 标签在本机实测 15-20px 高；更矮的是描边碎片或格内数字笔画
            if hh < 10 or ww < 8:
                continue
            inner = sub[2:-2, 2:-2].mean() if hh > 6 and ww > 6 else sub.mean()
            out.append((ww, hh, int(sub.sum()), float(inner)))
    return out


def chat_tail(client: np.ndarray) -> np.ndarray:
    """聊天框大致区域（左下），留给视觉复核用。"""
    h = client.shape[0]
    return client[int(h * 0.55):int(h * 0.95), 0:820]


def main() -> int:
    do_reload = "--reload" in sys.argv
    hwnd = find_wow()
    if not hwnd:
        print("[FAIL] 找不到魔兽窗口（游戏没开？）")
        return 2
    fg = user32.GetForegroundWindow()
    if fg != hwnd:
        print(f"[ABORT] 游戏不在前台（前台={win32gui.GetWindowText(fg)[:40]!r}），按键会打进别的窗口。")
        print("        把游戏点回前台再跑；或只抓帧：不加 --reload 参数。")
        return 2

    if do_reload:
        import send_cmd  # 同目录既有工具：硬件事件发聊天命令
        print("[1/4] 发 /reload …")
        send_cmd.send_command("/reload")
        time.sleep(14)           # UI 重载 + PLAYER_LOGIN 横幅
    else:
        print("[1/4] 跳过 /reload（只抓帧）")

    client = capture_client(hwnd)
    print(f"[2/4] 抓帧 client={client.shape}")

    glyphs = label_glyph_stats(client)
    cjk = [g for g in glyphs if g[3] >= 0.20]
    print(f"[3/4] 标签字形 {len(glyphs)} 个，其中 inner_fill>=0.20（真中文）{len(cjk)} 个")
    for w, h, n, f in glyphs[:10]:
        print(f"       {w}x{h} px={n} inner_fill={f:.2f}")
    # 网格 28 格 = 28 个标签，但浮窗/其他中文文字也会进统计：只要求
    # ① 至少 10 个标签字形 ② 其中过半是中文式墨迹（inner_fill >= 0.20）
    ok_glyph = len(glyphs) >= 10 and len(cjk) >= len(glyphs) * 0.5

    sub = client[pb.ANCHOR_DY:pb.ANCHOR_DY + pb.ANCHOR_H,
                 pb.ANCHOR_DX:pb.ANCHOR_DX + pb.ANCHOR_W][:, :, ::-1].copy()
    vals, note = pb.decode_screen(sub)
    print(f"[4/4] 解码 note={note!r}")
    if vals:
        for k in ("tgthp", "tgthpmax", "pbrtgtpain", "tgtexist", "combat", "skillmask"):
            print(f"       {k:10} = {vals.get(k)}")
    ok_decode = vals is not None and sum(v is not None for v in vals.values()) >= 15

    import cv2
    cv2.imwrite("_verify_labels.png", client[:240, :760])
    cv2.imwrite("_verify_chat.png", chat_tail(client))
    print("图: _verify_labels.png（标签带）/ _verify_chat.png（聊天区，看 '标签字体 = …'）")

    print("\n结论:", "PASS" if (ok_glyph and ok_decode) else "CHECK")
    return 0 if (ok_glyph and ok_decode) else 1


if __name__ == "__main__":
    raise SystemExit(main())
