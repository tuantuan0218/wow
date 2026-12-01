# -*- coding: utf-8 -*-
# _mutex_poll.py — 判活实验：v4 直连调 SitStandOrDescendStart 时，主 action (rva 0x2c83150)
# 是否真的执行？机械证据 = 互斥字节 @BASE+0x86eb984 在 call 后出现非零脉冲
# （action 执行期间短暂为 1，收尾清 0）。辅证 = [L+0xe0]→块+0 的 qword 变化。
# 本脚本只读（flash_tap.py 子进程负责全部写入）。
import ctypes, ctypes.wintypes as wt, struct, sys, os, json, time, threading, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(getattr(__import__('os').environ, 'get', lambda k, d=None: d)('WOW_PID') or 15752)
MUTEX_RVA = 0x86eb984
SIT_CF_RVA = 0x1a89c90
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
PY = r'I:\Python314\python.exe'
TOOLS = r'D:/tdsh/wow/tools'
EXPECT_BASE = 0x7ff7bff20000

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
print(f'[+] PID={PID} BASE={BASE:#x}')
if BASE != EXPECT_BASE:
    print(f'[!] BASE 漂移（期望 {EXPECT_BASE:#x}），rva 仍按相对地址用')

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

def alive():
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, PID)
    if not hh:
        return False, 'no-handle'
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259, hex(code.value)

L = find_L()
assert L, 'L 未找到'
MUTEX_VA = BASE + MUTEX_RVA
BLK_VA = None
pv = q(L + 0xe0)
if pv:
    BLK_VA = pv  # 读块+0
print(f'[+] L={L:#x}  mutex_va={MUTEX_VA:#x}  [L+0xe0]={pv:#x}')

# ---- 高频轮询线程（QPC 计时）----
qpc = ctypes.WinDLL('kernel32').QueryPerformanceCounter
qpc.argtypes = [ctypes.POINTER(ctypes.c_longlong)]
_qfreq = ctypes.c_longlong(0)
ctypes.WinDLL('kernel32').QueryPerformanceFrequency(ctypes.byref(_qfreq))
FREQ = _qfreq.value
def now():
    c = ctypes.c_longlong(0); qpc(ctypes.byref(c)); return c.value / FREQ

events = []          # (t_abs, which, old, new)
blk_samples = {}     # value -> first_seen_t
stop = threading.Event()
poll_t0 = [None]

def poller():
    rd_mutex = MUTEX_VA
    last_m = b1(rd_mutex)
    n = 0
    poll_t0[0] = now()
    while not stop.is_set():
        m = b1(rd_mutex)
        n += 1
        if m != last_m:
            events.append((now(), 'mutex', last_m, m))
            last_m = m
        if BLK_VA:
            v = q(BLK_VA)
            if v not in blk_samples:
                blk_samples[v] = now()

th = threading.Thread(target=poller, daemon=True)
th.start()

def ft(*args):
    r = subprocess.run([PY, os.path.join(TOOLS, 'flash_tap.py'), str(PID)] + list(args),
                       capture_output=True, cwd=TOOLS, timeout=120, encoding='utf-8', errors='replace')
    out = (r.stdout + r.stderr).strip()
    print(f'[ft] {" ".join(args)} -> rc={r.returncode}\n{out}')
    return r.returncode, out

def summarize(call_t):
    print('\n===== 汇总 =====')
    t0 = poll_t0[0] or 0
    mex = [e for e in events if e[1] == 'mutex' and e[3] != 0]
    print(f'互斥字节非零事件: {len(mex)} 次')
    for t, _, old, new in mex[:40]:
        rel = (t - call_t) if call_t else None
        print(f'  t={t - t0:8.3f}s  {old} -> {new}   (相对 call: {rel*1000 if rel is not None else "?"} ms)')
    nonzero_seen = len(mex) > 0
    print(f'全局块+0 观测值: {[hex(v) for v in blk_samples]}')
    print(f'\n[判定] 互斥字节{"出现非零 → 主 action 已执行" if nonzero_seen else "全程为 0 → action 未执行（守卫拦截/静默失败）"}')
    return nonzero_seen

def main():
    if os.path.exists(os.path.join(TOOLS, 'flash_tap_state.json')):
        print('[!] 已有 state 文件，先 disarm')
        ft('disarm')
    print('[*] 基线 3s ...')
    time.sleep(3)
    base_mutex_vals = sorted({e[2] for e in events if e[1] == 'mutex'} | {b1(MUTEX_VA)})
    print(f'基线互斥字节观测值: {base_mutex_vals}  基线块+0: {[hex(v) for v in blk_samples]}')
    rc, out = ft('arm')
    if rc != 0:
        print('[X] arm 失败，收摊'); stop.set(); return

    # gt 走查找 SitStandOrDescendStart
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        if nb.split(b'\x00')[0] != b'SitStandOrDescendStart':
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    sit = [(v, c) for v, c in res if c - BASE == SIT_CF_RVA]
    print(f'[+] SitStandOrDescendStart 闭包 ×{len(res)}: ' + ', '.join(f'closure={v:#x} cf_rva={c-BASE:#x}' for v, c in res))
    assert sit, '未找到 c.f rva==0x1a89c90 的副本'
    clo = sit[0][0]
    print(f'[+] 选定 closure={clo:#x} cf={sit[0][1]:#x}')

    # 重试 call 最多 3 次
    for attempt in range(1, 4):
        print(f'\n[*] call 尝试 {attempt}/3')
        pre_events = len(events)
        t_submit = now()
        rc, out = ft('call', '0', hex(clo))
        call_t = t_submit
        print('[*] 继续轮询 5s ...')
        time.sleep(5)
        a, ec = alive()
        if not a:
            print(f'[!!] 进程终止 退出码={ec}，收摊')
            stop.set(); summarize(call_t); return
        hit = ('[OK]' in out) or ('通道完成' in out)
        if hit:
            break
        print(f'[!] 未命中（stage 见上），重试')
    rc, out = ft('disarm')
    if rc == 0:
        cf_restored = q(clo, 0x30)  # 此处 clo 是 target，还原的是 tap 闭包的 cf；单独验证 tap cf
        st_path = os.path.join(TOOLS, 'flash_tap_state.json')
        # disarm 后 state 文件已删；读 tap 闭包 cf 需要之前记录——从 arm 输出解析 closure/orig_cf
        import re
        m = re.search(r'closure=(0x[0-9a-f]+)（\d+/0\.4s），orig cf=(0x[0-9a-f]+)', ft_last_arm_out)
        if m:
            tv, oc = int(m.group(1), 16), int(m.group(2), 16)
            cur = q(tv, 0x30)
            print(f'[check] tap 闭包 c.f 现值={cur:#x} 期望(原)={oc:#x} → {"已还原" if cur == oc else "未还原?!"}')
    time.sleep(1)
    stop.set(); time.sleep(0.1)
    summarize(call_t)
    a, ec = alive()
    print(f'[终] 游戏存活: {a} (exitcode={ec})')

ft_last_arm_out = ''
_orig_ft = ft
def ft(*args):
    global ft_last_arm_out
    rc, out = _orig_ft(*args)
    if args and args[0] == 'arm':
        ft_last_arm_out = out
    return rc, out

main()
