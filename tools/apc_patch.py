# -*- coding: utf-8 -*-
# apc_patch.py - patch the c.f validator size var via APC on GAME threads
# (guard-protected .data: external RW fails, our own threads crash - game
# threads' VEH authorizes). Stub runs GetModuleHandleW(NULL)+0x958FDC0 patch.
import ctypes, ctypes.wintypes as wt, struct, subprocess, time, sys, json

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.QueueUserAPC.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
k32.OpenThread.restype = ctypes.c_void_p
k32.OpenThread.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]

PID = int(sys.argv[1])

# GetModuleHandleW VA (system dlls share addresses across processes)
gmhw = ctypes.cast(k32.GetModuleHandleW, ctypes.c_void_p).value
print('[+] GetModuleHandleW @', hex(gmhw))

# build stub
stub = bytearray()
stub += b'\x53'                                  # push rbx
stub += b'\x51'                                  # push rcx (shm_va)
stub += b'\x48\x31\xc9'                          # xor rcx,rcx
stub += b'\x48\xb8' + struct.pack('<Q', gmhw)    # mov rax, GMHW
stub += b'\xff\xd0'                              # call rax
stub += b'\x48\x05' + struct.pack('<I', 0x958FDC0)  # add rax, 0x958FDC0
stub += b'\x48\x8b\x18'                          # mov rbx,[rax]
stub += b'\x48\xc7\x00' + struct.pack('<I', 0x30000000)  # mov dword [rax],0x30000000
stub += b'\xc7\x40\x04\x00\x00\x00\x00'          # mov dword [rax+4],0
stub += b'\x59'                                  # pop rcx
stub += b'\x48\x89\x19'                          # mov [rcx],rbx
stub += b'\x48\x8b\x00'                          # mov rax,[rax]
stub += b'\x48\x89\x41\x08'                      # mov [rcx+8],rax
stub += b'\x48\xc7\x41\x10' + struct.pack('<i', 0x50524154)  # mov dword [rcx+0x10],'TRAP'
stub += b'\x5b'                                  # pop rbx
stub += b'\xc3'                                  # ret
print('[+] stub %d bytes' % len(stub))

h = k32.OpenProcess(0x043A, False, PID)
# alloc RWX + result buf
code_va = k32.VirtualAllocEx(ctypes.c_void_p(h), None, 0x1000, 0x3000, 0x40)
res_va = k32.VirtualAllocEx(ctypes.c_void_p(h), None, 0x1000, 0x3000, 0x04)
got = ctypes.c_size_t(0)
k32.WriteProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(code_va), bytes(stub), len(stub), ctypes.byref(got))
print('[+] stub @%s result @%s' % (hex(code_va), hex(res_va)))

# queue APC on all threads
th32 = k32.CreateToolhelp32Snapshot(0x4, 0)
class TE(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                ('th32OwnerProcessID', wt.DWORD), ('tpBasePri', wt.LONG), ('tpDeltaPri', wt.LONG), ('dwFlags', wt.DWORD)]
te = TE(); te.dwSize = ctypes.sizeof(TE)
n = 0
if k32.Thread32First(ctypes.c_void_p(th32), ctypes.byref(te)):
    while True:
        if te.th32OwnerProcessID == PID:
            t = k32.OpenThread(0x0010, False, te.th32ThreadID)  # THREAD_SET_CONTEXT
            if t:
                if k32.QueueUserAPC(ctypes.c_void_p(code_va), ctypes.c_void_p(t), res_va):
                    n += 1
                k32.CloseHandle(ctypes.c_void_p(t))
        if not k32.Thread32Next(ctypes.c_void_p(th32), ctypes.byref(te)):
            break
print('[+] APC queued on %d threads, waiting for one to execute...' % n)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(ctypes.c_void_p(h), ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

ok = False
for i in range(60):
    d = rd(res_va + 0x10, 4)
    if d and struct.unpack('<I', d)[0] == 0x50524154:
        old, new = struct.unpack('<QQ', rd(res_va, 16))
        print('[+] PATCHED on game thread: old=0x%x new=0x%x' % (old, new))
        ok = True
        break
    time.sleep(1)
if not ok:
    print('[!] no thread executed APC in 60s')
    sys.exit(2)
json.dump({'patched': True}, open(r'D:\tdsh\wow\tools\validator_patch.json', 'w'))
