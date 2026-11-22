# -*- coding: utf-8 -*-
# kb_trigger2.py - SendInput hardware-level keystrokes to run a /run command.
import ctypes, ctypes.wintypes as wt, struct, json, time

PID = 30436
CMD = '/run print(UnitHealth("player"))'
user32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

wins = []
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(hwnd, lp):
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == PID and user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
        wins.append(hwnd)
    return True
user32.EnumWindows(WNDENUMPROC(cb), 0)
print('windows:', wins)
hwnd = wins[0]

# force foreground
fg = user32.GetForegroundWindow()
cur_tid = k32.GetCurrentThreadId()
fg_tid = user32.GetWindowThreadProcessId(fg, None)
tgt_tid = user32.GetWindowThreadProcessId(hwnd, None)
user32.AttachThreadInput(cur_tid, fg_tid, True)
user32.SetForegroundWindow(hwnd)
user32.AttachThreadInput(cur_tid, fg_tid, False)
time.sleep(0.6)
print('foreground is now:', user32.GetForegroundWindow(), 'want', hwnd)

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD),
                ('time', wt.DWORD), ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong))]
class INPUT(ctypes.Structure):
    _fields_ = [('type', wt.DWORD), ('ki', KEYBDINPUT)]

def send_vk(vk, down=True):
    flags = 0 if down else 2
    inp = INPUT(1, KEYBDINPUT(vk, 0, flags, 0, None))
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

def press(vk):
    send_vk(vk, True)
    time.sleep(0.03)
    send_vk(vk, False)
    time.sleep(0.03)

def send_char(ch):
    vk = user32.VkKeyScanW(ord(ch)) & 0xFF
    shift = (user32.VkKeyScanW(ord(ch)) >> 8) & 1
    if shift:
        send_vk(0x10, True)
    send_vk(vk, True)
    time.sleep(0.015)
    send_vk(vk, False)
    if shift:
        send_vk(0x10, False)
    time.sleep(0.015)

press(0x0D)  # Enter -> open chat
time.sleep(0.5)
for ch in CMD:
    send_char(ch)
time.sleep(0.3)
press(0x0D)  # send
print('[+] SendInput done')
time.sleep(2)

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
