import ctypes, ctypes.wintypes as wt, struct, sys
import numpy as np

PID = int(sys.argv[1])
BASE = 0x7ff778000000

k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

h = k32.OpenProcess(0x0410, False, PID)
assert h, "open failed"

# runtime .text: static file .text va=0x1000 vsz=0x42bcf0c
RT_TEXT_VA = BASE + 0x1000
RT_TEXT_SZ = 0x42bcf0c
buf = ctypes.create_string_buffer(RT_TEXT_SZ)
got = ctypes.c_size_t(0)
ok = k32.ReadProcessMemory(h, ctypes.c_void_p(RT_TEXT_VA), buf, RT_TEXT_SZ, ctypes.byref(got))
print(f"read runtime .text: ok={ok} got={got.value//1048576}MB")
text = buf.raw[:got.value]

# static .text for comparison
sdata = open(r"D:\World of Warcraft\_forever_\Wow.exe", "rb").read()
static_text = sdata[0x400:0x400+0x42bcf0c]

def scan_riprel(text, text_va, targets, label):
    """exhaustive rip-relative disp scan with tail 0..4"""
    N = len(text)
    u32 = np.frombuffer(text[:N - (N % 4)], dtype=np.uint32)
    n4 = len(u32)
    jj = np.arange(n4, dtype=np.uint64)
    total = 0
    for sv in targets:
        for tail in range(0, 5):
            C = sv - text_va - 4 - tail
            need = (np.uint64(C & 0xFFFFFFFFFFFFFFFF) - jj * 4).astype(np.uint32)
            eq = (u32 == need)
            for k in np.nonzero(eq)[0][:10]:
                print(f"  [{label}] {sv:#x} <- riprel at off={int(k)*4:#x} tail={tail}")
                total += 1
    return total

def scan_imm64(text, targets, label):
    total = 0
    for sv in targets:
        pat = struct.pack("<Q", sv)
        i = 0
        while True:
            i = text.find(pat, i)
            if i < 0:
                break
            print(f"  [{label}] {sv:#x} <- imm64 at off={i:#x}")
            total += 1
            i += 1
    return total

targets = [0x1454093fc, 0x144a8c017, 0x1442e1488, 0x1442e13f0, 0x1442e6a1c]

print("\n--- static .text scan (VA base 0x140000000) ---")
s = IMG_TEXT_VA = 0x140000000 + 0x1000
n1 = scan_riprel(static_text, s, targets, "static")
n2 = scan_imm64(static_text, targets, "static")
print(f"static: riprel={n1} imm64={n2}")

print("\n--- runtime .text scan (VA base 0x7ff778000000) ---")
rt_targets = [t - 0x140000000 + BASE for t in targets]
n3 = scan_riprel(text, RT_TEXT_VA, rt_targets, "runtime")
n4 = scan_imm64(text, [t - 0x140000000 + BASE for t in targets], "runtime")
print(f"runtime: riprel={n3} imm64={n4}")

# quick entropy + byte-equality check static vs runtime .text
import math
def ent(b):
    freq = np.bincount(np.frombuffer(b[:8388608], dtype=np.uint8), minlength=256)
    p = freq[freq > 0] / min(len(b), 8388608)
    return float(-(p * np.log2(p)).sum())
print(f"\nentropy static .text: {ent(static_text):.2f}")
print(f"entropy runtime .text: {ent(text):.2f}")
same = sum(1 for a, b in zip(static_text[:1048576], text[:1048576]) if a == b)
print(f"first 1MB identical bytes: {same}/{min(1048576, len(text))}")
