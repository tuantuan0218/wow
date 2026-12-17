# -*- coding: utf-8 -*-
# /script 触发器（闪修 tap 的按需触发通道）
# 流程：白屏门控（等世界渲染）→ 打字回环自检（/script XXProbeYY=1337 → gt 读回）
#   → tap 连发：聊天框预输入 '/script UnitHealth("player")' → 闪修 patch+flag（毫秒窗）
#   → 回车执行 → precall UnitHealth 命中 tap → 嵌套 luaD_call 施法 → 透传还原
# 依赖：tools/flash_tap.py（build_shellcode_v3）；客户端输入管线必须健康。
import subprocess, sys, time, json, ctypes, ctypes.wintypes as wt, struct, os

PY = sys.executable
TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flash_tap.py')
PID = int(sys.argv[1])

def alive():
    k32 = ctypes.WinDLL('kernel32')
    k32.OpenProcess.restype = ctypes.c_void_p
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, PID)
    if not hh:
        return False
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259

u32 = ctypes.WinDLL('user32')

def get_hwnd():
    hwnds = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == PID and u32.IsWindowVisible(h):
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            hwnds.append((h, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumWindows(cb, 0)
    return max(hwnds, key=lambda x: x[1] * x[2])[0] if hwnds else None

def key(vk, shift=False):
    sc = u32.MapVirtualKeyW(vk, 0)   # 必须带真实扫描码（scancode=0 被 WoW 输入层忽略）
    if shift:
        u32.keybd_event(0x10, 0, 0, 0)
        time.sleep(0.01)
    u32.keybd_event(vk, sc, 0, 0)
    u32.keybd_event(vk, sc, 2, 0)
    if shift:
        u32.keybd_event(0x10, 0, 2, 0)
    time.sleep(0.03)

def type_cmd(cmd):
    SH = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ("_')
    VK = {'/': 0xBF, ' ': 0x20, '(': 0x39, ')': 0x30, '"': 0xDE, '-': 0xBD, '=': 0xBB}
    for ch in cmd:
        vk = VK.get(ch) or ord(ch.upper())
        key(vk, shift=ch in SH)

def enter_world():
    hwnd = get_hwnd()
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.6)
    for i in range(4):
        key(0x0D)
        time.sleep(3)
    print('[+] enters sent')

def white_ratio():
    g32 = ctypes.WinDLL('gdi32')
    hwnd = get_hwnd()
    if not hwnd:
        return 1.0
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    w, hh = r.right - r.left, r.bottom - r.top
    if w <= 0 or hh <= 0:
        return 1.0
    hdc = u32.GetWindowDC(hwnd); mem = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, hh); g32.SelectObject(mem, bmp)
    g32.BitBlt(mem, 0, 0, w, hh, hdc, 0, 0, 0x00CC0020)
    class BMIH(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG), ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD), ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
    bmi = BMIH(ctypes.sizeof(BMIH), w, -hh, 1, 24, 0, 0, 0, 0, 0, 0)
    row = ((w * 3 + 3) // 4) * 4
    buf = ctypes.create_string_buffer(row * hh)
    g32.GetDIBits(mem, bmp, 0, hh, buf, ctypes.byref(bmi), 0)
    data = buf.raw
    white = 0; total = 0
    for y in range(0, hh, 8):
        for x in range(0, w, 8):
            o = y * row + x * 3
            total += 1
            if data[o] > 0xE0 and data[o + 1] > 0xE0 and data[o + 2] > 0xE0:
                white += 1
    return white / max(total, 1)

enter_world()
print('=== 门控1：世界渲染 ===')
hot = False
t0 = time.time()
while time.time() - t0 < 150:
    r = white_ratio()
    print(f'  white={r:.2f} t={time.time()-t0:.0f}s')
    if r < 0.5:
        hot = True
        break
    time.sleep(4)
if not hot:
    print('[!!] 始终白屏'); sys.exit(3)
time.sleep(8)

# ---- flash_tap 能力 ----
src = open(TOOL, encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
exec(head, ns)

print('=== 门控2：/script 打字回环 ===')
PROBE = 'XXProbeYY'
found = None
for typing_attempt in range(3):
    hwnd = get_hwnd()
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    key(0x1B)
    time.sleep(0.3)
    key(0x0D)
    time.sleep(0.4)
    type_cmd('/script ' + PROBE + '=1337')
    time.sleep(0.3)
    key(0x0D)
    time.sleep(1.2)
    L2 = ns['find_L']()
    ns['L'] = L2
    gt = ns['q'](L2 + 0x90)
    node = ns['q'](gt, 0x28)
    for i in range(1 << 18):
        nk = node + i * 48
        b = ns['rd'](nk, 48)
        if len(b) < 48:
            break
        kptr = struct.unpack_from('<Q', b, 24)[0]
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        t = ns['rd'](kptr + 0x10, 1)
        if not t or t[0] not in (4, 20):
            continue
        nm = ns['rd'](kptr + 0x20, 48).split(b'\x00')[0]
        if nm == PROBE.encode():
            val = struct.unpack_from('<Q', b, 0)[0]
            tt = b[8]
            found = (val, tt)
            break
    if found:
        break
    print(f'  [{typing_attempt+1}] 未读回，重试…')
if not found:
    print('[!!] 打字回环失败：gt 无 XXProbeYY（/script 未执行或输入管线死亡）')
    sys.exit(4)
val, tt = found
print(f'[+] XXProbeYY: val={val:#x} tt={tt}')
if tt != 3:
    print('[!!] 类型不符'); sys.exit(4)
print('[+] 打字回环通过')

# ---- tap 连发 ----
uh = ns['walk_gt_all'](b'UnitHealth')
tap_clo, tap_orig_cf = uh[0]
cast = ns['walk_gt_all'](b'CastSpellByID')[0][0]
print(f'[+] tap={tap_clo:#x}(orig {tap_orig_cf:#x}) cast={cast:#x}')
h = ns['h']; k32 = ns['k32']
page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
build = ns['build_shellcode_v3']
sc = build(page, ns['BASE'] + ns['SETJMP_RVA'], ns['BASE'] + ns['LUA_D_CALL_RVA'])
ns['wpm'](page, sc)
ns['wpm'](page + ns['CB_OFF'], b'\x00' * 0x50)
cb = page + ns['CB_OFF']
def wpq2(va, v):
    ns['wpq'](va, v)
def qcb(off):
    d = ns['rd'](cb + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else -1

CMD = '/script UnitHealth("player")'
okn = 0
try:
    for n in range(5):
        hwnd = get_hwnd()
        u32.SetForegroundWindow(hwnd)
        time.sleep(0.3)
        key(0x1B)
        time.sleep(0.3)
        key(0x0D)
        time.sleep(0.4)
        type_cmd(CMD)
        # --- 闪修窗口（毫秒级）---
        argbits = struct.unpack('<Q', struct.pack('<d', 1006.0))[0]
        wpq2(cb + 0x10, cast)
        wpq2(cb + 0x18, argbits)
        wpq2(cb + 0x20, 0)
        wpq2(cb + 0x28, 0)
        wpq2(cb + 0x30, 0)
        wpq2(cb + 0x48, tap_orig_cf)
        cnt0 = qcb(0)
        ns['wpm'](cb + 8, b'\x01')
        t_patch = time.time()
        key(0x0D)                     # 执行 → precall UnitHealth → tap
        done = False
        t_wait = time.time()
        while time.time() - t_wait < 2.0:
            if qcb(0x20) == 1:
                done = True
                break
            if not alive():
                print('[!!] 死亡'); sys.exit(2)
            time.sleep(0.02)
        err = qcb(0x28)
        stage = qcb(0x30)
        cnt1 = qcb(0)
        wpq2(tap_clo + 0x30, tap_orig_cf)   # 立即还原 c.f
        dt = (time.time() - t_patch) * 1000
        print(f'--- 命令{n+1}: done={done} errcode={err:#x} stage={stage:#x} cntΔ={cnt1-cnt0} 窗口{dt:.0f}ms ---')
        if done:
            okn += 1
        key(0x1B)
        time.sleep(8)
        if not alive():
            sys.exit(2)
    print(f'[?] 连发 {okn}/5 命中, alive={alive()}')
finally:
    wpq2(tap_clo + 0x30, tap_orig_cf)
    print('[+] c.f 已还原')

t0 = time.time()
while time.time() - t0 < 300:
    time.sleep(15)
    if not alive():
        print(f'[!!] 存活观察死亡 @t={time.time()-t0:.0f}s')
        sys.exit(2)
    print(f'  t={time.time()-t0:.0f}s alive')
print(f'[DONE] 验收: {okn}/5 命中, 5 分钟存活')
