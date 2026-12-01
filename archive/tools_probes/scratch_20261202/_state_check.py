import ctypes, struct, time, sys
k32 = ctypes.windll.kernel32
PID = 15752
BASE = 0x7ff7bff20000
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)

h = k32.OpenProcess(0x0410, False, PID)
if not h:
    print('OpenProcess fail'); sys.exit(1)
# EnumProcessModulesEx to verify BASE
psapi = ctypes.windll.psapi
arr = (ctypes.c_void_p * 1024)()
need = ctypes.c_ulong()
psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(need), 3)
mods = [arr[i] for i in range(min(need.value // 8, 1024))]
print('BASE match:', hex(mods[0]) if mods else None)

def rd(va, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return None
    return buf.raw[:got.value]
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if d else 0
def b1(va):
    d = rd(va, 1)
    return d[0] if d else 0

def find_L():
    for rva in L_ANCHOR_RVAS:
        cand = q(BASE + rva)
        if not (0x100000000 < cand < 0x800000000000):
            continue
        gt = q(cand + 0x90)
        if not (0x100000000 < gt < 0x800000000000):
            continue
        if b1(gt + 0x10) == 5:
            return cand
    return None

L = find_L()
print('L:', hex(L) if L else None)
if not L: sys.exit(0)

# Lua activity: sample top/ci at 8Hz for 4s
prev = None; changes = 0; n = 0
t0 = time.time()
while time.time() - t0 < 4.0:
    top = q(L + 0x28); ci = q(L + 0x40)
    cur = (top, ci)
    if prev is not None and cur != prev:
        changes += 1
    prev = cur; n += 1
    time.sleep(0.125)
print(f'lua_activity: {changes} changes / {n} samples / 4s (~{changes/4:.1f}/s)')

def has(name):
    gt = q(L + 0x90)
    node = q(gt + 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk + 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        if nb and nb.split(b'\x00')[0] == name:
            return True
    return False

for nm in (b'SlashCmdList', b'UnitHealth', b'CastSpellByID'):
    print(nm.decode(), has(nm))
d = rd(BASE + 0x62a0be8, 4)
print('0x62a0be8:', struct.unpack('<I', d)[0] if d else 'read-fail')
