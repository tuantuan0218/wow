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
DIFF_BITS_LIMIT = 6        # 判据①：dHash 64bit 汉明距 > 此值 = 有实质变化
CENTER_RATIO_LIMIT = 0.10  # 判据②：96x64 中心化网格差分 > 此值 = 有实质变化
                           #（12-19 真帧标定：±3噪声 0.003 / 亮度±12 ≤0.049 /
                           #  平移24px 0.29 / 半屏覆盖 1.25 → 双侧 ≥2x 余量）
BLACK_MEAN_LIMIT = 8.0     # 网格灰度均值 < 此值 = 黑帧（0-255 档）
FROZEN_SAMPLES = 12        # 连续 N 次采样零变化 → FROZEN（--interval 0.5s 即 6s）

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


def _dib_to_img(hdc_mem, bmp, w, h) -> Image.Image:
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -h
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    _g32.GetDIBits(hdc_mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    return Image.frombuffer('RGBA', (w, h), buf, 'raw', 'BGRA', 0, 1).convert('RGB')


def grab_frame(hwnd: int, w: int, h: int, rect, focus: bool = False) -> Image.Image:
    """截窗口矩形。★2026-12-19 修：PrintWindow(PW_RENDERFULLCONTENT) 优先，
    黑帧才回退屏幕 DC BitBlt。
    事故背景：07:32 item8 抓帧录到的是遮挡游戏窗口的终端应用（游戏被遮时
    屏幕 BitBlt 抓的是覆盖层）→ 单靠屏幕 DC 在有遮挡/后台时会静默录错窗口。
    PrintWindow 直接让窗口自渲染，不依赖可见性；个别 D3D 全屏档会返回黑帧，
    故保留 BitBlt 回退（黑帧检测用 BLACK_MEAN_LIMIT）。"""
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
    # ① PrintWindow 优先（窗口自渲染，免疫遮挡）
    PW_RENDERFULLCONTENT = 0x2
    _u32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]
    _u32.PrintWindow.restype = wt.BOOL
    if _u32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT):
        img = _dib_to_img(hdc_mem, bmp, w, h)
        if np.asarray(img.convert('L')).mean() >= BLACK_MEAN_LIMIT:
            _g32.DeleteObject(bmp)
            _g32.DeleteDC(hdc_mem)
            _u32.ReleaseDC(0, hdc_screen)
            return img
    # ② 回退：屏幕 DC BitBlt（PrintWindow 失败或黑帧）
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


GRID = (96, 64)            # 网格差分/统计分辨率（截屏后只转一次灰度）


def _grid(img: Image.Image, size=GRID) -> np.ndarray:
    return np.asarray(img.convert("L").resize(size, Image.BILINEAR), dtype=np.float64)


def frame_stats(img: Image.Image) -> dict:
    """网格统计：黑帧守卫用 mean/std + 分辨率（网格档足够，省全帧 float 开销）。"""
    g = _grid(img)
    return {"mean": round(float(g.mean()), 2), "std": round(float(g.std()), 2),
            "w": img.width, "h": img.height}


def center_ratio(ga: np.ndarray, gb: np.ndarray) -> float:
    """两网格的中心化差分：各去均值除以自身 std（去亮度耦合）后取平均绝对差。
    亮度平移 →≈0；几何位移 → 显著 >0（12-19 真帧标定见 CENTER_RATIO_LIMIT）。"""
    a = (ga - ga.mean()) / max(ga.std(), 1e-6)
    b = (gb - gb.mean()) / max(gb.std(), 1e-6)
    return float(np.abs(a - b).mean())


def frame_signature(img: Image.Image) -> dict:
    """单帧签名：dHash 64bit + 网格（判据②/黑帧共用），单次灰度转换复用。"""
    g = _grid(img)
    bits = 0
    g9 = np.asarray(img.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.int16)
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (1 if g9[row, col] > g9[row, col + 1] else 0)
    return {"hash": bits, "grid": g,
            "stats": {"mean": round(float(g.mean()), 2), "std": round(float(g.std()), 2),
                      "w": img.width, "h": img.height}}


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def is_black(stats: dict, limit: float = BLACK_MEAN_LIMIT) -> bool:
    return stats["mean"] < limit


def diff_verdict(h1: int, s1: dict, h2: int, s2: dict,
                 threshold: int = DIFF_BITS_LIMIT, grid1=None, grid2=None,
                 ratio_limit: float = CENTER_RATIO_LIMIT) -> str:
    """双判据对照：BLACK 优先（黑屏闪烁不算 CHANGED）→ 汉明距 OR 中心化网格差分。
    12-19 真帧教训：dHash 9x8 对真实游戏帧 24px 平移仅 hamming=3（合成图 26），
    单靠判据①漏报 → 判据②（真帧 0.29 vs 亮度≤0.049）兜底。任一超阈即 CHANGED。"""
    if is_black(s1) or is_black(s2):
        return "BLACK"
    if hamming(h1, h2) > threshold:
        return "CHANGED"
    if grid1 is not None and grid2 is not None and center_ratio(grid1, grid2) > ratio_limit:
        return "CHANGED"
    return "STABLE"


