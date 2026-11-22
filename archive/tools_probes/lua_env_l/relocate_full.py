import ctypes, ctypes.wintypes as wt, struct, json, time
import numpy as np

BASE = 0x7ff7c5a80000  # pid 6008
PID = 6008
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

sigs = json.load(open(r"D:\tdsh\wow\tools\lapi_map.json"))["signatures"]
# .text: read big chunk at BASE+0x1000 (runtime layout may shift, read generous window)
TEXT_VA = BASE + 0x1000
TEXT_SZ = 0x42bcf0c
text = rd(TEXT_VA, TEXT_SZ)
print(f".text read: {len(text)//1048576}MB")

arr = np.frombuffer(text, dtype=np.uint8)

def find_masked(sig_masked_hex, label, max_hits=4):
    sig = np.frombuffer(bytes.fromhex(sig_masked_hex), dtype=np.uint8)
    mask = sig != 0
    n = len(sig)
    if len(arr) < n:
        return []
    # vectorized: sliding window compare only masked positions
    # use stride tricks for correctness
    from numpy.lib.stride_tricks import sliding_window_view
    win = sliding_window_view(arr, n)
    # compare masked positions only
    m = sig[mask]
    eq = win[:, mask] == m
    hits = np.nonzero(eq.all(axis=1))[0]
    return [(int(x), TEXT_VA + int(x)) for x in hits[:max_hits]]

results = {}
for name, s in sigs.items():
    t0 = time.time()
    hits = find_masked(s["masked_hex"], name)
    results[name] = hits
    hs = ", ".join(f"off {o:#x}" for o, _ in hits) if hits else "NONE"
    print(f"{name:20s}: {len(hits)} hits ({time.time()-t0:.0f}s) {hs}")

json.dump({k: [[hex(o), hex(v)] for o, v in lst] for k, lst in results.items()},
          open(r"D:\tdsh\wow\tools\relocated_6008.json", "w"), indent=1)
print("saved relocated_6008.json")
