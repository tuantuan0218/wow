# -*- coding: utf-8 -*-
# find_vmthread.py — 枚举线程，找持有 L 指针的 VM 线程
# 用法：python find_vmthread.py <pid> <L_hex>
import ctypes, ctypes.wintypes as wt, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
L = int(sys.argv[2], 16)
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.restype = ctypes.c_void_p

class THREADENTRY32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                ('th32OwnerProcessID', wt.DWORD), ('tpBasePri', ctypes.c_long),
                ('tpDeltaPri', ctypes.c_long), ('dwFlags', wt.DWORD)]

k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
snap = k32.CreateToolhelp32Snapshot(0x4, PID)   # TH32CS_SNAPTHREAD
te = THREADENTRY32(); te.dwSize = ctypes.sizeof(THREADENTRY32)
threads = []
ok = k32.Thread32First(snap, ctypes.byref(te))
while ok:
    if te.th32OwnerProcessID == PID:
        threads.append(te.th32ThreadID)
    ok = k32.Thread32Next(snap, ctypes.byref(te))
k32.CloseHandle(snap)
print(f'{len(threads)} 线程: {threads}')

hproc = k32.OpenProcess(0x1FFFFF, False, PID)

class CONTEXT(ctypes.Structure):
    _fields_ = [(f'r{i}', ctypes.c_uint64) for i in range(13)] + \
               [('Rip', ctypes.c_uint64), ('EFlags', ctypes.c_uint32),
                ('segGs', ctypes.c_uint32 * 6), ('M128A_0', ctypes.c_uint8 * 128),
                ('M128A_1', ctypes.c_uint8 * 128), ('M128A_2', ctypes.c_uint8 * 128),
                ('M128A_3', ctypes.c_uint8 * 128), ('M128A_4', ctypes.c_uint8 * 128),
                ('M128A_5', ctypes.c_uint8 * 128), ('M128A_6', ctypes.c_uint8 * 128),
                ('M128A_7', ctypes.c_uint8 * 128), ('M128A_8', ctypes.c_uint8 * 128),
                ('M128A_9', ctypes.c_uint8 * 128), ('M128A_10', ctypes.c_uint8 * 128),
                ('M128A_11', ctypes.c_uint8 * 128), ('M128A_12', ctypes.c_uint8 * 128),
                ('M128A_13', ctypes.c_uint8 * 128), ('M128A_14', ctypes.c_uint8 * 128),
                ('M128A_15', ctypes.c_uint8 * 128), ('M128A_16', ctypes.c_uint8 * 128),
                ('VectorRegister', ctypes.c_uint8 * 16 * 26),
                ('VectorControl', ctypes.c_uint64), ('DebugControl', ctypes.c_uint64),
                ('LastBranchtoRip', ctypes.c_uint64), ('LastBranchFromRip', ctypes.c_uint64),
                ('LastExceptiontoRip', ctypes.c_uint64), ('LastExceptionFromRip', ctypes.c_uint64)]

# 简化：直接用 raw 512 字节 + 上下文偏移解析
# CONTEXT x64: P1Home..P6Home(48) ContextFlags(4) MxCsr(4) CSeg(12) EFlags(4)
# Dr(48) Rax..R15(120) Rip(8) → 偏移 0x78=Rax
for tid in threads:
    ht = k32.OpenThread(0x1FFFFF, False, tid)
    if not ht:
        continue
    buf = ctypes.create_string_buffer(512)
    ctypes.memset(buf, 0, 512)
    struct.pack_into('<I', buf, 0x30, 0x100003)  # ContextFlags in offset 0x30
    if k32.GetThreadContext(ht, ctypes.byref(buf)):
        regs = {}
        names = ['Rax', 'Rcx', 'Rdx', 'Rbx', 'Rsp', 'Rbp', 'Rsi', 'Rdi', 'R8', 'R9', 'R10',
                 'R11', 'R12', 'R13', 'R14', 'R15', 'Rip']
        hits = []
        for i, nm in enumerate(names):
            v = struct.unpack_from('<Q', buf, 0x78 + i * 8)[0]
            regs[nm] = v
            if v == L:
                hits.append(nm)
        print(f'TID {tid}: RIP={regs["Rip"]:#x} L 命中寄存器: {hits}', flush=True)
    k32.CloseHandle(ht)
