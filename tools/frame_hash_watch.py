# -*- coding: utf-8 -*-
"""frame_hash_watch.py — 本地帧哈希校验器（skydive 感知半边，压 M4 每步延迟的最大杠杆）。

背景（.longtask/skydive_recon_20261216.md 定案）：借 Mars 架构，本地化实现其 `hash`
帧校验器，替换「每步等模型看一眼」的循环（动作校验/脱困检测适用，M4 前台制同样适用）。

机制（零游戏依赖，不读进程内存，只看屏幕）：
  找 Wow.exe 可见主窗 → BitBlt 截帧 → 缩 9x8 灰度做 dHash（64bit）+ 全帧统计
  （mean/std 判黑帧，diff 判画面动没动）→ 与上一帧汉明距对照，产出：
    CHANGED  画面有实质变化（动作生效的直接证据，可短轮询尽早返回）
    FROZEN   连续 N 次采样画面纹丝不动（卡死/渲染停摆）
    BLACK    全帧均值低于黑帧阈（黑屏守卫，防误判 CHANGED=闪烁）

用法：
    python tools/frame_hash_watch.py --once [--pid P] [--samples N] [--interval S]
        [--save PATH] [--json PATH] [--focus] [--threshold T]
    python tools/frame_hash_watch.py --watch [--interval S] [--frozen-limit N]
        [--duration S] [--jsonl PATH]
    python tools/frame_hash_watch.py --selftest   # 合成图自检，零游戏依赖，exit 0
日志：--watch 落 .longtask/tmp/frame_hash_watch_YYYYmmdd-HHMMSS.jsonl
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import datetime
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
REPO = HERE.parent
LOGDIR = REPO / ".longtask" / "tmp"

# ---- 判据阈值（2026-12-19 初始档，selftest 校验函数、实弹后再标定）----
DIFF_BITS_LIMIT = 6        # 汉明距 > 此值 = 画面有实质变化（dHash 64bit，噪声通常 ≤2）
BLACK_MEAN_LIMIT = 8.0     # 全帧灰度均值 < 此值 = 黑帧（0-255 档）
FROZEN_SAMPLES = 12        # 连续 N 次采样汉明距=0 → FROZEN（--interval 0.5s 即 6s）

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ────────────────────────── 截屏（配方同 _shot.py，不置前默认） ──────────────────────────

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG),
                ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD),
                ('biClrImportant', wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [('bmiHeader', BITMAPINFOHEADER), ('bmiColors', wt.DWORD * 3)]


_u32 = ctypes.WinDLL('user32')
_g32 = ctypes.WinDLL('gdi32')


def find_wow_window(pid: int | None = None):
    """返回 (hwnd, w, h, rect)。给 pid 用 pid 精确匹配，否则取可见窗最大的 Wow.exe。"""
    hwnds = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        p = wt.DWORD(0)
        _u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        r = wt.RECT()
        if not _u32.GetWindowRect(h, ctypes.byref(r)):
            return True
        w, hh = r.right - r.left, r.bottom - r.top
        if w <= 0 or hh <= 0 or not _u32.IsWindowVisible(h):
            return True
        if pid is not None:
            if p.value == pid:
                hwnds.append((h, w, hh, r))
        else:
            buf = ctypes.create_unicode_buffer(256)
            _u32.GetWindowTextW(h, buf, 256)
            _u32.GetClassNameW(h, buf, 256)
            if p.value and w * hh > 400 * 300:
                # 进程名判定：Wow.exe
                ph = ctypes.windll.kernel32.OpenProcess(0x0400, False, p.value)  # PROCESS_QUERY_INFORMATION
                name = ""
                if ph:
                    buf2 = ctypes.create_unicode_buffer(512)
                    size = wt.DWORD(512)
                    if ctypes.windll.psapi.GetModuleFileNameExW(ph, None, buf2, size):
                        name = Path(buf2.value).name.lower()
                    ctypes.windll.kernel32.CloseHandle(ph)
                if name == "wow.exe":
                    hwnds.append((h, w, hh, r))
        return True

    _u32.EnumWindows(cb, 0)
    if not hwnds:
        return None
    return max(hwnds, key=lambda x: x[1] * x[2])


def grab_frame(hwnd: int, w: int, h: int, rect, focus: bool = False) -> Image.Image:
    """截窗口矩形（屏幕 DC BitBlt；前台制下游戏常在前台，focus 只作兜底）。"""
    if focus:
        _u32.SetForegroundWindow(hwnd)
        time.sleep(0.3)
    r = wt.RECT()
    _u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        raise RuntimeError("窗口尺寸异常")
    hdc_screen = _u32.GetDC(0)
    hdc_mem = _g32.CreateCompatibleDC(hdc_screen)
    bmp = _g32.CreateCompatibleBitmap(hdc_screen, w, h)
    _g32.SelectObject(hdc_mem, bmp)
    _g32.BitBlt(hdc_mem, 0, 0, w, h, hdc_screen, r.left, r.top, 0x00CC0020)
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -h
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    _g32.GetDIBits(hdc_mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer('RGBA', (w, h), buf, 'raw', 'BGRA', 0, 1).convert('RGB')
    _g32.DeleteObject(bmp)
    _g32.DeleteDC(hdc_mem)
    _u32.ReleaseDC(0, hdc_screen)
    return img


# ────────────────────────── 帧哈希核心（纯函数，selftest 覆盖） ──────────────────────────

def dhash64(img: Image.Image) -> int:
    """9x8 灰度 dHash：横向相邻 8 位比较 → 64bit。对亮度平移/压缩稳健。"""
    g = np.asarray(img.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.int16)
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (1 if g[row, col] > g[row, col + 1] else 0)
    return bits


def frame_stats(img: Image.Image) -> dict:
    """全帧统计：黑帧守卫用 mean/std + 分辨率。"""
    a = np.asarray(img.convert("L"), dtype=np.float64)
    return {"mean": round(float(a.mean()), 2), "std": round(float(a.std()), 2),
            "w": img.width, "h": img.height}


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def is_black(stats: dict, limit: float = BLACK_MEAN_LIMIT) -> bool:
    return stats["mean"] < limit


def diff_verdict(h1: int, s1: dict, h2: int, s2: dict,
                 threshold: int = DIFF_BITS_LIMIT) -> str:
    """两帧对照判语：BLACK 优先（黑屏闪烁不算 CHANGED），再看汉明距。"""
    if is_black(s1) or is_black(s2):
        return "BLACK"
    return "CHANGED" if hamming(h1, h2) > threshold else "STABLE"


def analyze_pair(img1: Image.Image, img2: Image.Image,
                 threshold: int = DIFF_BITS_LIMIT) -> dict:
    h1, h2 = dhash64(img1), dhash64(img2)
    s1, s2 = frame_stats(img1), frame_stats(img2)
    d = hamming(h1, h2)
    return {"hamming": d, "hash1": f"{h1:016x}", "hash2": f"{h2:016x}",
            "stats1": s1, "stats2": s2, "verdict": diff_verdict(h1, s1, h2, s2, threshold)}


# ────────────────────────── CLI：--once / --watch / --selftest ──────────────────────────

def cmd_once(args) -> int:
    win = find_wow_window(args.pid)
    if not win:
        print("ERROR 未找到 Wow.exe 可见窗口（游戏未开？加 --pid 指定）")
        return 2
    hwnd, w, h, rect = win
    print(f"目标 hwnd={hwnd:#x} {w}x{h} at ({rect.left},{rect.top})")

    frames, hashes, stats, ts = [], [], [], []
    for i in range(args.samples):
        img = grab_frame(hwnd, w, h, rect, focus=args.focus)
        frames.append(img)
        hashes.append(dhash64(img))
        stats.append(frame_stats(img))
        ts.append(time.time())
        if i < args.samples - 1:
            time.sleep(args.interval)

    rows = []
    for i in range(args.samples):
        row = {"i": i, "t": datetime.datetime.fromtimestamp(ts[i]).strftime("%H:%M:%S.%f")[:-3],
               "hash": f"{hashes[i]:016x}", **stats[i]}
        if i > 0:
            row["hamming_vs_prev"] = hamming(hashes[i - 1], hashes[i])
            row["verdict"] = diff_verdict(hashes[i - 1], stats[i - 1], hashes[i], stats[i],
                                          args.threshold)
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False))

    # 汇总：总观测窗内的整体变化 + 黑帧/卡死判据
    span = ts[-1] - ts[0]
    overall = diff_verdict(hashes[0], stats[0], hashes[-1], stats[-1], args.threshold)
    frozen = all(hashes[i] == hashes[0] for i in range(args.samples))
    black = any(is_black(s) for s in stats)
    summary = {"window_s": round(span, 3), "samples": args.samples,
               "first_last_verdict": overall, "frozen_all": frozen, "black_seen": black}
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))

    if args.save:
        Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        frames[-1].save(args.save)
        print(f"已存帧 {args.save}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(
            {"summary": summary, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"已存 JSON {args.json}")
    return 0


def cmd_watch(args) -> int:
    win = find_wow_window(args.pid)
    if not win:
        print("ERROR 未找到 Wow.exe 可见窗口")
        return 2
    hwnd, w, h, rect = win
    LOGDIR.mkdir(parents=True, exist_ok=True)
    logpath = args.jsonl or (LOGDIR / f"frame_hash_watch_{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl")
    print(f"watch hwnd={hwnd:#x} interval={args.interval}s → {logpath}")
    prev_h = prev_s = None
    stable_run = 0
    t0 = time.time()
    fh = open(logpath, "a", encoding="utf-8")
    try:
        while args.duration <= 0 or time.time() - t0 < args.duration:
            img = grab_frame(hwnd, w, h, rect)
            cur_h, cur_s = dhash64(img), frame_stats(img)
            rec = {"t": datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3],
                   "hash": f"{cur_h:016x}", **cur_s}
            if prev_h is not None:
                rec["hamming_vs_prev"] = hamming(prev_h, cur_h)
                rec["verdict"] = diff_verdict(prev_h, prev_s, cur_h, cur_s, args.threshold)
                stable_run = stable_run + 1 if cur_h == prev_h else 0
                if stable_run >= args.frozen_limit:
                    rec["alert"] = "FROZEN"
                    print(f"ALERT FROZEN 连续{stable_run}次采样画面不动 @ {rec['t']}")
                    stable_run = 0
            if is_black(cur_s):
                rec["alert"] = "BLACK"
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            prev_h, prev_s = cur_h, cur_s
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("手动停止")
    finally:
        fh.close()
    return 0


def cmd_selftest() -> int:
    """合成图自检：哈希函数性质 + 判据矩阵，零游戏依赖。"""
    ok = True

    def check(name, cond):
        nonlocal ok
        print(f"{'PASS' if cond else 'FAIL'} {name}")
        ok = ok and cond

    base = Image.new("RGB", (320, 240))
    px = base.load()
    for y in range(240):
        for x in range(320):
            px[x, y] = (x % 256, y % 256, (x + y) % 256)

    # 1) 恒等帧：同图哈希必须全同
    h = dhash64(base)
    check("恒等帧 hamming=0", hamming(h, dhash64(base.copy())) == 0)

    # 2) 实质位移：画面平移 20px 必须检出 CHANGED
    shifted = base.transform((320, 240), Image.AFFINE, (1, 0, -20, 0, 1, 0))
    check("平移20px → CHANGED",
          diff_verdict(h, frame_stats(base), dhash64(shifted), frame_stats(shifted)) == "CHANGED")

    # 3) 亮度平移稳健：整体 +10 灰度不影响 dHash（梯度符号不变）
    bright = base.point(lambda v: min(255, v + 10))
    check("亮度+10 hamming≤2", hamming(h, dhash64(bright)) <= 2)

    # 4) 黑帧守卫：全黑图判 BLACK（哪怕哈希变了也不算 CHANGED）
    black = Image.new("RGB", (320, 240), (0, 0, 0))
    check("全黑帧 → BLACK",
          diff_verdict(h, frame_stats(base), dhash64(black), frame_stats(black)) == "BLACK")

    # 5) 噪声容差：轻微抖动（±3 灰度随机噪点）判 STABLE
    rng = np.random.default_rng(42)
    a = np.asarray(base, dtype=np.int16)
    noisy = Image.fromarray(np.clip(a + rng.integers(-3, 4, a.shape), 0, 255).astype(np.uint8))
    check("±3噪声 → STABLE",
          diff_verdict(h, frame_stats(base), dhash64(noisy), frame_stats(noisy)) == "STABLE")

    # 6) 汉明函数：对称 + 与自身为 0 + 单 bit 差距为 1
    check("hamming 对称/自反/单bit",
          hamming(0b1010, 0b0101) == 4 and hamming(0xF0, 0xF0) == 0 and hamming(1 << 5, 0) == 1)

    # 7) 分辨率无关：320x240 与其 160x120 缩放版 hamming 应很小
    small = base.resize((160, 120), Image.BILINEAR)
    check("半分辨率 hamming≤4", hamming(h, dhash64(small)) <= 4)

    print("SELFTEST " + ("ALL PASS" if ok else "HAS FAILURES"))
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="本地帧哈希校验器（skydive 感知半边）")
    ap.add_argument("--once", action="store_true", help="截 N 帧采样并输出哈希/差分判语")
    ap.add_argument("--watch", action="store_true", help="持续监控循环（JSONL 落盘）")
    ap.add_argument("--selftest", action="store_true", help="合成图自检（零游戏依赖）")
    ap.add_argument("--pid", type=int, default=None, help="指定 Wow 进程 pid（默认自动找 Wow.exe）")
    ap.add_argument("--samples", type=int, default=5, help="--once 采样帧数")
    ap.add_argument("--interval", type=float, default=0.5, help="采样间隔秒")
    ap.add_argument("--duration", type=float, default=0, help="--watch 总时长秒（0=直到 Ctrl+C）")
    ap.add_argument("--frozen-limit", type=int, default=FROZEN_SAMPLES, help="连续 N 次不动报 FROZEN")
    ap.add_argument("--threshold", type=int, default=DIFF_BITS_LIMIT, help="汉明距判变阈值")
    ap.add_argument("--focus", action="store_true", help="截帧前 SetForegroundWindow（兜底）")
    ap.add_argument("--save", default=None, help="--once 存最后一帧 PNG")
    ap.add_argument("--json", default=None, help="--once 结果存 JSON")
    ap.add_argument("--jsonl", default=None, help="--watch 日志路径覆盖")
    args = ap.parse_args()
    if args.selftest:
        return cmd_selftest()
    if args.once:
        return cmd_once(args)
    if args.watch:
        return cmd_watch(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
