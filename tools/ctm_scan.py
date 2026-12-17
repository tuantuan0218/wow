# -*- coding: utf-8 -*-
"""ctm_scan.py v3 — CTM 结构定位：A/B/A/B 交替回归协议

原理（经典 CTM 查找术）：同一屏幕位置点击两次，CTM 目标坐标会**回归到
同簇数值**（同视角+角色就位时，同一屏幕射线命中的世界点几乎不变）；
动画/物理/计时器浮点不会精确回归。四拍 A→B→A→B 后，
"两度接近 A 值 + 两度接近 B 值"的浮点即 CTM 目标候选。

协议（每拍之间等 6 秒让角色走完/停稳）：
  基线 → 点击A(中前方) → 读 → 点击B(左下) → 读 → 点击A → 读 → 点击B → 读
  候选 = (接近A1且接近A2) 或 (接近B1且接近B2)，且 A 簇 ≠ B 簇

用法：I:\\Python314\\python.exe ctm_scan.py <pid>
输出：tools/ctm_scan_71427_v3.json
"""
import ctypes, struct, sys, time, json, os
from ctypes import wintypes
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 18324
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ctm_scan_71427_v3.json")
WIN_TITLE = "魔兽世界"
PLAUS_LO, PLAUS_HI = -200000.0, 200000.0
EPS_CLUSTER = 25.0   # 同簇判定（世界坐标米级 + 漂移容差）
WAIT_WALK = 6.0      # 每拍后等角色走完/停稳

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
u = ctypes.WinDLL('user32', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, f"OpenProcess fail err={k32.GetLastError()}"

psapi = ctypes.WinDLL('psapi')

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32), ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), mods, ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MODULEINFO()
psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MODULEINFO), ctypes.c_size_t]
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
IMG_SIZE = mi.SizeOfImage
print(f"pid={PID} BASE={BASE:#x} image={IMG_SIZE:#x}", flush=True)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wintypes.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wintypes.DWORD), ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

mbi = MBI()
regions = []
addr = 0
while addr < 0x7FFFFFFEFFFF:
    if k32.VirtualQueryEx(ctypes.c_void_p(h), ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)) == 0:
        break
    rsz = int(mbi.RegionSize)
    base_ = int(mbi.BaseAddress or 0)
    prot = mbi.Protect & 0xFF
    if mbi.State == 0x1000 and prot in (0x04, 0x08, 0x40) and rsz >= 4096:
        regions.append((base_, rsz))
    addr = base_ + rsz
    if addr <= base_:
        break
print(f"可读区域 {len(regions)} 个，总量 {sum(r[1] for r in regions)/2**30:.2f} GB", flush=True)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return None

def wow_click(fx, fy):
    hwnd = u.FindWindowW(None, WIN_TITLE)
    if not hwnd:
        print("找不到 Wow 窗口"); return False
    if u.GetForegroundWindow() != hwnd:
        import win32gui
        win32gui.ShowWindow(hwnd, 9)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass
        time.sleep(0.4)
    class R(ctypes.Structure):
        _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
    r = R()
    u.GetClientRect(hwnd, ctypes.byref(r))
    cw, ch = r.r - r.l, r.b - r.t
    pt = wintypes.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(pt))
    sx, sy = pt.x + int(fx * cw / 1280), pt.y + int(fy * ch / 720)
    u.SetCursorPos(int(sx), int(sy))
    time.sleep(0.05)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.06)
    u.mouse_event(0x0004, 0, 0, 0, 0)
    print(f"  click({int(fx)},{int(fy)})", flush=True)
    return True

# 每次点击后读全内存，只保留 float32 视角的"变化值"（增量：相对上一拍）
prev_snap = None
def read_changed():
    global prev_snap
    snap = {}
    t0 = time.time()
    for base_, rsz in regions:
        raw = rd(base_, rsz)
        snap[base_] = raw if (raw is not None and len(raw) == rsz) else None
    print(f"  全读 {time.time()-t0:.0f}s", flush=True)
    changed = {}
    if prev_snap is not None:
        for base_, raw_cur in snap.items():
            raw_prev = prev_snap.get(base_)
            if raw_prev is None or raw_cur is None or len(raw_prev) != len(raw_cur):
                continue
            n = min(len(raw_prev), len(raw_cur)) // 4
            fp = np.frombuffer(raw_prev[:n*4], dtype=np.float32)
            fc = np.frombuffer(raw_cur[:n*4], dtype=np.float32)
            mask = fp != fc
            mask &= np.isfinite(fc) & (fc > PLAUS_LO) & (fc < PLAUS_HI)
            idx = np.nonzero(mask)[0]
            for i in idx:
                changed[base_ + int(i) * 4] = float(fc[i])
    prev_snap = snap
    return changed

# ---- 协议 ----
print("== 拍 0：点击中前方 + 基线 ==", flush=True)
wow_click(640, 430)
time.sleep(WAIT_WALK)
base_changed = read_changed()   # 相对（无前拍）= 全部合理值，作 A1 值来源
print(f"  拍0变化值: {len(base_changed)}", flush=True)

print("== 拍 A1：点击同位 + 读 ==", flush=True)
wow_click(640, 430)
time.sleep(WAIT_WALK)
a1 = read_changed()
print(f"  变化: {len(a1)}", flush=True)

print("== 拍 B1：点击左下 + 读 ==", flush=True)
wow_click(400, 560)
time.sleep(WAIT_WALK)
b1 = read_changed()
print(f"  变化: {len(b1)}", flush=True)

print("== 拍 A2：点击同位 + 读 ==", flush=True)
wow_click(640, 430)
time.sleep(WAIT_WALK)
a2 = read_changed()
print(f"  变化: {len(a2)}", flush=True)

print("== 拍 B2：点击左下 + 读 ==", flush=True)
wow_click(400, 560)
time.sleep(WAIT_WALK)
b2 = read_changed()
print(f"  变化: {len(b2)}", flush=True)

# ---- 收窄：地址在四拍都出现，且 A1≈A2（同簇）、B1≈B2（同簇）、A 簇≠B 簇 ----
cands = []
common = set(a1) & set(a2) & set(b1) & set(b2)
print(f"四拍共同地址: {len(common)}", flush=True)
for a in common:
    va1, va2 = a1[a], a2[a]
    vb1, vb2 = b1[a], b2[a]
    near_a = abs(va2 - va1) <= EPS_CLUSTER
    near_b = abs(vb2 - vb1) <= EPS_CLUSTER
    apart = abs(vb1 - va1) > EPS_CLUSTER
    if near_a and near_b and apart:
        cands.append({"addr": hex(a), "A1": va1, "A2": va2, "B1": vb1, "B2": vb2,
                      "in_module": BASE <= a < BASE + IMG_SIZE,
                      "rva": hex(a - BASE) if BASE <= a < BASE + IMG_SIZE else None})
print(f"== 交替回归幸存: {len(cands)} ==", flush=True)
for c in cands[:40]:
    print(json.dumps(c, ensure_ascii=False)[:200])

json.dump({"pid": PID, "candidates": cands}, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"WROTE {OUT}")