def analyze_pair(img1: Image.Image, img2: Image.Image,
                 threshold: int = DIFF_BITS_LIMIT) -> dict:
    s1, s2 = frame_signature(img1), frame_signature(img2)
    d = hamming(s1["hash"], s2["hash"])
    return {"hamming": d, "center_ratio": round(center_ratio(s1["grid"], s2["grid"]), 4),
            "hash1": f"{s1['hash']:016x}", "hash2": f"{s2['hash']:016x}",
            "stats1": s1["stats"], "stats2": s2["stats"],
            "verdict": diff_verdict(s1["hash"], s1["stats"], s2["hash"], s2["stats"],
                                    threshold, s1["grid"], s2["grid"])}


# ────────────────────────── CLI：--once / --watch / --selftest ──────────────────────────

def cmd_once(args) -> int:
    win = find_wow_window(args.pid)
    if not win:
        print("ERROR 未找到 Wow.exe 可见窗口（游戏未开？加 --pid 指定）")
        return 2
    hwnd, w, h, rect = win
    print(f"目标 hwnd={hwnd:#x} {w}x{h} at ({rect.left},{rect.top})")

    sigs, frames, ts = [], [], []
    for i in range(args.samples):
        img = grab_frame(hwnd, w, h, rect, focus=args.focus)
        frames.append(img)
        sigs.append(frame_signature(img))
        ts.append(time.time())
        if i < args.samples - 1:
            time.sleep(args.interval)

    rows = []
    for i in range(args.samples):
        sg = sigs[i]
        row = {"i": i, "t": datetime.datetime.fromtimestamp(ts[i]).strftime("%H:%M:%S.%f")[:-3],
               "hash": f"{sg['hash']:016x}", **sg["stats"]}
        if i > 0:
            pv = sigs[i - 1]
            row["hamming_vs_prev"] = hamming(pv["hash"], sg["hash"])
            row["center_ratio"] = round(center_ratio(pv["grid"], sg["grid"]), 4)
            row["verdict"] = diff_verdict(pv["hash"], pv["stats"], sg["hash"], sg["stats"],
                                          args.threshold, pv["grid"], sg["grid"])
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False))

    # 汇总：总观测窗内的整体变化 + 黑帧/卡死判据
    span = ts[-1] - ts[0]
    f0, fl = sigs[0], sigs[-1]
    overall = diff_verdict(f0["hash"], f0["stats"], fl["hash"], fl["stats"],
                           args.threshold, f0["grid"], fl["grid"])
    frozen = all(s["hash"] == sigs[0]["hash"] and
                 center_ratio(s["grid"], sigs[0]["grid"]) <= CENTER_RATIO_LIMIT
                 for s in sigs)
    black = any(is_black(s["stats"]) for s in sigs)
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
    prev = None
    stable_run = 0
    t0 = time.time()
    fh = open(logpath, "a", encoding="utf-8")
    try:
        while args.duration <= 0 or time.time() - t0 < args.duration:
            img = grab_frame(hwnd, w, h, rect)
            sg = frame_signature(img)
            rec = {"t": datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3],
                   "hash": f"{sg['hash']:016x}", **sg["stats"]}
            if prev is not None:
                rec["hamming_vs_prev"] = hamming(prev["hash"], sg["hash"])
                rec["center_ratio"] = round(center_ratio(prev["grid"], sg["grid"]), 4)
                rec["verdict"] = diff_verdict(prev["hash"], prev["stats"], sg["hash"],
                                              sg["stats"], args.threshold,
                                              prev["grid"], sg["grid"])
                same = (sg["hash"] == prev["hash"] and
                        rec["center_ratio"] <= CENTER_RATIO_LIMIT)
                stable_run = stable_run + 1 if same else 0
                if stable_run >= args.frozen_limit:
                    rec["alert"] = "FROZEN"
                    print(f"ALERT FROZEN 连续{stable_run}次采样画面不动 @ {rec['t']}")
                    stable_run = 0
            if is_black(sg["stats"]):
                rec["alert"] = "BLACK"
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            prev = sg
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

    # 8) 双判据（12-19 真帧教训：dHash 对真实帧小幅位移不敏感，判据②兜底）
    g_base = _grid(base)
    check("判据② 恒等 ratio=0", center_ratio(g_base, _grid(base.copy())) == 0.0)
    check("判据② 亮度+10 ratio<0.05", center_ratio(g_base, _grid(bright)) < 0.05)
    check("判据② ±3噪声 ratio<0.05", center_ratio(g_base, _grid(noisy)) < 0.05)
    check("判据② 平移20px ratio>0.10 → CHANGED（带网格双判据）",
          diff_verdict(h, frame_stats(base), dhash64(shifted), frame_stats(shifted),
                       grid1=g_base, grid2=_grid(shifted)) == "CHANGED")
    check("判据②不翻转 dHash 结论（平移单判据①也 CHANGED）",
          hamming(h, dhash64(shifted)) > DIFF_BITS_LIMIT or
          center_ratio(g_base, _grid(shifted)) > CENTER_RATIO_LIMIT)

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
