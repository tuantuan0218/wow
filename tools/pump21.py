# -*- coding: utf-8 -*-
# pump21.py — probe21 命令泵全流程驱动（注入→挂槽→收割→泵提交→还原）
# 用户已授权（2026-11-24「同意」/「放行 pump21」）：本项目自研解锁器合成调用通道。
#
# 用法：
#   python pump21.py <pid> inject                 # 注入 lua_probe21k.dll，打印 shm_va
#   python pump21.py <pid> arm <shm_va_hex>       # 挂槽（UnitHealth c.f 经 gadget→T0，等 vm 计数）
#   python pump21.py <pid> status <shm_va_hex>    # 泵区/收割环状态
#   python pump21.py <pid> harvest <shm_va_hex>   # 读真实 {fn, arg} 调用样本
#   python pump21.py <pid> pumparm <shm_va_hex>   # 泵 arm（cmd=5）
#   python pump21.py <pid> submit <shm_va_hex> <fn_hex> [arg_hex]
#   python pump21.py <pid> disarm <shm_va_hex>    # 全还原（槽+c.f+泵）
# 调度器语义（增量 28 反汇编）：f(ctx=L, fn=闭包, arg) → eax=status；错误落游戏 pcall 链。
# 常量沿用 gadget_arm2.py 实证值（build 70959）：
import ctypes, ctypes.wintypes as wt, struct, subprocess, sys, time
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # GBK 控制台 ⚤ 报警字符崩打印

CF_RVA = 0x1fa7b50        # UnitHealth_C（热槽目标，每帧被 PB 插件调用 = 泵触发器）
GADGET_RVA = 0x44d503d    # jmp qword [rip+...] → .data 槽
DATA_SLOT_RVA = 0x5f7dbc0
SCHED_RVA = 0x42c36c0     # 调度器（增量 28：f(ctx, fn, arg)）
USAGE_OFF = 0x57ce778
USAGE_STR = b'Usage: CastSpellByID(spellID[, target])'

PID = int(sys.argv[1])
CMD = sys.argv[2] if len(sys.argv) > 2 else ''
SHM_VA = int(sys.argv[3], 16) if len(sys.argv) > 3 and sys.argv[3] not in ('inject',) else 0
# 操作纪律（增量 29 补，24076 事故）：SHM_VA=0 → 写 NULL 页静默失败但闭包补丁照做
assert CMD != 'inject' or True
if CMD not in ('', 'inject'):
    assert SHM_VA, f'SHM_VA=0 自拒（{CMD} 会静默半途失败，先跑 inject 拿 shm_va）'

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

# 泵区偏移（见 lua_probe21.c 头注释）
MAGIC, SEQ, DONE, FN, ARG, SCHED = 0x1000, 0x1008, 0x1010, 0x1018, 0x1020, 0x1028
RES, RET, CNT, LASTL = 0x1030, 0x1038, 0x1040, 0x1048
HARV, HIDX, ARMED = 0x1050, 0x1150, 0x1158
ENT = 0x400                      # 槽0 基址

if CMD == 'inject':
    assert rd(BASE + USAGE_OFF, len(USAGE_STR)) == USAGE_STR, 'usage 串不匹配（build 变了？）'
    g = rd(BASE + GADGET_RVA, 8)
    disp = struct.unpack_from('<i', g, 2)[0]
    assert g[:2] == b'\xff\x25' and GADGET_RVA + 6 + disp == DATA_SLOT_RVA, 'gadget 形态变了'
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
    # Init 导出 RVA（同 inject12 解析法）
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
    nfuncs, nnames, afunc, aname, aord = struct.unpack_from('<IIIII', data, eoff + 20)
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
    magic = struct.unpack('<I', rd(shm_va, 4))[0]      # 低 4 字节 = 'PROD'
    ver = struct.unpack('<I', rd(shm_va + 4, 4))[0]    # 高 4 字节 = 版本号
    print(f'[+] shm @ {shm_va:#x} magic={magic:#x} ver={ver}（expect PROD/21）')
    assert magic == 0x50524F44 and ver == 21
    print(f'[OK] 后续命令用: python pump21.py {PID} <cmd> {shm_va:x}')
