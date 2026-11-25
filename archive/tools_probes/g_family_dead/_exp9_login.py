# -*- coding: utf-8 -*-
# _exp9_login.py — 选人界面 PostMessage Enter 进世界，然后轮询 CastSpellByID 闭包出现
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])

user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0
def b1(va, off=0):
    d = rd(va + off, 1)
    return d[0] if d else None

hwnd = user32.FindWindowW(None, '魔兽世界')
assert hwnd, '游戏窗口未找到'
print(f'hwnd={hwnd:#x}')

WM_KEYDOWN, WM_KEYUP, WM_CHAR = 0x100, 0x101, 0x102
VK_RETURN = 0x0D
for _ in range(3):
    user32.PostMessageW(hwnd, WM_KEYDOWN, VK_RETURN, 0x001C0001)
    time.sleep(0.05)
    user32.PostMessageW(hwnd, WM_KEYUP, VK_RETURN, 0xC01C0001)
    time.sleep(0.5)
print('[+] Enter 已发送，等待进世界（轮询 CastSpellByID 闭包，最长 120s）…')

L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
def find_L():
    for rva in L_ANCHOR_RVAS:
        cand = q(BASE + rva)
        if 0x100000000 < cand < 0x800000000000:
            gt = q(cand + 0x90)
            if 0x100000000 < gt < 0x800000000000 and b1(gt + 0x10) == 5:
                return cand
    return None

def cast_count():
    L = find_L()
    if not L: return 0, None
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    cnt = 0
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000): continue
        if b1(kptr + 0x10) not in (4, 20): continue
        if rd(kptr + 0x20, 32).split(b'\x00')[0] != b'CastSpellByID': continue
        if b1(nk + 8) != 6: continue
        cnt += 1
    return cnt, L

t0 = time.time()
while time.time() - t0 < 120:
    c, L = cast_count()
    if c > 0:
        print(f'[OK] 已进世界: CastSpellByID ×{c}  L={L:#x}  用时 {time.time()-t0:.0f}s')
        sys.exit(0)
    time.sleep(3)
print('[!] 120s 未进世界（Enter 无效，需人工登录）')
