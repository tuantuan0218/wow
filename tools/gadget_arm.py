# -*- coding: utf-8 -*-
# gadget_arm.py <pid> — 校验器旁路实弹测试（gadget 路线）
# 链路：全内存扫 UnitHealth c.f(rva 0x1fa7b50) 定闭包 →
#   ① WPM .data 槽(0x62a7480) = 真 c.f（种 orig）
#   ② inject12 probe16 + shm arm 槽（存 orig、写 T0）
#   ③ WPM 闭包 c.f = gadget(BASE+0x245eafb, jmp [.data槽])
#   ④ 看 shm tap 计数：增长且游戏不崩 = 校验器旁路成立
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, subprocess
import numpy as np

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 32116
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff6e6000000
CF_RVA = 0x1fa7b50          # UnitHealth c.f（跨启动稳定）
GADGET_RVA = 0x245eafb      # jmp qword [rip+...] -> .data 槽（空槽）
DATA_SLOT_RVA = 0x62a7480   # gadget 的跳转目标槽（当前 NULL）

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t]
h = k32.OpenProcess(0x0438, False, PID)
assert h, 'OpenProcess fail'

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def wr(va, data):
    return bool(k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), None))

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# ---- 1) 全内存扫 c.f 值 → UnitHealth 闭包 ----
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    b = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((b, mbi.RegionSize))
    addr = b + max(mbi.RegionSize, 0x1000)
print(f'[*] {len(regions)} committed regions, scanning for c.f={hex(BASE+CF_RVA)}...')

CF = BASE + CF_RVA
closures = []
CH = 16 * 1024 * 1024
for rb, rs in regions:
    off = 0
    while off < rs:
        n = min(CH, rs - off)
        data = rd(rb + off, n)
        if not data:
            off += n; continue
        cnt = (len(data) // 8) * 8
        arr = np.frombuffer(data[:cnt], dtype='<u8')
        idx = np.nonzero(arr == CF)[0]
        for i in idx:
            closures.append(rb + off + int(i) * 8)
        off += n
print(f'[+] c.f 值命中 {len(closures)} 处:', [hex(x) for x in closures])

# 验证：hit-0x30 应为 tt=6 的闭包对象
good = []
for hit in closures:
    clo = hit - 0x30
    tt = rd(clo + 0x10, 1)
    if tt and tt[0] == 6:
        good.append(clo)
print(f'[+] 闭包验证通过(tt=6): {[hex(x) for x in good]}')
if not good:
    sys.exit('no valid closure, abort')

# ---- 2) 种 orig：.data 槽 = 真 c.f（本来就是 CF，NULL 槽写 CF）----
ok = wr(BASE + DATA_SLOT_RVA, struct.pack('<Q', CF))
print(f'[+] 种 orig: .data 槽 {hex(BASE+DATA_SLOT_RVA)} = {hex(CF)} ->', ok)
print('    回读:', hex(q(BASE + DATA_SLOT_RVA)))

# ---- 3) 注入 probe16 并 arm 该槽 ----
r = subprocess.run(['python', '-u', 'inject12.py', str(PID), 'D:/tdsh/wow/tools/lua_probe16.dll'],
                   capture_output=True, text=True)
print(r.stdout[-400:])
if 'STEALTH READY' not in r.stdout:
    sys.exit('inject failed')
st = json.load(open('probe12_state.json'))
SHM = int(st['shm'], 16)
mf = k32.OpenFileMappingW(0xF001F, False, None)  # 占位；直接用 shm VA（已在进程内）
# shm 是进程内 VirtualAllocEx 的 VA，外部直接 RPM/WPM 读写
def peek(fmt, off):
    d = rd(SHM + off, struct.calcsize(fmt))
    return struct.unpack_from(fmt, d)[0] if len(d) == struct.calcsize(fmt) else -1
def poke(data, off):
    wr(SHM + off, data)
def wait_done(timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = peek('<I', 0x28)
        if s in (2, 3):
            return s
        time.sleep(0.02)
    return -1

ENTRY = 0x100
poke(struct.pack('<Q', BASE + DATA_SLOT_RVA), 0x400)      # 槽 0 = .data 槽
poke(struct.pack('<i', 1), 0x18)                          # nslot=1
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 3), 0x10)                          # arm-multi
stc = wait_done()
print('[+] arm status =', stc, '| 槽0 orig =', hex(peek('<Q', 0x408)), '| 槽0 现值 =', hex(q(BASE + DATA_SLOT_RVA)))
if stc != 2:
    sys.exit('arm failed')

# ---- 4) 闭包 c.f -> gadget ----
for clo in good[:2]:
    ok = wr(clo + 0x30, struct.pack('<Q', BASE + GADGET_RVA))
    print(f'[+] c.f {hex(clo+0x30)} = gadget {hex(BASE+GADGET_RVA)} ->', ok, '| 回读', hex(q(clo + 0x30)))

# ---- 5) 观察 tap 计数 90s ----
print('[*] 观察 90s：计数增长且游戏存活 = 旁路成立')
last = 0
t0 = time.time()
while time.time() - t0 < 90:
    cnt = peek('<I', 0x400 + 0x10)
    if cnt != last and cnt >= 0:
        last = cnt
        n = peek('<i', 0x400 + 0x20)
        vals = []
        for j in range(min(max(n, 0), 3)):
            v, t, x = struct.unpack('<QQQ', rd(SHM + 0x400 + 0x30 + j * 24, 24))
            vals.append('v=%s tt=%d' % (struct.unpack('<d', struct.pack('<Q', v))[0], t))
        print('[%4ds] tap#%d ret=%d %s' % (time.time() - t0, cnt, peek('<i', 0x400 + 0x18), ' | '.join(vals)), flush=True)
    time.sleep(0.2)
print('[*] done. 总 tap 数:', last)
# 收尾：恢复 c.f（gadget 槽经 cmd4 还原为 orig）
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 4), 0x10)
print('[+] disarm status =', wait_done())
for clo in good[:2]:
    wr(clo + 0x30, struct.pack('<Q', CF))
print('[+] c.f 已还原')
