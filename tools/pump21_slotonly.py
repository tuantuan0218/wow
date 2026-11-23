# -*- coding: utf-8 -*-
# pump21_slotonly.py — 决定性对照实验：只 patch 冷槽值=T0，不碰任何闭包 c.f
# 背景（增量 31 会话分析）：冷槽「稳定」只是只读观察；#13/#15 都是 c.f+slot 双 patch。
# 本实验分离变量：若 10+ 分钟存活 → slot 值 patch 安全，c.f 才是被检对象。
# 用户已确认（2026-11-24 goal 路线第 2 步）。
# 用法：python pump21_slotonly.py <pid> inject
#       python pump21_slotonly.py <pid> arm <shm_va> <dur_sec>
#       python pump21_slotonly.py <pid> status <shm_va>
#       python pump21_slotonly.py <pid> disarm <shm_va>
import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SLOT_RVA = 0x874a708      # 冷槽（增量 30 选定，600s watch 稳定）
GADGET_RVA = 0x449e79d    # 冷 gadget（本实验不用，arm cmd 参数）
ENT = 0x400

PID = int(sys.argv[1])
CMD = sys.argv[2] if len(sys.argv) > 2 else ''
SHM_VA = int(sys.argv[3], 16) if len(sys.argv) > 3 and sys.argv[3] not in ('inject',) else 0
if CMD not in ('', 'inject', 'arm'):
    assert SHM_VA, 'SHM_VA=0 自拒'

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

def dq(va):
    d = rd(va, 4)
    return struct.unpack('<I', d)[0] if len(d) == 4 else 0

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
print(f'BASE={BASE:#x}')

if CMD == 'inject':
    assert rd(BASE + 0x57ce778, 39) == b'Usage: CastSpellByID(spellID[, target])', 'usage 串不匹配'
    r = subprocess.run(['python', r'D:\tdsh\wow\tools\inject_dll.py', '--pid', str(PID),
                        '--dll', r'D:\tdsh\wow\tools\lua_probe21k.dll'],
                       capture_output=True, text=True)
    print(r.stdout[-300:])
    base_dll = None
    for line in r.stdout.splitlines():
        if 'real module base' in line:
            base_dll = int(line.split('=')[-1].strip(), 16)
    assert base_dll, 'inject 失败'
    shm_va = k32.VirtualAllocEx(h, None, 0x100000, 0x3000, 0x04)
    data = open(r'D:\tdsh\wow\tools\lua_probe21k.dll', 'rb').read()
    pe = struct.unpack_from('<I', data, 0x3C)[0]; opt = pe + 24
    exp_rva = struct.unpack_from('<I', data, opt + 112)[0]
    nsec = struct.unpack_from('<H', data, pe + 6)[0]
    sec_off = opt + struct.unpack_from('<H', data, pe + 20)[0]
    secs = []
    for i in range(nsec):
        o = sec_off + i * 40
        vs, va, rs, ro = struct.unpack_from('<IIII', data, o + 8)
        secs.append((va, vs, ro, rs))
    eoff = None
    for va, vs, ro, rs in secs:
        if va <= exp_rva < va + vs:
            eoff = ro + (exp_rva - va)
    nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', data, eoff + 20)
    rva2off = lambda rva: next((ro + (rva - va) for va, vs, ro, rs in secs if va <= rva < va + vs), None)
    init_rva = None
    for i in range(nnames):
        nptr = struct.unpack_from('<I', data, rva2off(aname) + i * 4)[0]
        noff = rva2off(nptr)
        nm = data[noff:data.find(b'\0', noff)].decode()
        oi = struct.unpack_from('<H', data, rva2off(aord) + i * 2)[0]
        if nm == 'Init':
            init_rva = struct.unpack_from('<I', data, rva2off(afunc) + oi * 4)[0]
    print('[+] Init rva =', hex(init_rva))
    rt = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(base_dll + init_rva), ctypes.c_void_p(shm_va), 0, None)
    k32.WaitForSingleObject(ctypes.c_void_p(rt), 5000)
    time.sleep(0.5)
    magic = struct.unpack('<I', rd(shm_va, 4))[0]
    ver = struct.unpack('<I', rd(shm_va + 4, 4))[0]
    print(f'[+] shm @ {shm_va:#x} magic={magic:#x} ver={ver}（expect PROD/21）')
    assert magic == 0x50524F44 and ver == 21
    print(f'[OK] 后续命令用: python pump21_slotonly.py {PID} <cmd> {shm_va:x}')

elif CMD == 'arm':
    dur = float(sys.argv[4]) if len(sys.argv) > 4 else 720.0
    # 挂槽：slot=冷槽，orig_vm=槽现值（还原用；T0 不会被打到）
    cur = q(BASE + SLOT_RVA)
    print(f'[+] 冷槽 {SLOT_RVA:#x} 现值 = {cur:#x} (rva {cur - BASE:#x})')
    wr(SHM_VA + ENT + 0x00, struct.pack('<Q', BASE + SLOT_RVA))
    wr(SHM_VA + ENT + 0xB8, struct.pack('<Q', cur))       # orig_vm = 槽原值
    wr(SHM_VA + ENT + 0xC0, struct.pack('<Q', BASE + GADGET_RVA))
    wr(SHM_VA + 0x18, struct.pack('<i', 1))
    wr(SHM_VA + 0x28, struct.pack('<I', 0))
    wr(SHM_VA + 0x10, struct.pack('<I', 3))               # arm cmd
    for _ in range(200):
        if dq(SHM_VA + 0x28) in (2, 3):
            break
        time.sleep(0.05)
    print(f'[+] arm status = {dq(SHM_VA + 0x28)} | 槽现值 = {q(BASE + SLOT_RVA):#x}（应=T0 非零）')
    print(f'[实验开始] 只 patch 槽值，不动任何 c.f。观察 {dur:.0f}s ...')
    t0 = time.time()
    last = -1
    while time.time() - t0 < dur:
        time.sleep(10)
        el = time.time() - t0
        alive = len(rd(BASE + SLOT_RVA, 1)) > 0
        v = q(BASE + SLOT_RVA)
        if int(el) // 60 != last:
            last = int(el) // 60
            print(f'  [{el:.0f}s] 槽值={v:#x} 读活={alive}', flush=True)
        if not alive:
            print(f'[!!] 游戏疑似死亡 @ {el:.0f}s')
            break
    v = q(BASE + SLOT_RVA)
    print(f'[实验结束] {time.time() - t0:.0f}s | 槽值={v:#x} | 存活={len(rd(BASE + SLOT_RVA, 1)) > 0}')

elif CMD == 'status':
    print(f'magic={q(SHM_VA + 0):#x} armed={dq(SHM_VA + 0x1158)} tap_cnt={dq(SHM_VA + 0x0C)} vm_cnt={dq(SHM_VA + 0x400 + 0xB0)}')
    print(f'槽值 = {q(BASE + SLOT_RVA):#x}')

elif CMD == 'disarm':
    wr(SHM_VA + 0x10, struct.pack('<I', 4))
    for _ in range(200):
        if dq(SHM_VA + 0x28) in (2, 3):
            break
        time.sleep(0.05)
    print(f'[+] 槽还原 = {q(BASE + SLOT_RVA):#x}')
else:
    print(__doc__)
