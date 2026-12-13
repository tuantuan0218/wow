# -*- coding: utf-8 -*-
"""fa_pix.py — FA 色块像素采样（视觉通道：FA native 计时 → 色块 → 截图取色）。

用法:
    python -X utf8 tools/fa_pix.py --find            # 自动定位高饱和纯色方块（改完配置后跑一次）
    python -X utf8 tools/fa_pix.py --watch [秒]      # 按已定位坐标跟拍（默认 30s）
    python -X utf8 tools/fa_pix.py --at 860,400      # 单点采样（x,y 窗口内坐标）

档位判读（按你配置的颜色曲线约定）:
    绿=在位剩余长, 黄=剩余中, 红=剩余短, 黑/暗=不在位,
    白/其他=未知（可能采到图标纹理, 挪采样点）

依赖: 截图走 PrintWindow（shot_wow.py 同款，兼容 DXGI）。
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).parent))

import ctypes
import ctypes.wintypes as wt

u32 = ctypes.WinDLL("user32")
k32 = ctypes.WinDLL("kernel32")
gdi = ctypes.WinDLL("gdi32")

STATE_FILE = Path(__file__).parent / "fa_pix_boxes.json"
SAT_MIN = 60        # 自动定位: 饱和度下限
BLOCK_MIN = 14      # 自动定位: 最小方块边长(px)
GRID = 20           # 定位扫描步长(px)
NEAR = 26           # 同一方块的合并半径


def find_wow_window():
    pids = wt.DWORD * 4096
    arr = pids()
    need = wt.DWORD(0)
    psapi = ctypes.WinDLL("psapi")
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    for i in range(need.value // 4):
        pid = arr[i]
        if not pid:
            continue
        h = k32.OpenProcess(0x1000, False, pid)
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            ln = wt.DWORD(260)
            if k32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf,
                                              ctypes.byref(ln)) \
               and buf.value.lower().endswith("\\wow.exe"):
                hwnds = []
                @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
                def cb(h, lp):
                    p = wt.DWORD(0)
                    u32.GetWindowThreadProcessId(h, ctypes.byref(p))
                    if p.value == pid and u32.IsWindowVisible(h):
                        r = wt.RECT()
                        u32.GetWindowRect(h, ctypes.byref(r))
                        hwnds.append((h, r.right - r.left, r.bottom - r.top, r))
                    return True
                u32.EnumWindows(cb, 0)
                if hwnds:
                    return max(hwnds, key=lambda x: x[1] * x[2])
        finally:
            k32.CloseHandle(h)
    return None


def shot(hwnd, w, h):
    hdc_win = u32.GetWindowDC(hwnd)
    hdc_mem = gdi.CreateCompatibleDC(hdc_win)
    bmp = gdi.CreateCompatibleBitmap(hdc_win, w, h)
    gdi.SelectObject(hdc_mem, bmp)
    PW_RENDERFULLCONTENT = 0x2
    ok = u32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT)
    if not ok:
        gdi.BitBlt(hdc_mem, 0, 0, w, h, hdc_win, 0, 0, 0x00CC0020)
    # 取整幅像素
    class BMI(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG),
                    ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                    ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                    ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                    ("biClrImportant", wt.DWORD)]
    bmi = BMI()
    bmi.biSize = ctypes.sizeof(BMI)
    bmi.biWidth = w
    bmi.biHeight = -h          # top-down
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0      # BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi.GetDIBits(hdc_mem, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    gdi.DeleteObject(bmp)
    gdi.DeleteDC(hdc_mem)
    u32.ReleaseDC(hwnd, hdc_win)
    return buf.raw  # BGRA


def pix(img, w, x, y):
    o = (y * w + x) * 4
    b, g, r = img[o], img[o + 1], img[o + 2]
    return r, g, b


def sat(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    return mx - mn, mx


def classify(r, g, b):
    s, v = sat(r, g, b)
    if s < 30:
        return "暗" if v < 90 else ("白" if v > 180 else "灰")
    if g > 120 and g > r + 30 and g > b + 30:
        return "绿"
    if r > 120 and r > g + 30 and r > b + 30:
        return "红"
    if r > 120 and g > 100 and b < 100:
        return "黄"
    if b > 120 and b > r + 30 and b > g + 30:
        return "蓝"
    return f"#{r:02x}{g:02x}{b:02x}"


def find_blocks(img, w, h):
    """扫描高饱和方块: 对每个网格点看十字方向的饱和一致性, 聚合成块。"""
    cand = []
    for y in range(0, h - BLOCK_MIN, GRID):
        for x in range(0, w - BLOCK_MIN, GRID):
            r0, g0, b0 = pix(img, w, x, y)
            s0, _ = sat(r0, g0, b0)
            if s0 < SAT_MIN:
                continue
            # 十字采样一致性
            ok = True
            for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8), (8, 8)):
                r1, g1, b1 = pix(img, w, x + dx, y + dy)
                if abs(r1 - r0) > 40 or abs(g1 - g0) > 40 or abs(b1 - b0) > 40:
                    ok = False
                    break
            if ok:
                cand.append((x, y, r0, g0, b0))
    # 聚合
    blocks = []
    for x, y, r, g, b in cand:
        for blk in blocks:
            if abs(blk["x"] - x) <= NEAR and abs(blk["y"] - y) <= NEAR:
                blk["n"] += 1
                break
        else:
            blocks.append({"x": x, "y": y, "rgb": (r, g, b), "n": 1})
    # 粗测边长（右向同色延伸）
    for blk in blocks:
        x, y = blk["x"], blk["y"]
        r0, g0, b0 = blk["rgb"]
        e = 0
        while x + e < w - 1 and e < 200:
            r1, g1, b1 = pix(img, w, x + e, y)
            if abs(r1 - r0) > 40 or abs(g1 - g0) > 40 or abs(b1 - b0) > 40:
                break
            e += 1
        blk["edge"] = e
    return [b for b in blocks if b["n"] >= 2 and b["edge"] >= BLOCK_MIN]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--find", action="store_true")
    ap.add_argument("--watch", nargs="?", type=float, const=30.0, default=None)
    ap.add_argument("--at", help="x,y 单点采样")
    args = ap.parse_args()

    win = find_wow_window()
    if not win:
        print("[fa_pix] 无 Wow 窗口")
        return 2
    hwnd, w, h, _ = win
    print(f"[fa_pix] hwnd={hwnd:#x} {w}x{h}")

    if args.find:
        img = shot(hwnd, w, h)
        blocks = find_blocks(img, w, h)
        blocks.sort(key=lambda b: (b["y"], b["x"]))
        boxes = [{"cx": b["x"] + b["edge"] // 2, "cy": b["y"] + 8,
                  "edge": b["edge"], "rgb": list(b["rgb"]),
                  "cls": classify(*b["rgb"])} for b in blocks]
        STATE_FILE.write_text(json.dumps(boxes, ensure_ascii=False, indent=1),
                              encoding="utf-8")
        for i, b in enumerate(boxes):
            print(f"  #{i} 中心=({b['cx']},{b['cy']}) 边≈{b['edge']}px "
                  f"rgb={tuple(b['rgb'])} → {b['cls']}")
        print(f"[fa_pix] 已存 {STATE_FILE}（{len(boxes)} 块）；"
              f"跟拍: python tools/fa_pix.py --watch")
        return 0

    if args.at:
        x, y = (int(v) for v in args.at.split(","))
        img = shot(hwnd, w, h)
        for dy in range(-4, 5, 2):
            row = []
            for dx in range(-4, 5, 2):
                r, g, b = pix(img, w, x + dx, y + dy)
                row.append(classify(r, g, b))
            print(" ".join(f"{c:>4}" for c in row))
        r, g, b = pix(img, w, x, y)
        print(f"center rgb=({r},{g},{b}) → {classify(r, g, b)}")
        return 0

    if args.watch is not None:
        if not STATE_FILE.exists():
            print("[fa_pix] 先跑 --find 定位色块")
            return 2
        boxes = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        t0 = time.time()
        while True:
            img = shot(hwnd, w, h)
            cells = []
            for b in boxes:
                r, g, bl = pix(img, w, b["cx"], b["cy"])
                cells.append(f"{classify(r, g, bl)}({r},{g},{bl})")
            print(f"[{time.strftime('%H:%M:%S')}] " + " | ".join(cells))
            if time.time() - t0 >= args.watch:
                break
            time.sleep(1.0)
        return 0

    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
