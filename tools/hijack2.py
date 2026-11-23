# -*- coding: utf-8 -*-
# hijack2.py — v2：空闲期调用帧手术 + 调度器合规调用（用户已授权 2026-11-24）
# 机制：挂起 VM 线程 → 在 L->top 构造调用帧（func TValue=真闭包 + arg TValue）→
#       fake ci（拷贝真 ci 0x38B，patch func 指向新槽）→ shellcode 调
#       scheduler(L, fn映像内c.f, 0) → 轮询 → 全量还原。
# fn 必须是映像内代码指针（增量 29 #1 崩 + 增量 32 #16 实证，校验器 0x4402f0）。
# 用法：python hijack2.py <pid> <vm_tid> <closure_hex> <fn_va_hex> <arg_int>
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
VM_TID = int(sys.argv[2])
CLOSURE = int(sys.argv[3], 16)
FN = int(sys.argv[4], 16)
ARG = int(sys.argv[5], 0) if len(sys.argv) > 5 else 0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h, 'OpenProcess fail'

def module_base():
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32),
                    ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll

BASE = module_base()
SCHED = BASE + 0x42c36c0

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

# 1. 拿 L：稳定槽优先（0x828b6f8 三会话均=主 VM）
L = None
for rva in (0x828b6f8, 0x62ef4d8, 0x653ddb0, 0x653dde0, 0x65481b0, 0x65481e0):
    cand = q(BASE + rva)
    if not (0x100000000 < cand < 0x800000000000):
        continue
    gt = q(cand + 0x90)
    if not (0x100000000 < gt < 0x800000000000):
        continue
    tt = rd(gt + 0x10, 1)
    if tt and tt[0] == 5:
        L = cand
        print(f'[+] L = {L:#x}（via .data+{rva:#x}）')
        break
assert L, 'L 未找到'
BASE_T, BASE_B = L + 0x28, L + 0x30
BASE_CI = L + 0x40

top0, base0, ci0 = q(BASE_T), q(BASE_B), q(BASE_CI)
print(f'[+] L 状态 top={top0:#x} base={base0:#x} ci={ci0:#x}')

# 2. 挂起 VM 线程 + 保存上下文
ht = k32.OpenThread(0x1FFFFF, False, VM_TID)
assert ht, 'OpenThread fail'
assert k32.SuspendThread(ctypes.c_void_p(ht)) != -1
ctx_buf = ctypes.create_string_buffer(0x4D0)
struct.pack_into('<I', ctx_buf, 0x30, 0x100003)
if not k32.GetThreadContext(ht, ctypes.byref(ctx_buf)):
    k32.ResumeThread(ctypes.c_void_p(ht))
    raise SystemExit('GetThreadContext fail')
print(f'[+] VM 线程已挂起')

try:
    # 3. 调用帧手术
    A = top0
    saved_slots = rd(A, 48)
    # TValue 布局（增量 29 实证）：v@0(8) tt@8(u32) x@0x10(8)；24B/槽
    t_func = struct.pack('<QQQ', CLOSURE, 6, 0)
    dv = float(ARG)
    bits = struct.unpack('<Q', struct.pack('<d', dv))[0]
    t_arg = struct.pack('<QQQ', bits, 3, 0)
    if not (wr(A, t_func) and wr(A + 24, t_arg)):
        raise SystemExit('写调用帧失败')
    if not wr(BASE_T, struct.pack('<Q', A + 48)):
        raise SystemExit('写 L->top 失败')
    # fake ci：拷贝真 ci 0x38 字节（CallInfo 大小=0x38，实证自 0x42c1d70 imul）
    page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert page, 'VirtualAllocEx fail'
    ci_bytes = rd(ci0, 0x38)
    fake_ci = page + 0x200
    if not wr(fake_ci, ci_bytes[:8] + struct.pack('<Q', A) + ci_bytes[16:]):
        raise SystemExit('写 fake ci 失败')
    if not wr(BASE_CI, struct.pack('<Q', fake_ci)):
        raise SystemExit('换 L->ci 失败')
    print(f'[+] 调用帧就绪 A={A:#x} fake_ci={fake_ci:#x}')

    # 4. shellcode：mov rcx,L; mov rdx,FN; xor r8d,r8d; mov rax,SCHED; and rsp,-16; call rax;
    #    存 eax; 死循环
    RESULT = 0x80
    sc = b''
    sc += b'\x48\xb9' + struct.pack('<Q', L)            # mov rcx, L
    sc += b'\x48\xba' + struct.pack('<Q', FN)           # mov rdx, FN
    sc += b'\x4d\x31\xc0'                               # xor r8d, r8d
    sc += b'\x48\x83\xe4\xf0'                           # and rsp, -16
    sc += b'\x48\xb8' + struct.pack('<Q', SCHED)        # mov rax, sched
    sc += b'\xff\xd0'                                   # call rax
    sc += b'\x89\x05' + struct.pack('<i', RESULT - (len(sc) + 6))
    sc += b'\xeb\xfe'
    assert wr(page, sc)
    assert wr(page + RESULT, struct.pack('<I', 0xDEADBEEF))
    print(f'[+] shellcode @ {page:#x}（{len(sc)}B）')

    def set_rip(new_rip):
        buf = ctypes.create_string_buffer(0x4D0)
        ctypes.memmove(buf, ctx_buf, 0x4D0)
        struct.pack_into('<Q', buf, 0xF8, new_rip)
        return k32.SetThreadContext(ht, ctypes.byref(buf))

    assert set_rip(page), 'SetThreadContext fail'
    assert k32.ResumeThread(ctypes.c_void_p(ht)) != -1
    print('[+] 执行中...')

    result = None
    t0 = time.time()
    while time.time() - t0 < 5.0:
        d = rd(page + RESULT, 4)
        if len(d) == 4 and struct.unpack('<I', d)[0] != 0xDEADBEEF:
            result = struct.unpack('<I', d)[0]
            break
        time.sleep(0.002)
    if result is None:
        print('⚠ 超时：结果未写入，恢复全部状态')
    else:
        print(f'[+] scheduler 返回 eax = {result:#x} ({result})，耗时 {time.time()-t0:.3f}s')

    # 5. 全量还原
    if k32.SuspendThread(ctypes.c_void_p(ht)) != -1:
        wr(BASE_CI, struct.pack('<Q', ci0))
        wr(BASE_T, struct.pack('<Q', top0))
        wr(A, saved_slots)
        assert k32.SetThreadContext(ht, ctypes.byref(ctx_buf))
        assert k32.ResumeThread(ctypes.c_void_p(ht)) != -1
        print('[+] 已还原 ci/top/槽位/上下文')
    else:
        print('[!] SuspendThread 失败（进程死亡？）')
finally:
    k32.CloseHandle(ctypes.c_void_p(ht))
print('[OK] 完成')
