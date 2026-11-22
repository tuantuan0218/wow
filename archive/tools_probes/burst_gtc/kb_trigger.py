# -*- coding: utf-8 -*-
# kb_trigger.py - drive the game window via PostMessage to execute /run command.
import ctypes, ctypes.wintypes as wt, struct, json, time

PID = 30436
CMD = '/run print(UnitHealth("player"))'

user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

# find main window of pid
wins = []
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(hwnd, lp):
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == PID and user32.IsWindowVisible(hwnd):
        ln = user32.GetWindowTextLengthW(hwnd)
        if ln > 0:
            wins.append(hwnd)
    return True
user32.EnumWindows(WNDENUMPROC(cb), 0)
print('windows:', wins)
assert wins, 'no window'
hwnd = wins[0]

user32.SetForegroundWindow(hwnd)
time.sleep(0.5)

VK_RETURN = 0x0D

def post_key(vk):
    scan = user32.MapVirtualKeyW(vk, 0)
    lp = (scan << 16) | 1
    user32.PostMessageW(hwnd, 0x0100, vk, lp)   # WM_KEYDOWN
    time.sleep(0.03)
    user32.PostMessageW(hwnd, 0x0101, vk, lp | 0xC0000000)  # WM_KEYUP
    time.sleep(0.03)

# open chat
post_key(VK_RETURN)
time.sleep(0.4)
# type command via WM_CHAR
for ch in CMD:
    user32.PostMessageW(hwnd, 0x0102, ord(ch), 0)  # WM_CHAR
    time.sleep(0.02)
time.sleep(0.3)
# send
post_key(VK_RETURN)
print('[+] command posted:', CMD)
time.sleep(2)

# check taps (probe16 shm + probe14 shm)
st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
SHM = int(st12['shm'], 16)
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

print('probe16 hookhb:', struct.unpack('<I', rd(SHM + 0x0C, 4))[0])
for i in range(7):
    cnt = struct.unpack('<I', rd(SHM + 0x400 + i * 0x100 + 0x10, 4))[0]
    n = struct.unpack('<i', rd(SHM + 0x400 + i * 0x100 + 0x20, 4))[0]
    if cnt:
        print('slot%d taps=%d n=%d' % (i, cnt, n))
        for j in range(min(n, 3)):
            v, tt, x = struct.unpack('<QQQ', rd(SHM + 0x400 + i * 0x100 + 0x30 + j * 24, 24))
            f = struct.unpack('<d', struct.pack('<Q', v))[0]
            print('   v=%.1f raw=0x%x tt=%d extra=0x%x' % (f, v, tt, x))
