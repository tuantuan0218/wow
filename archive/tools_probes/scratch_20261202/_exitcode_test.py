# -*- coding: utf-8 -*-
# 挂载后提交调用，死亡瞬间抓 GetExitCodeProcess
import json, time, struct, ctypes, ctypes.wintypes as wt, sys
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
PID = int(sys.argv[1])
MODE = 3 if '--m3' in sys.argv else (1 if '--noop' in sys.argv else 0)
FAKE = '--fake' in sys.argv
ARG = 1006
for a in sys.argv[2:]:
    if a.isdigit(): ARG = int(a)

st = json.load(open(r'D:/tdsh/wow/hook_arm2_state.json'))
assert st['pid'] == PID, f"state pid {st['pid']} != {PID}"
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
cb = st['code_page'] + 0x200
clo = st['closure']

def wpm(va, data):
    ok = k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), None)
    assert ok
def wpq(va, v):
    wpm(va, struct.pack('<Q', v))
def rd(va, n):
    buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else -1
def exitcode():
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, PID)
    if not hh: return 'no-handle'
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return hex(code.value)

print(f'[+] 提交 mode={MODE} fake={FAKE} arg={ARG}')
if FAKE:
    fk = st['code_page'] + 0x300
    wpq(fk, 0); wpq(fk+8, 0)
    wpm(fk+0x10, bytes([6,1,1,0]))
    wpq(fk+0x18, 0); wpq(fk+0x20, 0); wpq(fk+0x28, 0)
    wpq(fk+0x30, st['cf'] - 0x6965e0 + 0x2dce00 if False else 0)  # 占位，下面用 BASE
    # BASE 未知——从 state 里没有；改用 ret0: 需 BASE。读 slot1 原值不可靠。跳过 fake 的 f 定位：
    # 由调用方保证（arm 后 BASE 可从模块枚举拿）
    import ctypes.wintypes as w2
    psapi = ctypes.WinDLL('psapi')
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    mi = MI()
    psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    BASE = mi.lpBaseOfDll
    wpq(fk+0x30, BASE + 0x2dce00)
    clo = fk
argbits = struct.unpack('<Q', struct.pack('<d', float(ARG)))[0]
wpq(cb+0x10, clo)
wpq(cb+0x18, argbits)
wpq(cb+0x20, 0); wpq(cb+0x28, 0); wpq(cb+0x30, 0)
wpq(cb+0x40, MODE)
wpm(cb+8, b'\x01')
t0 = time.time()
while time.time() - t0 < 10:
    time.sleep(0.02)
    done = q(cb+0x20)
    if done == 1:
        print(f'[OK] 通道完成 errcode={q(cb+0x28):#x} stage={q(cb+0x30):#x} 耗时{(time.time()-t0)*1000:.0f}ms')
        sys.exit(0)
    ec = exitcode()
    if ec != '0x259':
        # 再抓一次 cmd block（可能还能读到最后状态）
        print(f'[!!] 进程终止 退出码={ec}  stage={q(cb+0x30):#x} counter={q(cb)} errcode={q(cb+0x28):#x}')
        sys.exit(2)
print('[!] 10s 未完成 stage=%#x' % q(cb+0x30))
