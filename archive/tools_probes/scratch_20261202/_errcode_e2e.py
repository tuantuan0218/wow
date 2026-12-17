# -*- coding: utf-8 -*-
# _errcode_e2e.py — e2e 判别实验编排器（错误码判读）
#
# 背景：v4 偷梁换柱通道（flash_tap.py）调 CastSpellByID(1006) 与
# SitStandOrDescendStart() 都 stage=0x21 但无游戏内效果。怀疑真身入口的
# 「调用者验证」反篡改闸刀拒绝（返回地址在外部页）。错误码全局
# @BASE+0x62a0be8（dword，失败路径写 0x154/0x156）是判别读数点。
#
# 实验协议：
#   1. 外部写 0 清零 BASE+0x62a0be8（.data 可写，WPM 写 4 字节 0），读回验证 == 0
#   2. gt 走查拿目标闭包：CastSpellByID（取 c.f rva==0x6965e0 的 wrapper 版）
#      与 SitStandOrDescendStart
#   3. 依次：arm → call 1006 <cast_closure>（数据点 1）→ 读 E1 → 清零 →
#      call 0 <sit_closure>（数据点 2）→ 读 E2 → disarm
#   4. 打印判别读数汇总（不判读语义，只列原始值）
#
# 安全约束：
#   - 只允许对 BASE+0x62a0be8 这一个地址做写入（且只写 4 字节 0）
#   - 不得写 .text，不得注入，不得启停进程
#   - subprocess 只允许调 flash_tap.py 的 arm/call/disarm/status 四个子命令
#
# 用法：
#   python _errcode_e2e.py <pid> [--skip-sit] [--skip-cast]
import ctypes, ctypes.wintypes as wt, struct, sys, os, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PY = r'I:\Python314\python.exe'
TOOLS = r'D:\tdsh\wow\tools'
STATE = 'flash_tap_state.json'          # flash_tap.py 的 state（相对其 cwd=TOOLS）
ERRCODE_RVA = 0x62a0be8                 # 错误码全局 dword（失败路径写 0x154/0x156）
CAST_WRAPPER_CF_RVA = 0x6965e0          # CastSpellByID wrapper 版 c.f rva
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)

# ---- argv ----
_args = sys.argv[1:]
SKIP_SIT = '--skip-sit' in _args
SKIP_CAST = '--skip-cast' in _args
_pos = [x for x in _args if not x.startswith('--')]
if len(_pos) != 1:
    print('用法: python _errcode_e2e.py <pid> [--skip-sit] [--skip-cast]')
    sys.exit(1)
PID = int(_pos[0])
if SKIP_SIT and SKIP_CAST:
    print('[!] --skip-sit 与 --skip-cast 不能同时指定：至少要测一条路径')
    sys.exit(1)

# ---- 样板（复制自 flash_tap.py；其模块级执行 argv 驱动，不能 import）----
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    assert mods[0], 'EnumProcessModulesEx 空——进程已死？'
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()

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

def process_alive():
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, PID)
    if not hh:
        return False, 'no-handle'
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259, hex(code.value)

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

def walk_gt_all(name):
    """返回该名字的全部函数闭包 [(closure, cf), ...]（照抄 flash_tap.py）"""
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    want = name
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if nz != want:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    return res

# ---- 本实验专用：错误码读写（唯一允许的写入点）----

def read_errcode():
    d = rd(BASE + ERRCODE_RVA, 4)
    assert len(d) == 4, f'读错误码失败 @ {BASE + ERRCODE_RVA:#x}'
    return struct.unpack('<I', d)[0]

def clear_errcode(step):
    """外部写 0 清零 BASE+0x62a0be8（4 字节），读回验证 == 0。
    安全约束：本脚本唯一的进程写入点，且只写 4 字节 0。"""
    va = BASE + ERRCODE_RVA
    ok = k32.WriteProcessMemory(h, ctypes.c_void_p(va), b'\x00' * 4, 4, None)
    assert ok, f'{step}: WPM 清零失败 @ {va:#x}'
    val = read_errcode()
    assert val == 0, f'{step}: 清零后读回 {val:#x} != 0（.data 不可写？）'
    print(f'[+] {step}: 错误码已清零并验证（@ {va:#x}）')

# ---- 编排辅助 ----

def tap(*cmdargs):
    """subprocess 调 flash_tap.py（只允许 arm/call/disarm/status），输出透传给用户。
    注意 flash_tap.py 的 STATE 文件路径相对 cwd——统一设 cwd=TOOLS。"""
    sub = cmdargs[0]
    assert sub in ('arm', 'call', 'disarm', 'status'), f'非法子命令 {sub}'
    print(f'\n--- $ python flash_tap.py {PID} {" ".join(str(x) for x in cmdargs)} ---')
    r = subprocess.run([PY, 'flash_tap.py', str(PID)] + [str(x) for x in cmdargs],
                       cwd=TOOLS)
    return r.returncode

def ensure_alive(step, readings=''):
    alive, ec = process_alive()
    if not alive:
        print(f'[!!] {step}: 进程已死（退出码 {ec}）{readings}——立即终止实验')
        sys.exit(2)

def check_closure(nm, v, cf):
    """flash_tap call 的目标校验同款（tt=6 / isC=1 / c.f 在映像内 / wrapper nup>=1）。
    校验失败时打印诊断信息而不是崩溃。"""
    tt = b1(v + 0x10)
    isc = b1(v + 0x12)
    nup = b1(v + 0x13)
    in_image = BASE < cf < BASE + 0x10000000
    ok = (tt == 6) and (isc == 1) and in_image
    if cf - BASE == CAST_WRAPPER_CF_RVA and nup is not None and nup < 1:
        ok = False  # wrapper 版 c.f 但 nup=0 → -10003 越界静默 nil
    if not ok:
        print(f'[!] {nm} 闭包校验失败（诊断）: closure={v:#x} tt={tt} isC={isc} '
              f'nup={nup} c.f={cf:#x} (rva {cf - BASE:#x}) c.f在映像内={in_image}')
    return ok