elif CMD == 'arm':
    # 挂槽：slot=.data 槽，orig_vm=目标 c.f，c.f(闭包+0x30)→gadget
    # 可选第 4 参 = 目标 c.f RVA hex（默认 UnitHealth；strfind=0x4428b10）
    # 可选第 5 参 = gadget RVA（冷槽模式：cold_slot_scan.py 选出的冷 thunk）
    # 可选第 6 参 = 冷槽 RVA（缺省沿用热槽 0x5f7dbc0）
    # 可选第 7 参 = 显式闭包地址（env 表走查的权威结果，跳过扫描+形状验证）
    EXPLICIT = sys.argv[7].split(',') if len(sys.argv) > 7 else None
    CF_RVA_T = int(sys.argv[4], 16) if len(sys.argv) > 4 else CF_RVA
    GADGET_RVA_T = int(sys.argv[5], 16) if len(sys.argv) > 5 else GADGET_RVA
    DATA_SLOT_RVA_T = int(sys.argv[6], 16) if len(sys.argv) > 6 else DATA_SLOT_RVA
    CF = BASE + CF_RVA_T
    assert rd(BASE + USAGE_OFF, len(USAGE_STR)) == USAGE_STR, 'usage 串不匹配'
    if EXPLICIT:
        good = [int(x, 16) for x in EXPLICIT if x]
        for c in good:
            tt = rd(c + 0x10, 1)
            cf = q(c + 0x30)
            print(f'[env] 闭包 {c:#x}: tt={tt.hex() if tt else "?"} c.f={cf:#x} (期望 {CF:#x})')
            assert tt and tt[0] == 6, 'tt≠6，不是闭包'
            assert cf == CF, 'c.f 与 CF 不符（env 表过期？）'
    else:
        # 扫 UnitHealth 闭包（gadget_arm2 同款）+ 21j 形状验证
        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                        ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
        k32.VirtualQueryEx.restype = ctypes.c_size_t
        k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
        regions = []; addr = 0; mbi = MBI()
        while addr < 0x7FFFFFF0000:
            if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                break
            b = mbi.BaseAddress or addr
            if mbi.State == 0x1000 and (mbi.Protect & 0xFF) not in (0x00, 0x01):
                regions.append((b, mbi.RegionSize))
            addr = b + max(mbi.RegionSize, 0x1000)
        closures = []; CH = 16 * 1024 * 1024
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
        print('[+] 扫描候选:', [hex(x) for x in good[:4]])
        # 21j 形状验证：[clo+0x00]∈映像(vtable) 拒绝
        real = []
        for c in good:
            first = q(c)
            if BASE <= first < BASE + 0x8b34000:
                print(f'    候选 {c:#x}: 拒（+0x00∈映像，C++ 对象）')
            else:
                real.append(c)
        good = real
        assert good, '无候选（用 env 表走查取显式地址，第 7 参）'
    print('[+] 目标闭包:', [hex(x) for x in good[:4]])
    wr(SHM_VA + ENT + 0x00, struct.pack('<Q', BASE + DATA_SLOT_RVA_T))
    wr(SHM_VA + ENT + 0xB8, struct.pack('<Q', CF))
    wr(SHM_VA + ENT + 0xC0, struct.pack('<Q', BASE + GADGET_RVA_T))
    wr(SHM_VA + 0x18, struct.pack('<i', 1))
    wr(SHM_VA + 0x28, struct.pack('<I', 0))
    wr(SHM_VA + 0x10, struct.pack('<I', 3))            # arm cmd
    for _ in range(200):
        if dq(SHM_VA + 0x28) in (2, 3):
            break
        time.sleep(0.05)
    print('[+] arm status =', dq(SHM_VA + 0x28), '| 槽现值 =', hex(q(BASE + DATA_SLOT_RVA_T)))
    # 21j 逐个 patch + vm_cnt 验活：不活立即还原换下一个（避免误 patch 停留）
    winners = []
    v0 = dq(SHM_VA + ENT + 0xB0)
    for clo in good[:2]:
        ok = wr(clo + 0x30, struct.pack('<Q', BASE + GADGET_RVA_T))
        print(f'[+] c.f {clo + 0x30:#x} = gadget ->', ok)
        got = False
        for _ in range(80):
            if dq(SHM_VA + ENT + 0xB0) > v0:
                got = True; break
            time.sleep(0.1)
        if got:
            print(f'[OK] 该闭包活了：vm_cnt {v0} → {dq(SHM_VA + ENT + 0xB0)}')
            winners.append(clo); v0 = dq(SHM_VA + ENT + 0xB0)
        else:
            print(f'[!] 无调用，还原 {clo + 0x30:#x} = CF')
            wr(clo + 0x30, struct.pack('<Q', CF))
    if not winners:
        print('⚠ 没有闭包被调用（进游戏动一下再 arm，或换 API）')
    print(f'[SAVED] closures={",".join(hex(x + 0x30) for x in winners)}')
elif CMD == 'status':
    print(f'magic={q(SHM_VA + MAGIC):#x} armed={dq(SHM_VA + ARMED)} cmd_seq={q(SHM_VA + SEQ)} done_seq={q(SHM_VA + DONE)}')
    print(f'result={q(SHM_VA + RES)} ret_eax={q(SHM_VA + RET):#x} exec_cnt={q(SHM_VA + CNT)} last_L={q(SHM_VA + LASTL):#x}')
    print(f'harvest_idx={dq(SHM_VA + HIDX)} vm_cnt={dq(SHM_VA + ENT + 0xB0)} tap_cnt={dq(SHM_VA + 0x0C)}')
