import ctypes, ctypes.wintypes as wt, struct, time, json
import numpy as np

BASE = 0x7ff778000000
GAME_PID = 20812
HEAP_LO, HEAP_HI = 0x1000000, 0x7FFFFFFFFFFF
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenThread.restype = ctypes.c_void_p
k32.OpenThread.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.SuspendThread.argtypes = [ctypes.c_void_p]
k32.ResumeThread.argtypes = [ctypes.c_void_p]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.GetThreadContext.restype = wt.BOOL
k32.GetThreadContext.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
h = k32.OpenProcess(0x0410, False, GAME_PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.Thread32First.restype = wt.BOOL
k32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
k32.Thread32Next.restype = wt.BOOL
k32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

def enum_tids():
    snap = k32.CreateToolhelp32Snapshot(0x4, 0)
    buf = ctypes.create_string_buffer(28)
    struct.pack_into("<I", buf, 0, 28)
    tids = []
    if k32.Thread32First(snap, buf):
        while True:
            _, _, tid, owner = struct.unpack_from("<IIII", buf, 0)
            if owner == GAME_PID:
                tids.append(tid)
            struct.pack_into("<I", buf, 0, 28)
            if not k32.Thread32Next(snap, buf):
                break
    k32.CloseHandle(snap)
    return tids

def looks_like_L(v, cache):
    if not (HEAP_LO <= v <= HEAP_HI):
        return False
    if v in cache:
        return cache[v]
    d = rd(v, 0x48)
    ok = False
    if len(d) >= 0x48 and d[8] == 8:
        top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
        if (HEAP_LO <= base <= top <= HEAP_HI and top - base <= 0x20000
                and HEAP_LO <= lG <= HEAP_HI and HEAP_LO <= ci <= HEAP_HI and lG != v):
            ok = True
    cache[v] = ok
    return ok

lstate_hits = {}
cache = {}
ROUNDS = 20
for r in range(ROUNDS):
    tids = enum_tids()
    round_hits = 0
    for tid in tids:
        th = k32.OpenThread(0x001A, False, tid)  # GET_CONTEXT|SUSPEND|RESUME
        if not th:
            continue
        prev = k32.SuspendThread(th)
        if prev == 0xFFFFFFFF:
            k32.CloseHandle(th)
            continue
        ctx = ctypes.create_string_buffer(0x4D0)
        struct.pack_into("<I", ctx, 0x30, 0x100010)
        rsp = None
        if k32.GetThreadContext(th, ctx):
            rsp = struct.unpack_from("<Q", ctx, 0x98)[0]
        k32.ResumeThread(th)
        if not rsp or rsp < 0x10000 or rsp > 0x7FFFFFFFFFFF:
            k32.CloseHandle(th)
            continue
        data = rd(rsp, 0x10000)  # 64KB
        if data:
            u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
            for j, v in enumerate(u):
                v = int(v)
                if looks_like_L(v, cache):
                    lstate_hits.setdefault(v, []).append((tid, rsp, int(j) * 8, r))
                    round_hits += 1
        k32.CloseHandle(th)
    print(f"round {r+1}/{ROUNDS}: hits={round_hits} total-distinct={len(lstate_hits)}", flush=True)
    if len(lstate_hits) >= 1 and r >= 5:
        # keep going a bit more for confidence, but early success
        pass
    time.sleep(0.4)

print(f"\nfinal distinct L: {len(lstate_hits)}")
for v, locs in lstate_hits.items():
    tids_hit = sorted(set(l[0] for l in locs))
    d = rd(v, 0x48)
    top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28) if len(d) >= 0x48 else (0, 0, 0, 0)
    print(f"  L={v:#x} threads={tids_hit} top={top:#x} base={base:#x} G={lG:#x}")

if lstate_hits:
    json.dump({hex(v): [[t, hex(r), o, rr] for t, r, o, rr in locs] for v, locs in lstate_hits.items()},
              open(r"D:\tdsh\wow\tools\stack_lstate.json", "w"), indent=1)
    print("saved stack_lstate.json")
