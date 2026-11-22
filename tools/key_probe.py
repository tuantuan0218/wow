# -*- coding: utf-8 -*-
# key_probe.py <key> - PostMessage 按键 + aura_data 前后对比判定（用 aura_reader 框架判定键位）
# 判据：按键前后 aura 列表新增/条目 slot/addr 跳变 = 该键影响
import ctypes, ctypes.wintypes as wt, struct, time, json, sys

user32 = ctypes.WinDLL('user32')

hwnds = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def cb(hwnd, lparam):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == 22312 and user32.IsWindowVisible(hwnd):
        buf = ctypes.create_unicode_buffer(64)
        user32.GetWindowTextW(hwnd, buf, 64)
        if buf.value:
            hwnds.append(hwnd)
    return True
user32.EnumWindows(cb, 0)
hwnd = hwnds[0]

VKMAP = {'1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34, '5': 0x35, '6': 0x36, '7': 0x37,
         '8': 0x38, '9': 0x39, '0': 0x30, '-': 0xBD, '=': 0xBB,
         'R': 0x52, 'T': 0x54, 'F': 0x46, 'G': 0x47, 'V': 0x56, '`': 0xC0,
         '[': 0xDB, ']': 0xDD, '\\': 0xDC, ';': 0xBA, "'": 0xDE, ',': 0xBC,
         '.': 0xBE, '/': 0xBF}
SCANS = {'1': 0x02, '2': 0x03, '3': 0x04, '4': 0x05, '5': 0x06, '6': 0x07, '7': 0x08,
         '8': 0x09, '9': 0x0A, '0': 0x0B, '-': 0x0C, '=': 0x0D,
         'R': 0x13, 'T': 0x14, 'F': 0x21, 'G': 0x22, 'V': 0x2F, '`': 0x29,
         '[': 0x1A, ']': 0x1B, '\\': 0x2B, ';': 0x27, "'": 0x28, ',': 0x33,
         '.': 0x34, '/': 0x35}

def press(key, mods=()):
    MODS = {'alt': 0x12, 'shift': 0x10, 'ctrl': 0x11}
    for m in mods:
        user32.PostMessageW(hwnd, 0x0100, MODS[m], 1 | (1 << 30))
    vk = VKMAP[key.upper()]
    sc = SCANS[key.upper()] << 16
    user32.PostMessageW(hwnd, 0x0100, vk, 1 | sc | (1 << 30))
    time.sleep(0.06)
    user32.PostMessageW(hwnd, 0x0101, vk, 1 | sc | (1 << 31))
    for m in mods:
        user32.PostMessageW(hwnd, 0x0101, MODS[m], 1 | (1 << 30) | (1 << 31))

def read_auras():
    try:
        d = json.load(open(r"D:\tdsh\wow\tools\aura_data.json", encoding='utf-8'))
        if time.time() - d['ts'] > 3:
            return None  # 数据陈旧
        return d
    except Exception:
        return None

def fingerprint():
    d = read_auras()
    if not d: return None
    return tuple(sorted((a['spellId'], a.get('slot'), a.get('addr')) for a in d['auras']))

if __name__ == '__main__':
    key = sys.argv[1]
    mods = [m for m in sys.argv[2].split('+') if m] if len(sys.argv) > 2 else []
    before = fingerprint()
    for i in range(4):
        before = fingerprint() or before
        time.sleep(0.5)
    print(f'before: {before}')
    press(key, mods)
    print(f'pressed {("+".join(mods)+"+") if mods else ""}{key}')
    changes = None
    for t in range(10):
        time.sleep(0.5)
        after = fingerprint()
        if after and after != before:
            changes = after
            print(f'CHANGED at t+{(t+1)*0.5:.1f}s: {after}')
            break
    if not changes:
        print('no change')
