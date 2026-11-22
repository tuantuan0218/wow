import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

addrs = set()
try:
    addrs |= set(int(a, 16) for a in json.load(open(r"D:\tdsh\wow\tools\hp_scan1.json"))["addrs"])
except Exception:
    pass
try:
    addrs |= set(int(a, 16) for a in json.load(open(r"D:\tdsh\wow\tools\hp_baseline2.json")))
except Exception:
    pass
addrs = sorted(addrs)
print(f"monitoring {len(addrs)} addresses, 40 frames @1.5s")

frames = []
t0 = time.time()
for f in range(40):
    vals = {}
    for a in addrs:
        d = rd(a, 4)
        if len(d) == 4:
            vals[a] = struct.unpack("<I", d)[0]
    frames.append(vals)
    if f % 8 == 0:
        print(f"  frame {f} t={time.time()-t0:.0f}s", flush=True)
    time.sleep(1.0)

# behavioral clustering
print("\nanalyzing behavior patterns...")
series = {}
for a in addrs:
    seq = [fr.get(a) for fr in frames]
    if any(v is None for v in seq):
        continue
    series[a] = seq

hp_like, mp_like, other_active = [], [], []
for a, seq in series.items():
    mx, mn = max(seq), min(seq)
    if mx == mn:
        continue
    span = mx - mn
    # hp-like: started high, dipped, recovered near start (damage + heal)
    start, end = seq[0], seq[-1]
    big_drop = any(seq[i] - seq[i+1] > 150 for i in range(len(seq)-1))
    big_rise = any(seq[i+1] - seq[i] > 150 for i in range(len(seq)-1))
    if big_drop and big_rise and 100 <= min(seq) and max(seq) <= 20000 and abs(end - start) < 800:
        hp_like.append((a, span, seq))
    elif big_drop and end < start and span > 500:
        mp_like.append((a, span, seq))

print(f"\nhp-like (drop+recover): {len(hp_like)}")
for a, span, seq in hp_like[:6]:
    print(f"  {a:#x} span={span} seq={seq[:12]}...{seq[-4:]}")
print(f"\nmp-like (big drop sustained): {len(mp_like)}")
for a, span, seq in mp_like[:6]:
    print(f"  {a:#x} span={span} seq={seq[:12]}...{seq[-4:]}")

json.dump({"hp_like": [[hex(a), s] for a, _, s in hp_like[:20]],
           "mp_like": [[hex(a), s] for a, _, s in mp_like[:20]]},
          open(r"D:\tdsh\wow\tools\hp_series_result.json", "w"), indent=1)
print("saved hp_series_result.json")
