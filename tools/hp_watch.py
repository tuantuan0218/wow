# -*- coding: utf-8 -*-
# hp_watch.py <pid> - 盯住全部 1557 候选，掉血瞬间自动锁定血量字段
# 判据：候选值 1557 -> V (100..30000)，且 ±0x100 邻域内仍有 1557（maxHealth 未变）
import ctypes, ctypes.wintypes as wt, struct, sys, json, time

PID = int(sys.argv[1])
DUR = int(sys.argv[2]) if len(sys.argv) > 2 else 240
SRC = r"D:\tdsh\wow\tools\hp_candidates.json"
OUT = r"D:\tdsh\wow\tools\hp_locked.json"

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return None
    return buf.raw[:got.value]

def u32(va):
    d = rd(va, 4)
    return struct.unpack('<I', d)[0] if d and len(d) == 4 else None

data = json.load(open(SRC))
hits = [int(x, 16) for x in data["hits"]]
print(f"watching {len(hits)} candidates for {DUR}s ...")

base_vals = {}
for a in hits:
    v = u32(a)
    if v is not None:
        base_vals[a] = v
print(f"baseline read: {len(base_vals)} alive (1557={sum(1 for v in base_vals.values() if v==1557)})")

hs = sorted(base_vals)
import bisect
t0 = time.time()
events = []
last_report = 0
while time.time() - t0 < DUR:
    changed = []
    for a, v0 in base_vals.items():
        v = u32(a)
        if v is None:
            continue
        if v != v0 and 100 <= v <= 30000 and 100 <= v0 <= 30000:
            lo = bisect.bisect_left(hs, a - 0x100)
            hi = bisect.bisect_right(hs, a + 0x100)
            near1557 = sum(1 for x in hs[lo:hi] if (base_vals.get(x) == 1557 and u32(x) == 1557))
            changed.append((near1557, a, v0, v))
    if changed:
        changed.sort(reverse=True)
        now = time.time()
        if now - last_report > 1.0:
            last_report = now
            print(f"--- change @ t+{now-t0:.1f}s ---")
            for n1557, a, v0, v in changed[:12]:
                print(f"  @{a:#x} {v0} -> {v} (nearby 1557: {n1557})")
            events.append([(n, a, v0, v) for n, a, v0, v in changed[:40]])
            # 更新基线，继续追多次变化
            for n1557, a, v0, v in changed:
                base_vals[a] = v
    time.sleep(0.2)

print("=== summary: strongest events ===")
for ev in events[:3]:
    ev.sort(reverse=True)
    print("  top:", [(f"@{a:#x}", f"{v0}->{v}", f"n1557={n}") for n, a, v0, v in ev[:6]])
json.dump({"events": [[{"addr": hex(a), "from": v0, "to": v, "near1557": n}
                        for n, a, v0, v in ev] for ev in events]},
          open(OUT, "w"))
print(f"saved {OUT}")