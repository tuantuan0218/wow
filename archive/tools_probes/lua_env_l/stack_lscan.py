import ctypes, ctypes.wintypes as wt, struct, time, json

BASE = 0x7ff778000000
GAME_PID = 29112
RD_LO, RD_HI = BASE + 0x42be000, BASE + 0x42be000 + 0x19f8c9e
TX_LO, TX_HI = BASE + 0x1000, BASE + 0x1000 + 0x42bcf0c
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

THREAD_SUSPEND_RESUME_GETCONTEXT = 0x0010 | 0x0002 | 0x0008
hProc = k32.OpenProcess(0x0410, False, GAME_PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(hProc, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# ---- enumerate threads of game ----
TH32CS_SNAPTHREAD = 0x4
class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ThreadID", wt.DWORD),
                ("dwOwnerProcessID", wt.DWORD), ("tpDeltaPri", wt.LONG), ("tpBasePri", wt.LONG)]

k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.Thread32First.restype = wt.BOOL
k32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.POINTER(THREADENTRY32)]
k32.Thread32Next.restype = wt.BOOL
k32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.POINTER(THREADENTRY32)]

snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
te = THREADENTRY32()
te.dwSize = ctypes.sizeof(te)
tids = []
if k32.Thread32First(snap, ctypes.byref(te)):
    while True:
        if te.dwOwnerProcessID == GAME_PID:
            tids.append(te.th32ThreadID)
        if not k32.Thread32Next(snap, ctypes.byref(te)):
            break
k32.CloseHandle(snap)
print(f"game threads: {tids}")

# ---- per-thread: suspend, get rsp, scan stack ----
CTX_SIZE = 0x4D0
CTX_RSP_OFF = 0x98
CTX_FLAGS_OFF = 0x30
CTX_AMD64 = 0x100000 | 0x10  # CONTEXT_FULL-ish (CONTROL|INTEGER)

def get_rsp(th):
    ctx = ctypes.create_string_buffer(CTX_SIZE)
    struct.pack_into("<I", ctx, CTX_FLAGS_OFF, CTX_AMD64)
    if not k32.GetThreadContext(th, ctx):
        return None
    return struct.unpack_from("<Q", ctx, CTX_RSP_OFF)[0]

def looks_like_lstate(v):
    if not (HEAP_LO <= v <= HEAP_HI):
        return False
    d = rd(v, 0x48)
    if len(d) < 0x48:
        return False
    if d[8] != 8:  # tt == LUA_TTHREAD
        return False
    top, base, lG, ci = struct.unpack_from("<QQQQ", d, 0x28)
    if not (HEAP_LO <= base <= top <= HEAP_HI) or top - base > 0x20000:
        return False
    if not (HEAP_LO <= lG <= HEAP_HI) or not (HEAP_LO <= ci <= HEAP_HI):
        return False
    return True

lstate_hits = {}   # value -> list of (tid, rsp, stack_offset)
sus_ok = 0
for tid in tids:
    th = k32.OpenThread(THREAD_SUSPEND_RESUME_GETCONTEXT, False, tid)
    if not th:
        print(f"  tid {tid}: open failed")
        continue
    prev = k32.SuspendThread(th)
    if prev == 0xFFFFFFFF:
        print(f"  tid {tid}: suspend denied")
        k32.CloseHandle(th)
        continue
    sus_ok += 1
    rsp = get_rsp(th)
    time.sleep(0.02)
    k32.ResumeThread(th)
    if not rsp:
        print(f"  tid {tid}: no rsp")
        k32.CloseHandle(th)
        continue
    # read stack: rsp .. rsp+128KB
    SZ = 0x20000
    data = rd(rsp, SZ)
    if len(data) < 0x48:
        print(f"  tid {tid}: rsp={rsp:#x} stack read {len(data)}B")
        continue
    u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
    n_hit = 0
    for j, v in enumerate(u):
        v = int(v)
        if looks_like_lstate(v):
            lstate_hits.setdefault(v, []).append((tid, rsp, int(j) * 8))
            n_hit += 1
    print(f"  tid {tid}: rsp={rsp:#x} stack={len(data)//1024}KB lstate-hits={n_hit}")
    k32.CloseHandle(th)

print(f"\nsuspended {sus_ok}/{len(tids)} threads")
print(f"distinct lua_State on stacks: {len(lstate_hits)}")
for v, locs in lstate_hits.items():
    tids_hit = sorted(set(l[0] for l in locs))
    print(f"  L={v:#x} on threads {tids_hit} ({len(locs)} stack slots)")

if lstate_hits:
    json.dump({hex(v): [[t, hex(r), o] for t, r, o in locs] for v, locs in lstate_hits.items()},
              open(r"D:\tdsh\wow\tools\stack_lstate.json", "w"), indent=1)
    print("saved stack_lstate.json")
