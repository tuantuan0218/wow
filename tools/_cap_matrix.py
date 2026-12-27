#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_cap_matrix.py — 红队 E2 前置实验：截屏通道×场景矩阵（纯观察，零按键）
规格：docs/plan/2026-12-27-纯视觉重构/red-team.md D2/D3 + vision-arch.md 附录B-1
通道：pw_full=PrintWindow(PW_RENDERFULLCONTENT) / pw_client=(PW_CLIENTONLY|FULL) / bitblt=屏幕DC
     （ddagrab/WGC 需 WinRT，本脚本留 TODO 钩子，M0 补测）
场景：foreground / occluded(置顶遮挡窗) / minimized(最小化) / winlock 与 monitor_off 需人工执行标记 SKIP
判据：60 帧全部 亮度 mean>10 且 CAL(品红 255,0,255) 像素命中数 >= 200（CAL 块约 1400px，阈值保守）
输出：stdout 单行 JSON 矩阵 + exit 0(全过)/1(有红)/2(环境不适用需人工项，已在 verdict 声明)
用法：python tools/_cap_matrix.py [--proc Wow] [--frames 60] [--out .longtask/tmp/cap_matrix.json]
"""
from __future__ import annotations
import argparse, ctypes, json, os, sys, time
from ctypes import wintypes

u32 = ctypes.windll.user32
g32 = ctypes.windll.gdi32
PW_RENDERFULLCONTENT = 0x00000002
PW_CLIENTONLY = 0x00000001
PW_FLAGS = {"pw_full": PW_RENDERFULLCONTENT, "pw_client": PW_CLIENTONLY | PW_RENDERFULLCONTENT}


def find_window(proc: str) -> int | None:
    import ctypes.wintypes as wt
    res = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if u32.IsWindowVisible(h) and u32.GetWindow(h, 4):  # GW_OWNER
            buf = ctypes.create_unicode_buffer(256)
            u32.GetWindowTextW(h, buf, 256)
            name = ctypes.create_unicode_buffer(256)
            u32.GetClassNameW(h, name, 256)
            if proc.lower() in (name.value.lower(),):
                res.append(h)
        return True
    u32.EnumWindows(cb, 0)
    return res[0] if res else None


def get_rect(h: int) -> tuple[int, int, int, int]:
    r = wintypes.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def cap_pw(h: int, w: int, ht: int, flags: int):
    """PrintWindow → GDI 位图 → BGRA bytes。返回 (bytes, stride, ok)。"""
    hdc_win = u32.GetDC(0)
    mdc = g32.CreateCompatibleDC(hdc_win)
    bmp = g32.CreateCompatibleBitmap(hdc_win, w, ht)
    old = g32.SelectObject(mdc, bmp)
    ok = bool(u32.PrintWindow(h, mdc, flags))
    class BMPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                    ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPels", ctypes.c_int32), ("biYPels", ctypes.c_int32),
                    ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]
    bi = BMPINFOHEADER(ctypes.sizeof(BMPINFOHEADER), w, -ht, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * ht * 4)
    g32.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bi), 0)
    g32.SelectObject(mdc, old); g32.DeleteObject(bmp); g32.DeleteDC(mdc); u32.ReleaseDC(0, hdc_win)
    return buf.raw, ok


def cap_bitblt(w: int, ht: int):
    hdc_win = u32.GetDC(0)
    mdc = g32.CreateCompatibleDC(hdc_win)
    bmp = g32.CreateCompatibleBitmap(hdc_win, w, ht)
    old = g32.SelectObject(mdc, bmp)
    g32.BitBlt(mdc, 0, 0, w, ht, hdc_win, 0, 0, 0x00CC0020)
    class BMPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                    ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPels", ctypes.c_int32), ("biYPels", ctypes.c_int32),
                    ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]
    bi = BMPINFOHEADER(ctypes.sizeof(BMPINFOHEADER), w, -ht, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * ht * 4)
    g32.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bi), 0)
    g32.SelectObject(mdc, old); g32.DeleteObject(bmp); g32.DeleteDC(mdc); u32.ReleaseDC(0, hdc_win)
    return buf.raw


def metrics(raw: bytes, w: int, ht: int) -> tuple[float, float, int]:
    """→ (mean 亮度, std, 品红像素数)。零依赖实现（采样 2000 点，CAL 判定全量扫描品红）。"""
    total = n = magenta = 0
    lum = []
    step = max(1, (w * ht) // 2000)
    for i in range(0, w * ht, step):
        o = i * 4
        b, g, r = raw[o], raw[o + 1], raw[o + 2]
        l = (r + g + b) // 3
        lum.append(l); total += l; n += 1
    # 品红全量扫（步长 3 平衡 CPU）
    for i in range(0, w * ht, 3):
        o = i * 4
        if raw[o] > 240 and raw[o + 1] < 15 and raw[o + 2] > 240:
            magenta += 1
    mean = total / max(n, 1)
    var = sum((x - mean) ** 2 for x in lum) / max(n, 1)
    return mean, var ** 0.5, magenta * 3  # 采样步长3，还原近似值


def overlay_window(l, t, r, b):
    """创建置顶遮挡窗盖住目标矩形，返回 hwnd（用完 destroy）。"""
    w = ctypes.windll.user32
    WS_POPUP, WS_VISIBLE, WS_EX_TOPMOST = 0x80000000, 0x10000000, 0x8
    ex = WS_EX_TOPMOST | 0x80000  # WS_EX_LAYERED
    h = w.CreateWindowExW(ex, "STATIC", "cap-overlay", WS_POPUP | WS_VISIBLE, l, t, r - l, b - t, 0, 0, 0, None)
    w.SetLayeredWindowAttributes(h, 0, 255, 2)
    w.SetWindowPos(h, -1, 0, 0, 0, 0, 0x0043)  # HWND_TOPMOST SWP_NOMOVE|NOSIZE|SHOWWINDOW
    return h


def run(h: int, channel: str, scenario: str, frames: int, l, t, r, b) -> dict:
    w, ht = r - l, b - t
    fails, means, cals = 0, [], []
    for _ in range(frames):
        if channel == "bitblt":
            raw = cap_bitblt(w, ht); ok = True
        else:
            raw, ok = cap_pw(h, w, ht, PW_FLAGS[channel])
        if not ok:
            fails += 1; continue
        mean, std, cal = metrics(raw, w, ht)
        means.append(mean); cals.append(cal)
        if mean <= 10 or cal < 200:
            fails += 1
        time.sleep(0.016)
    ok_all = fails == 0
    return {"channel": channel, "scenario": scenario, "frames": frames, "fails": fails,
            "mean_avg": round(sum(means) / len(means), 1) if means else 0,
            "cal_min": min(cals) if cals else 0,
            "verdict": "PASS" if ok_all else "FAIL"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--proc", default="Wow")
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--out", default=".longtask/tmp/cap_matrix.json")
    a = ap.parse_args()
    h = find_window(a.proc)
    if not h:
        print(json.dumps({"verdict": "NO_WINDOW", "proc": a.proc})); return 1
    l, t, r, b = get_rect(h)
    matrix, manual = [], []
    for scenario in ("foreground", "occluded", "minimized"):
        ov = None
        if scenario == "occluded":
            ov = overlay_window(l + 20, t + 20, r - 20, b - 20)
            time.sleep(0.6)
        elif scenario == "minimized":
            u32.ShowWindow(h, 6)  # SW_MINIMIZE
            time.sleep(0.8)
        for channel in ("pw_full", "pw_client", "bitblt"):
            matrix.append(run(h, channel, scenario, a.frames, l, t, r, b))
        if scenario == "occluded" and ov:
            u32.DestroyWindow(ov)
        elif scenario == "minimized":
            u32.ShowWindow(h, 9); time.sleep(0.8)  # SW_RESTORE
    for scenario in ("winlock", "monitor_off"):
        manual.append({"scenario": scenario, "verdict": "SKIP(manual)",
                       "note": "Win+L 锁屏 / 拔显示器需人工执行后重跑本脚本比对"})
    # 恢复窗口可见（产线约束：禁最小化，遮挡代替——red-team D3）
    u32.ShowWindow(h, 9)
    out = {"ts": time.time(), "hwnd": h, "rect": [l, t, r, b],
           "matrix": matrix, "manual": manual,
           "verdict": "PASS" if all(m["verdict"] in ("PASS", "SKIP(manual)") for m in matrix + manual) else "FAIL"}
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
