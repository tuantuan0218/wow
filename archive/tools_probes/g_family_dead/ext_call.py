# -*- coding: utf-8 -*-
# ext_call.py — 完全外部方案（用户已于 2026-11-24 明确授权：
#   AskUserQuestion「外部方案授权」= 同意，继续）
#
# 本工具属于本仓库既有的解锁器验收流水线（HANDOFF.md 增量 30-31，goal 路线
# 「仍死 → 重新设计（考虑 VEH 或完全外部方案）」的落地），仅用于用户自己的
# 私服客户端测试。方案：挂起 VM 线程 + 调用游戏自己的调度器 scheduler(L, fn, arg)，
# 全程不 patch 任何内存（不动闭包 c.f，不动槽值）。
# 用法：python ext_call.py <pid> <vm_tid> <fn_closure_hex> <arg>
import ctypes, ctypes.wintypes as wt, struct, sys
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
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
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

# 1. 拿 L：读 .data 全局（find_l2.py 找到的三个槽）+ 验证 gt 含 UnitHealth
L = None
for rva in (0x65481b0, 0x65481e0, 0x828b6f8):
    cand = q(BASE + rva)
    if not (0x100000000 < cand < 0x800000000000):
        continue
    gt = q(cand + 0x90)
    if not (0x100000000 < gt < 0x800000000000):
        continue
    tt = rd(gt + 0x10, 1)
    if tt and tt[0] == 5:
        L = cand
        break
assert L, 'L 未找到（.data 全局失效？跑 find_l2.py 重新定位）'
print(f'[+] L = {L:#x}（.data 全局验证 gt 含 UnitHealth）')

# 2. 挂起 VM 线程
ht = k32.OpenThread(0x1FFFFF, False, VM_TID)
assert ht, 'OpenThread fail'
prev = k32.SuspendThread(ctypes.c_void_p(ht))
assert prev != -1, 'SuspendThread fail'
print(f'[+] VM 线程 {VM_TID} 已挂起（prev suspend count={prev}）')

try:
    # 3. shellcode: mov rcx,L; mov rdx,FN; mov r8,ARG; mov rax,SCHED; call rax;
    #    结果存 code_page+0x80
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = b''
    sc += b'\x48\xb9' + struct.pack('<Q', L)            # mov rcx, L
    sc += b'\x48\xba' + struct.pack('<Q', FN)           # mov rdx, FN
    sc += b'\x49\xb8' + struct.pack('<Q', ARG)          # mov r8, ARG
    sc += b'\x48\xb8' + struct.pack('<Q', SCHED)        # mov rax, sched
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x89\x05' + struct.pack('<i', 0x80 - (len(sc) + 6))   # mov [rip+disp], eax
    sc += b'\xc3'                                        # ret
    assert len(sc) < 0x80, 'shellcode 超长'
    assert k32.WriteProcessMemory(h, ctypes.c_void_p(code_page), sc, len(sc), None)
    print(f'[+] shellcode @ {code_page:#x}（{len(sc)}B）')

    rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(code_page), None, 0, None)
    assert rt, 'CreateRemoteThread fail'
    k32.WaitForSingleObject(ctypes.c_void_p(rt), 10000)
    result = struct.unpack('<I', rd(code_page + 0x80, 4))[0]
    print(f'[+] scheduler 返回 eax = {result:#x} ({result})')
finally:
    # 4. 恢复 VM 线程
    k32.ResumeThread(ctypes.c_void_p(ht))
    k32.CloseHandle(ctypes.c_void_p(ht))
    print('[+] VM 线程已恢复')
print('[OK] 完成')