def fmt_e(v):
    return f'0x{v:x}' if v is not None else '(skipped)'

# ---- 主流程 ----

print(f'=== e2e 错误码判别实验（pid={PID}，skip_cast={SKIP_CAST}，skip_sit={SKIP_SIT}）===')
print(f'[+] 模块基址 BASE = {BASE:#x}，错误码观测点 = {BASE + ERRCODE_RVA:#x} (rva {ERRCODE_RVA:#x})')

# 步骤 1：外部写 0 清零错误码全局 → 读回验证 == 0（基线）
clear_errcode('步骤1-基线')

# 步骤 2：gt 走查拿目标闭包
L = find_L()
assert L, 'L 未找到（角色可能未进世界）'
print(f'[+] L = {L:#x}')
cast_all = walk_gt_all(b'CastSpellByID')
cast_wrapper = [(v, cf) for v, cf in cast_all if cf - BASE == CAST_WRAPPER_CF_RVA]
sit_all = walk_gt_all(b'SitStandOrDescendStart')
print(f'[+] gt 走查: CastSpellByID ×{len(cast_all)}（wrapper 版 rva {CAST_WRAPPER_CF_RVA:#x} ×{len(cast_wrapper)}），'
      f'SitStandOrDescendStart ×{len(sit_all)}')

cast_closure = None
if not SKIP_CAST:
    if not cast_wrapper:
        print('[!] 未找到 CastSpellByID 的 wrapper 版闭包（c.f rva != 0x6965e0）——wrapper 路径数据点缺失')
    else:
        cast_closure, cast_cf = cast_wrapper[0]
        print(f'[+] 数据点 1 目标（wrapper）: closure={cast_closure:#x} c.f={cast_cf:#x} (rva {cast_cf - BASE:#x})')
        if not check_closure('CastSpellByID(wrapper)', cast_closure, cast_cf):
            cast_closure = None

sit_closure = None
if not SKIP_SIT:
    if not sit_all:
        print('[!] 未找到 SitStandOrDescendStart 闭包——直连路径数据点缺失')
    else:
        sit_closure, sit_cf = sit_all[0]
        print(f'[+] 数据点 2 目标（直连）: closure={sit_closure:#x} c.f={sit_cf:#x} (rva {sit_cf - BASE:#x})')
        if not check_closure('SitStandOrDescendStart', sit_closure, sit_cf):
            sit_closure = None

if cast_closure is None and sit_closure is None:
    print('[!] 两条路径的目标闭包均不可用——实验无法进行，退出')
    sys.exit(1)

# 步骤 3a：arm（若已有 state 文件先提示手动 disarm）
if os.path.exists(os.path.join(TOOLS, STATE)):
    print(f'[!] {TOOLS} 下已存在 {STATE}——请先手动执行 '
          f'"{PY} flash_tap.py {PID} disarm" 后重跑本实验')
    sys.exit(1)
rc = tap('arm')
if rc != 0:
    print(f'[!] arm 失败（rc={rc}）——实验终止（未挂 tap，无需 disarm）')
    sys.exit(1)
ensure_alive('arm 后')

E1 = None
E2 = None

try:
    # 步骤 3b/3c/3d：数据点 1（wrapper 路径）：call 1006 → 读 E1 → 清零
    if cast_closure is not None:
        rc = tap('call', '1006', hex(cast_closure))
        ensure_alive('call 1006(wrapper) 后')
        if rc != 0:
            print(f'[!] call 1006 失败（rc={rc}）——数据点 1 缺失')
        else:
            E1 = read_errcode()
            print(f'[+] E1（wrapper 路径）= {fmt_e(E1)}')
        # 步骤 3d：外部写 0 清零 → 读回验证
        clear_errcode('数据点1后清零')

    # 步骤 3e/3f：数据点 2（直连路径）：call 0 → 读 E2
    if sit_closure is not None:
        rc = tap('call', '0', hex(sit_closure))
        ensure_alive('call 0(直连) 后')
        if rc != 0:
            print(f'[!] call 0 失败（rc={rc}）——数据点 2 缺失')
        else:
            E2 = read_errcode()
            print(f'[+] E2（直连路径）= {fmt_e(E2)}')
finally:
    # 步骤 3g：disarm（尽力而为——进程已死时 ensure_alive 已提前退出）
    alive, ec = process_alive()
    if alive:
        rc = tap('disarm')
        if rc != 0:
            print(f'[!] disarm 失败（rc={rc}）——可能需要手动 disarm！')
    else:
        print(f'[!!] disarm 前进程已死（退出码 {ec}）——tap 窗口随进程消亡')

ensure_alive('disarm 后')

# 步骤 4：判别读数汇总（不判读语义，只列原始值）
print('\n=== 判别读数汇总（原始值，不做语义判读）===')
print(f'E1(wrapper 路径)={fmt_e(E1)}  E2(直连路径)={fmt_e(E2)}')
# 判读表待 errcode 分析报告
# TODO(判读逻辑): 拿到 errcode 分析报告后，在此处按 E1/E2 组合
# （0x154 / 0x156 / 0 / 其他）判定「调用者验证」反篡改闸刀是否
# 因返回地址在外部页而拒绝调用，以及 wrapper / 直连两条路径的差异。
print('[i] 判读表待 errcode 分析报告（见上方 TODO）')