elif CMD == 'harvest':
    idx = dq(SHM_VA + HIDX)
    print(f'harvest_idx={idx}')
    for k in range(min(16, max(idx, 1))):
        i = (idx - 1 - k) & 15
        f, a = q(SHM_VA + HARV + i * 16), q(SHM_VA + HARV + i * 16 + 8)
        if f or a:
            print(f'  [{-k}] fn={f:#x} arg={a:#x}')
elif CMD == 'pumparm':
    wr(SHM_VA + 0x10, struct.pack('<I', 5))
    for _ in range(100):
        if dq(SHM_VA + ARMED):
            print('[OK] 泵已 arm'); break
        time.sleep(0.05)
    else:
        print('⚠ arm 超时')
elif CMD == 'submit':
    fn = int(sys.argv[4], 16)
    arg = int(sys.argv[5], 16) if len(sys.argv) > 5 else 0
    # 第 6 参 = sched 字段：缺省调度器 VA（调度器模式）；传 1 = 直调模式
    # （sched&1 → C 侧直接 fn(L)，绕开调度器+校验器。2026-11-24 二崩教训：
    # 调度器模式下 fn 必须是闭包对象，传 c.f 代码指针 = 调度器按 Closure
    # 解引用垃圾必崩——直调模式必须显式传 sched=1）
    sched = int(sys.argv[6], 16) if len(sys.argv) > 6 else BASE + SCHED_RVA
    # 第五崩教训（27616，submit 传 RVA 没加 BASE）：fn/sched 自动补 BASE。
    # 只在明显是 RVA（< BASE）时修正，1 是直调标记保持原样。
    if fn < BASE:
        fn += BASE
        print(f'[!] fn 规范化为 VA: {fn:#x}')
    if sched != 1 and sched < BASE:
        sched += BASE
        print(f'[!] sched 规范化为 VA: {sched:#x}')
    # 第 7 参 = ARG2（double bits，21h +0x1160）：非 0 时注入 arg2 为 number TValue
    arg2 = int(sys.argv[7], 16) if len(sys.argv) > 7 else 0
    wr(SHM_VA + 0x1160, struct.pack('<Q', arg2))
    wr(SHM_VA + FN, struct.pack('<Q', fn))
    wr(SHM_VA + ARG, struct.pack('<Q', arg))
    wr(SHM_VA + SCHED, struct.pack('<Q', sched))
    wr(SHM_VA + RES, struct.pack('<Q', 0))
    seq = q(SHM_VA + SEQ) + 1
    wr(SHM_VA + SEQ, struct.pack('<Q', seq))
    print(f'提交 fn={fn:#x} arg={arg:#x} arg2={arg2:#x} seq={seq}...')
    for _ in range(100):
        if q(SHM_VA + DONE) == seq:
            res = q(SHM_VA + RES); ret = q(SHM_VA + RET)
            print(f'结果: {"OK" if res == 1 else "ERR" if res == 2 else "拒绝" if res == 3 else res} ret_eax={ret:#x}')
            break
        time.sleep(0.05)
    else:
        print('⚠ 超时未消费（VM 无调用经过热槽？泵未 arm？）')
elif CMD == 'disarm':
    # 第 4 参 = 闭包列表；第 5 参 = 挂载时的 c.f RVA；第 6 参 = 挂载时的槽 RVA（冷槽模式必传）
    SLOT_RVA_T = int(sys.argv[6], 16) if len(sys.argv) > 6 else DATA_SLOT_RVA
    wr(SHM_VA + 0x10, struct.pack('<I', 6))            # 泵 disarm
    time.sleep(0.2)
    wr(SHM_VA + ENT + 0x00, struct.pack('<Q', BASE + SLOT_RVA_T))
    clo_list = sys.argv[4].split(',') if len(sys.argv) > 4 else []
    # 第 5 参 = 挂载时的 c.f RVA（还原闭包用；必须与 arm 一致，否则写错函数）
    cf_rva = int(sys.argv[5], 16) if len(sys.argv) > 5 else CF_RVA
    for cs in clo_list:
        if cs:
            wr(int(cs, 16), struct.pack('<Q', BASE + cf_rva))
    wr(SHM_VA + 0x10, struct.pack('<I', 4))            # 槽还原 cmd
    for _ in range(200):
        if dq(SHM_VA + 0x28) in (2, 3):
            break
        time.sleep(0.05)
    print('[+] disarm 完成 | 槽还原 =', hex(q(BASE + SLOT_RVA_T)),
          '| 应等于', hex(BASE + CF_RVA))
else:
    print(__doc__)
