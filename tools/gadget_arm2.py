# -*- coding: utf-8 -*-
# gadget_arm2.py <pid> — probe17 + gadget 旁路测试 v2（双路 orig，游戏调用透明透传）
import ctypes, ctypes.wintypes as wt, struct, sys, json, time, subprocess
import numpy as np

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 33376
CF_RVA_ARG = int(sys.argv[3], 16) if len(sys.argv) > 3 else None
CF_RVA = CF_RVA_ARG if CF_RVA_ARG else 0x1fa7b50   # 目标 API c.f（默认 UnitHealth）
GADGET_RVA = 0x44d503d        # jmp qword [rip+...] -> .data 槽（热槽，现值指向 .text 真函数）
DATA_SLOT_RVA = 0x5f7dbc0

k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
h = k32.OpenProcess(0x043A, False, PID)
assert h, 'OpenProcess fail'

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

# ---- 0) BASE ----
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 1024)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI()
psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MI), ctypes.c_size_t]
psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f'pid={PID} BASE={BASE:#x}')
EXPECT = b'Usage: CastSpellByID(spellID[, target])'
assert rd(BASE + 0x57ce778, len(EXPECT)) == EXPECT, 'usage string mismatch'

# ---- 0.5) gadget/槽位复核 ----
g = rd(BASE + GADGET_RVA, 8)
disp = struct.unpack_from('<i', g, 2)[0]
slot_found = GADGET_RVA + 6 + disp
print(f'gadget bytes: {g.hex()} -> slot rva {slot_found:#x} (expect {DATA_SLOT_RVA:#x})')
assert g[:2] == b'\xff\x25' and slot_found == DATA_SLOT_RVA, 'gadget 形态变了'
slot_cur = q(BASE + DATA_SLOT_RVA)
print(f'槽现值: {slot_cur:#x}', '(.text)' if BASE <= slot_cur < BASE + 0x8b34000 else '(?)')
assert slot_cur, '槽为空，换槽'

# ---- 1) 扫 UnitHealth 闭包 ----
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
regions = []
addr = 0; mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    b = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
        regions.append((b, mbi.RegionSize))
    addr = b + max(mbi.RegionSize, 0x1000)
CF = BASE + CF_RVA
closures = []
CH = 16 * 1024 * 1024
for rb, rs in regions:
    off = 0
    while off < rs:
        n = min(CH, rs - off)
        data = rd(rb + off, n)
        if not data:
            off += n; continue
        arr = np.frombuffer(data[:(len(data) // 8) * 8], dtype='<u8')
        for i in np.nonzero(arr == CF)[0]:
            closures.append(rb + off + int(i) * 8)
        off += n
good = [x - 0x30 for x in closures if (rd(x - 0x30 + 0x10, 1) or b'\0')[0] == 6]
print(f'[+] UnitHealth 闭包: {[hex(x) for x in good]}')
if not good:
    sys.exit('no closure')

# ---- 2) 注入 probe17（内联 inject12 逻辑）----
DLL = r'D:\tdsh\wow\tools\lua_probe20.dll'
data = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', data, 0x3C)[0]
opt = pe + 24
exp_rva = struct.unpack_from('<I', data, opt + 112)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
sec_off = opt + struct.unpack_from('<H', data, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    vs, va, rs, ro = struct.unpack_from('<IIII', data, o + 8)
    secs.append((va, vs, ro, rs))
def rva2off(rva):
    for va, vs, ro, rs in secs:
        if va <= rva < va + vs:
            return ro + (rva - va)
init_rva = None
eoff = rva2off(exp_rva)
nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', data, eoff + 20)
for i in range(nnames):
    noff = rva2off(struct.unpack_from('<I', data, rva2off(aname) + i * 4)[0])
    nm = data[noff:data.find(b'\0', noff)].decode()
    oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
    if nm == 'Init':
        init_rva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
print('[+] Init rva =', hex(init_rva))

r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID), '--dll', DLL],
                   capture_output=True, text=True)
print(r.stdout[-300:])
base_dll = None
for line in r.stdout.splitlines():
    if 'real module base' in line:
        base_dll = int(line.split('=')[-1].strip(), 16)
assert base_dll, 'inject failed'

shm_va = k32.VirtualAllocEx(h, None, 0x100000, 0x3000, 0x04)
print('[+] remote shm @', hex(shm_va))
rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + init_rva), ctypes.c_void_p(shm_va), 0, None)
k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
time.sleep(0.5)
magic = struct.unpack('<Q', rd(shm_va, 8))[0]
print('[+] shm magic = 0x%x (expect 0x50524f44)' % magic)
assert magic == 0x50524F44

def peek(fmt, off):
    d = rd(shm_va + off, struct.calcsize(fmt))
    return struct.unpack_from(fmt, d)[0] if len(d) == struct.calcsize(fmt) else -1
def poke(data_, off):
    return wr(shm_va + off, data_)
def wait_done(timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = peek('<I', 0x28)
        if s in (2, 3):
            return s
        time.sleep(0.02)
    return -1

# ---- 3) arm：槽 = .data 槽，orig_vm 预置真 c.f ----
ENT = 0x400
poke(struct.pack('<Q', BASE + DATA_SLOT_RVA), ENT + 0x00)   # slot
poke(struct.pack('<Q', CF), ENT + 0xB8)                     # orig_vm = UnitHealth_C
poke(struct.pack('<Q', BASE + GADGET_RVA), ENT + 0xC0)      # gadget VA（hook_post 写回用）
poke(struct.pack('<i', 1), 0x18)
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 3), 0x10)
stc = wait_done()
print('[+] arm status =', stc, '| orig_plain =', hex(peek('<Q', ENT + 0x08)), '| 槽现值(T#0) =', hex(q(BASE + DATA_SLOT_RVA)))
if stc != 2:
    sys.exit('arm failed')

# ---- 4) c.f -> gadget ----
for clo in good[:2]:
    ok = wr(clo + 0x30, struct.pack('<Q', BASE + GADGET_RVA))
    print(f'[+] c.f {hex(clo + 0x30)} = gadget ->', ok)

# ---- 5) 观察 120s ----
print('[*] 观察 120s：vm 计数增长且游戏存活 = 旁路成立')
last = vm_last = -1
t0 = time.time()
while time.time() - t0 < 120:
    cnt = peek('<I', ENT + 0x10)
    vmc = peek('<I', ENT + 0xB0)
    if cnt != last or vmc != vm_last:
        last, vm_last = cnt, vmc
        top1 = peek('<Q', ENT + 0x28)
        print('[%5.1fs] tap=%d vm=%d ret=%d n=%d top1=%s' %
              (time.time() - t0, cnt, vmc, peek('<i', ENT + 0x18), peek('<i', ENT + 0x20),
               hex(top1) if top1 > 0 else '-'), flush=True)
    time.sleep(0.2)
# ---- 6) 还原 ----
for clo in good[:2]:
    wr(clo + 0x30, struct.pack('<Q', CF))
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 4), 0x10)
print('[+] disarm status =', wait_done(), '| 槽还原 =', hex(q(BASE + DATA_SLOT_RVA)))
