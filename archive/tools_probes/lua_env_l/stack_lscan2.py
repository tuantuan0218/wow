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

# enum threads (raw struct walk - proven)
k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.Thread32First.restype = wt.BOOL
k32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
k32.Thread32Next.restype = wt.BOOL
k32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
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
print(f"game tids: {len(tids)}")

def looks_like_L(v, mem_cache):
    if not (HEAP_LO <= v <= HEAP_HI):
        return False
    if v in mem_cache:
        return mem_cache[v]
    d = rd(v, 0x48)
    ok = False
    if len(d) >= 0x48 and d[8] == 8:
        top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
        if (HEAP_LO <= base <= top <= HEAP_HI and top - base <= 0x20000
                and HEAP_LO <= lG <= HEAP_HI and HEAP_LO <= ci <= HEAP_HI and lG != v):
            ok = True
    mem_cache[v] = ok
    return ok

CTX_SIZE = 0x4D0
lstate_hits = {}
sus_fail = []
mem_cache = {}
for tid in tids:
    th = k32.OpenThread(0x0010 | 0x0002 | 0x0008, False, tid)  # GET_CONTEXT|SUSPEND|RESUME
    if not th:
        sus_fail.append((tid, "open"))
        continue
    prev = k32.SuspendThread(th)
    if prev == 0xFFFFFFFF:
        sus_fail.append((tid, "suspend"))
        k32.CloseHandle(th)
        continue
    ctx = ctypes.create_string_buffer(0x4D0)
    struct.pack_into("<I", ctx, 0x30, 0x100010)  # CONTEXT_AMD64|FULL
    rsp = None
    if k32.GetThreadContext(th, ctx):
        rsp = struct.unpack_from("<Q", ctx, 0x98)[0]
    time.sleep(0.01)
    k32.ResumeThread(th)
    if not rsp or rsp < 0x10000 or rsp > 0x7FFFFFFFFFFF:
        k32.CloseHandle(th)
        continue
    data = rd(rsp, 0x20000)  # 128KB stack
    n_hit = 0
    if data:
        u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
        for j, v in enumerate(u):
            v = int(v)
            if looks_like_L(v, mem_cache):
                lstate_hits.setdefault(v, []).append((tid, rsp, int(j) * 8))
                n_hit += 1
    k32.CloseHandle(th)
    if n_hit:
        print(f"tid {tid}: rsp={rsp:#x} L-hits={n_hit}")

print(f"\nsuspend failures: {len(sus_fail)} {sus_fail[:5]}")
print(f"distinct L on stacks: {len(lstate_hits)}")
for v, locs in lstate_hits.items():
    print(f"  L={v:#x} threads={sorted(set(l[0] for l in locs))} slots={len(locs)}")

if lstate_hits:
    json.dump({hex(v): [[t, hex(r), o] for t, r, o in locs] for v, locs in lstate_hits.items()},
              open(r"D:\tdsh\wow\tools\stack_lstate.json", "w"), indent=1)
    print("saved stack_lstate.json")
