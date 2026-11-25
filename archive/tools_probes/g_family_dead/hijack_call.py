# -*- coding: utf-8 -*-
# hijack_call.py — 线程劫持方案：挂起 VM 线程 → SetThreadContext 重定向到 shellcode
# （在 VM 线程自身执行 scheduler(L, fn, arg)，调用来自主线程，无外来线程）→ 死循环
# → 外部轮询结果 → 恢复原上下文。
# 用户已授权（2026-11-24 AskUserQuestion「外部方案授权」= 同意）。
# 用法：python hijack_call.py <pid> <vm_tid> <fn_closure_hex> <arg>
import ctypes, ctypes.wintypes as wt, struct, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
VM_TID = int(sys.argv[2])
FN = int(sys.argv[3], 16)
ARG = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0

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

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# 1. 拿 L（.data 全局 + gt 验证）
L = None
for rva in (0x65481b0, 0x65481e0, 0x828b6f8, 0x62ef4d8):
    cand = q(BASE + rva)
    if not (0x100000000 < cand < 0x800000000000):
        continue
    gt = q(cand + 0x90)
    tt = rd(gt + 0x10, 1) if 0x100000000 < gt < 0x800000000000 else None
    if tt and tt[0] == 5:
        L = cand
        break
assert L, 'L 未找到'
print(f'[+] L = {L:#x}')

# 2. 挂起 VM 线程 + 保存上下文
ht = k32.OpenThread(0x1FFFFF, False, VM_TID)
assert ht, 'OpenThread fail'
assert k32.SuspendThread(ctypes.c_void_p(ht)) != -1, 'SuspendThread fail'
ctx_buf = ctypes.create_string_buffer(0x4D0)
struct.pack_into('<I', ctx_buf, 0x30, 0x100003)   # CONTEXT_FULL
if not k32.GetThreadContext(ht, ctypes.byref(ctx_buf)):
    k32.ResumeThread(ctypes.c_void_p(ht))
    raise SystemExit('GetThreadContext fail')
saved_rip = struct.unpack_from('<Q', ctx_buf, 0xF8)[0]
saved_rsp = struct.unpack_from('<Q', ctx_buf, 0xA8)[0]  # Rsp 是第 5 个（0x78+4*8=0x98? 校验）
# x64 CONTEXT: Rax@0x78 Rcx@0x80 Rdx@0x88 Rbx@0x90 Rsp@0x98 Rbp@0xA0 Rsi@0xA8 Rdi@0xB0
saved_rsp = struct.unpack_from('<Q', ctx_buf, 0x98)[0]
print(f'[+] VM 线程已挂起 RIP={saved_rip:#x} RSP={saved_rsp:#x}')

# 3. shellcode
page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
assert page, 'VirtualAllocEx fail'
RESULT = 0x80
sc = b''
sc += b'\x48\xb9' + struct.pack('<Q', L)            # mov rcx, L
sc += b'\x48\xba' + struct.pack('<Q', FN)           # mov rdx, FN
sc += b'\x49\xb8' + struct.pack('<Q', ARG)          # mov r8, ARG
sc += b'\x48\x83\xe4\xf0'                            # and rsp, -16
sc += b'\x48\xb8' + struct.pack('<Q', SCHED)        # mov rax, sched
sc += b'\xff\xd0'                                    # call rax
sc += b'\x89\x05' + struct.pack('<i', RESULT - (len(sc) + 6))  # mov [rip+disp], eax
sc += b'\xeb\xfe'                                    # jmp $（死循环，等外部恢复）
assert k32.WriteProcessMemory(h, ctypes.c_void_p(page), sc, len(sc), None)
assert k32.WriteProcessMemory(h, ctypes.c_void_p(page + RESULT), struct.pack('<I', 0xDEADBEEF), 4, None)
print(f'[+] shellcode @ {page:#x}（{len(sc)}B）')

try:
    # 4. 重定向 RIP
    def set_rip(new_rip):
        buf = ctypes.create_string_buffer(0x4D0)
        ctypes.memset(buf, 0, 0x4D0)
        struct.pack_into('<I', buf, 0x30, 0x100003)
        # 重新 GetThreadContext 再改（保留其他寄存器）
        ctypes.memmove(buf, ctx_buf, 0x4D0)
        struct.pack_into('<Q', buf, 0xF8, new_rip)
        return k32.SetThreadContext(ht, ctypes.byref(buf))

    assert set_rip(page), 'SetThreadContext fail'
    assert k32.ResumeThread(ctypes.c_void_p(ht)) != -1, 'ResumeThread fail'
    print('[+] VM 线程已重定向执行 shellcode')

    # 5. 轮询结果
    result = None
    t0 = time.time()
    while time.time() - t0 < 5.0:
        d = rd(page + RESULT, 4)
        if len(d) == 4 and struct.unpack('<I', d)[0] != 0xDEADBEEF:
            result = struct.unpack('<I', d)[0]
            break
        time.sleep(0.002)
    if result is None:
        print('⚠ 超时：结果未写入（调度器换纤维？不恢复上下文，让线程跑')
    else:
        print(f'[+] scheduler 返回 eax = {result:#x} ({result})，耗时 {time.time()-t0:.3f}s')

    # 6. 恢复原上下文
    assert k32.SuspendThread(ctypes.c_void_p(ht)) != -1
    assert k32.SetThreadContext(ht, ctypes.byref(ctx_buf)), '恢复上下文失败'
    assert k32.ResumeThread(ctypes.c_void_p(ht)) != -1
    print('[+] 原上下文已恢复')
finally:
    k32.CloseHandle(ctypes.c_void_p(ht))
print('[OK] 完成')
