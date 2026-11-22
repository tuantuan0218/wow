"""hp_lock.py - interactive hp address locker (Cheat-Engine style narrowing)

Usage (I run these as you report values):
  python hp_lock.py init 1523      # scan for value, create candidate set
  python hp_lock.py narrow 1545    # intersect: addresses now == 1545
  python hp_lock.py narrow 1621    # repeat until few addresses remain
  python hp_lock.py status         # show current set

State file: tools/hp_lock_state.json (candidate address list)
"""
import ctypes, ctypes.wintypes as wt, struct, sys, json, os
import numpy as np

BASE = 0x7ff7c5a80000
PID = 28556  # update if game restarts
STATE = os.path.join(os.path.dirname(__file__), "hp_lock_state.json")
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]

def regions():
    out = []
    addr = 0
    mbi = MBI()
    while addr < 0x7FFFFFEFFFF:
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base = mbi.BaseAddress or addr
        if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x40):
            out.append((base, min(mbi.RegionSize, 0x4000000)))
        addr = base + max(mbi.RegionSize, 0x1000)
    return out

def scan_value(v):
    out = []
    f64 = struct.pack('<d', float(v))
    for base, size in regions():
        data = rd(base, size)
        if len(data) < 8:
            continue
        u = np.frombuffer(data[:len(data) - (len(data) % 4)], dtype=np.uint32)
        for k in np.nonzero(u == v)[0]:
            out.append(base + int(k) * 4)
        i = data.find(f64)
        while i >= 0:
            out.append(base + i)
            i = data.find(f64, i + 1)
    return out

def check_set(addrs, v):
    """addresses whose current value == v (u32 or f64)"""
    keep = []
    f64 = struct.pack('<d', float(v))
    for a in addrs:
        d = rd(a, 8)
        if len(d) >= 4 and struct.unpack('<I', d[:4])[0] == v:
            keep.append(a)
        elif len(d) == 8 and d == f64:
            keep.append(a)
    return keep

def load():
    if os.path.exists(STATE):
        return [int(a, 16) for a in json.load(open(STATE))]
    return None

def save(addrs, history):
    json.dump({"addrs": [hex(a) for a in addrs], "history": history},
              open(STATE, "w"), indent=1)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"history": []}
    hist = state.get("history", [])
    if cmd == "init" and len(sys.argv) > 2:
        v = int(sys.argv[2])
        addrs = scan_value(v)
        hist.append({"cmd": "init", "value": v, "count": len(addrs)})
        save(addrs, hist)
        print(f"init: {len(addrs)} addresses == {v}")
    elif cmd == "narrow" and len(sys.argv) > 2:
        v = int(sys.argv[2])
        cur = [int(a, 16) for a in state["addrs"]]
        keep = check_set(cur, v)
        hist.append({"cmd": "narrow", "value": v, "from": len(cur), "to": len(keep)})
        save(keep, hist)
        print(f"narrow: {len(cur)} -> {len(keep)} (value {v})")
        for a in keep[:20]:
            print(f"   {a:#x}")
    elif cmd == "status":
        cur = state.get("addrs", [])
        print(f"candidates: {len(cur)}")
        print(f"history: {hist}")
        for a in [int(x, 16) for x in cur][:20]:
            d = rd(a, 4)
            v = struct.unpack("<I", d)[0] if len(d) == 4 else None
            print(f"   {a:#x} = {v}")
    else:
        print(__doc__)
