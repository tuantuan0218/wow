# -*- coding: utf-8 -*-
# _key_strfind_probe.py — 验证 PostMessage 按键是否会驱动 strfind（Lua 活动）
# 用法: python _key_strfind_probe.py <pid>
# 原理：短时 patch strfind c.f → gadget → 页计数，发各种按键，看 count 是否增长
import ctypes, ctypes.wintypes as wt, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])

src = open('flash_tap.py', encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
sys.argv = ['flash_tap.py', str(PID), 'scan']
exec(head, ns)
L = ns['find_L']()
ns['L'] = L
BASE, rd, q, wpq, wpm, k32, h = (ns['BASE'], ns['rd'], ns['q'], ns['wpq'],
                                 ns['wpm'], ns['k32'], ns['h'])
print(f'L={L:#x} BASE={BASE:#x}')

# slot1 与 gadget
g1 = ns['find_gadget1']()
SLOT1 = BASE + 0x874a708
orig_slot1 = q(SLOT1)
print(f'gadget={g1:#x} slot1_orig={orig_slot1:#x}')

cands = ns['walk_gt_all'](b'strfind')
print(f'strfind 闭包 ×{len(cands)}')
if not cands:
    sys.exit('无 strfind')

# 分配页 + shellcode
code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
sc = ns['build_shellcode_v4'](code_page)
wpm(code_page, sc)
CB = code_page + 0x200
wpm(CB, b'\x00' * 0x60)
print(f'page={code_page:#x}')

v, cf = cands[0]
orig = q(v + 0x30)
# patch：slot1→页, cb+0x48=orig(透传), c.f→gadget
wpq(SLOT1, code_page)
wpq(CB + 0x48, orig)
wpq(v + 0x30, g1)
print('已 patch，开始发键…')

# 发键：开窗口
u32 = ctypes.WinDLL('user32')
hwnds = []
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cbh(hw, lp):
    p = wt.DWORD(0); u32.GetWindowThreadProcessId(hw, ctypes.byref(p))
    if p.value == PID and u32.IsWindowVisible(hw):
        hwnds.append((u32.GetWindowTextLengthW(hw), hw))
    return True
u32.EnumWindows(cbh, 0)
hwnd = max(hwnds)[1]
print(f'hwnd={hwnd:#x}')

WM_KEYDOWN, WM_KEYUP = 0x100, 0x101
def key(vk, scan):
    lp = (scan << 16) | 1
    u32.PostMessageW(hwnd, WM_KEYDOWN, vk, lp)
    time.sleep(0.02)
    u32.PostMessageW(hwnd, WM_KEYUP, vk, lp | 0xC0000000)

try:
    for phase in range(6):
        c0 = q(CB)
        # 发一批键：B(背包) 0x30, C(角色) 0x43, Enter+转义
        for vk, sc in [(0x42, 0x30), (0x43, 0x2E), (0x50, 0x19)]:
            key(vk, sc)
            time.sleep(0.15)
        time.sleep(0.5)
        c1 = q(CB)
        print(f'[phase {phase}] count {c0} -> {c1} (delta {c1-c0})', flush=True)
        if c1 > 0:
            print('*** strfind 命中！按键能驱动 Lua 活动 ***')
            break
finally:
    # 还原
    wpq(v + 0x30, orig)
    wpq(SLOT1, orig_slot1)
    print('已还原')