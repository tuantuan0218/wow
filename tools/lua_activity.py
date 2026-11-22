import ctypes, ctypes.wintypes as wt, struct, time
import numpy as np

BASE = 0x7ff778000000
GAME_PID = 20812
# lapi.c region + lvm region return-address windows
LAPI_LO, LAPI_HI = BASE + 0x40a6b10, BASE + 0x40aa800
LVM_LO, LVM_HI = BASE + 0x40a5000, BASE + 0x40a6b10
LD_LO, LD_HI = BASE + 0x40aa800, BASE + 0x40b8000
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

for rnd in range(6):
    tids = enum_tids()
    lapi_frames = []
    lvm_frames = []
    for tid in tids:
        th = k32.OpenThread(0x001A, False, tid)
        if not th:
            continue
        if k32.SuspendThread(th) == 0xFFFFFFFF:
            k32.CloseHandle(th)
            continue
        ctx = ctypes.create_string_buffer(0x4D0)
        struct.pack_into("<I", ctx, 0x30, 0x100010)
        rsp = None
        if k32.GetThreadContext(th, ctx):
            rsp = struct.unpack_from("<Q", ctx, 0x98)[0]
        k32.ResumeThread(th)
        if not rsp or rsp < 0x10000 or rsp > 0x7FFFFFFFFFFF:
            continue
        data = rd(rsp, 0x8000)  # 32KB of stack
        if not data:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 8)], dtype=np.uint64)
        for j, v in enumerate(u):
            if LAPI_LO <= v < LAPI_HI:
                lapi_frames.append((tid, rsp + int(j) * 8, int(v) - BASE))
            elif LD_LO <= v < LD_HI:
                lapi_frames.append((tid, rsp + int(j) * 8, int(v) - BASE))
    print(f"round {rnd+1}/6: lua-frames on stacks = {len(lapi_frames)}", flush=True)
    for tid, slot, rva in lapi_frames[:8]:
        print(f"   tid {tid} stack {slot:#x} ret->rva {rva:#x}")
    if lapi_frames:
        break
    time.sleep(1.0)
