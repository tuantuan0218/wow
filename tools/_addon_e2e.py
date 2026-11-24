# -*- coding: utf-8 -*-
# addon 触发 e2e 编排器（前提：FlashTapDriver 已加载、角色已进世界）
# 流程（黄金窗 ~2 分钟纪律）：
#   1) 找 CastSpellByID 闭包
#   2) 首发验证：arm → call 1006 → disarm → errcode 归因
#   3) 存活 60s 快检
#   4) 连发 5 命令（各自独立 arm/disarm，间隔 10s）
#   5) 存活 5 分钟观察 → 验收结论
import subprocess, sys, time, os, json

PID = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FLASH = os.path.join(HERE, 'flash_tap.py')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

os.chdir(HERE)  # flash_tap.py 的 STATE 落在 worktree tools/

def flash(*args, timeout=120):
    r = subprocess.run([PY, '-X', 'utf8', FLASH, PID, *args],
                       capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or '') + (r.stderr or '')
    print(out.rstrip())
    return r.returncode, out

def alive():
    payload = (
        "import ctypes,ctypes.wintypes as wt;"
        "k=ctypes.WinDLL('kernel32');k.OpenProcess.restype=ctypes.c_void_p;"
        "c=wt.DWORD(0);h=k.OpenProcess(0x0400,False," + PID + ");"
        "k.GetExitCodeProcess(h,ctypes.byref(c));"
        "print('ALIVE' if c.value==259 else 'DEAD '+hex(c.value))")
    r = subprocess.run([PY, '-X', 'utf8', '-c', payload],
                       capture_output=True, text=True, timeout=30)
    return (r.stdout or '').strip()

# --- 0) 进世界确认 + CastSpellByID 闭包 ---
src = open(FLASH, encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
exec(head, ns)
L = ns['find_L']()
assert L, 'L 不可寻址（未进世界）'
ns['L'] = L
cast_closures = ns['walk_gt_all'](b'CastSpellByID')
assert cast_closures, 'gt 无 CastSpellByID（未进世界）'
cast = cast_closures[0][0]
print(f'[+] L={L:#x} CastSpellByID={cast:#x}')
st = alive()
print(f'[+] 进程状态: {st}')
if 'DEAD' in st:
    sys.exit(2)

# --- 1) 首发验证 ---
print('=== 首发: arm → call 1006 → disarm ===')
rc, out = flash('arm')
if rc != 0 or '[OK] arm 完成' not in out:
    print('[!!] arm 失败'); sys.exit(3)
rc, out = flash('call', '1006', f'{cast:x}')
first_ok = '[OK] 通道完成' in out
first_err = ''
if first_ok:
    for ln in out.splitlines():
        if '通道完成' in ln:
            first_err = ln
flash('disarm')
print(f'[首发结果] {first_err or "未命中"}')
st = alive()
print(f'[+] 进程状态: {st}')
if 'DEAD' in st:
    print('[!!] 首发后死亡'); sys.exit(2)

# --- 2) 60s 快检 ---
print('=== 60s 存活快检 ===')
for i in range(6):
    time.sleep(10)
    st = alive()
    if 'DEAD' in st:
        print(f'[!!] 快检死亡 @10s×{i+1}'); sys.exit(2)
    print(f'  {10*(i+1)}s {st}')

# --- 3) 连发 5 命令 ---
print('=== 连发 5 命令（arm/disarm 独立，间隔 10s）===')
okn = 0
for n in range(5):
    rc, out = flash('arm')
    if rc != 0 or '[OK] arm 完成' not in out:
        print(f'[!!] 第{n+1}发 arm 失败'); break
    rc, out = flash('call', '1006', f'{cast:x}')
    if '[OK] 通道完成' in out:
        okn += 1
    flash('disarm')
    st = alive()
    print(f'--- 第{n+1}发完成 {st} ---')
    if 'DEAD' in st:
        print(f'[!!] 第{n+1}发后死亡'); sys.exit(2)
    if n < 4:
        time.sleep(10)
print(f'[?] 连发命中 {okn}/5')

# --- 4) 5 分钟存活观察 ---
print('=== 5 分钟存活观察 ===')
t0 = time.time()
while time.time() - t0 < 300:
    time.sleep(15)
    st = alive()
    if 'DEAD' in st:
        print(f'[!!] 存活观察死亡 @t={time.time()-t0:.0f}s')
        sys.exit(2)
    print(f'  t={time.time()-t0:.0f}s {st}')
print(f'[DONE] 验收: 首发={"OK" if first_ok else "MISS"} 连发{okn}/5 存活5分钟 ✓')
