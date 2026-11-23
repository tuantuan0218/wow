# -*- coding: utf-8 -*-
# hook_arm.py — hook 通道实弹驱动（用户已于本会话 AskUserQuestion 授权「全套实弹」）
#
# 架构（HANDOFF 增量 33）：
#   callhook 0x42c2b10: hook=[L+0x88], allowhook=[L+0x7e], hookmask=[L+0x7d]
#   L->hook = 映像内 gadget 0x449e79d（jmp [0x874a708]，过校验器）
#   [0x874a708] = VirtualAllocEx 的 shellcode（槽值不经校验，21 系已证 slot patch 安全）
#   shellcode: hook(L,&ar) 入口；计数器++; 有命令才调 scheduler(L, fn, arg)
#
# 用法：
#   python hook_arm.py <pid> arm                 # 挂载（四项 WPM）
#   python hook_arm.py <pid> status              # 看计数器/字段
#   python hook_arm.py <pid> closures            # 走查 gt 拿 API 闭包 c.f
#   python hook_arm.py <pid> call <fn_rva_hex> <arg>   # 提交命令（等待执行）
#   python hook_arm.py <pid> disarm              # 还原
import ctypes, ctypes.wintypes as wt, struct, sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

CMD = sys.argv[2] if len(sys.argv) > 2 else 'arm'
PID = int(sys.argv[1])

SCHED_RVA = 0x42c36c0
GADGET_SCAN_RVA = 0x449e798   # 在此后 0x20 内找 ff 25 → slot
SLOT_RVA = 0x874a708
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
STATE = 'hook_arm_state.json'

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

def wpm(va, data):
    ok = k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), None)
    assert ok, f'WPM fail @ {va:#x}'

def wpq(va, val):
    wpm(va, struct.pack('<Q', val))

def find_L():
    for rva in L_ANCHOR_RVAS:
        cand = q(BASE + rva)
        if not (0x100000000 < cand < 0x800000000000):
            continue
        gt = q(cand + 0x90)
        if not (0x100000000 < gt < 0x800000000000):
            continue
        tt = b1(gt + 0x10)
        if tt == 5:
            return cand
    return None

def find_gadget():
    """返回 gadget 入口 VA（jmp [slot] 的 ff 25 精确定位）"""
    d = rd(BASE + GADGET_SCAN_RVA, 0x20)
    for i in range(len(d) - 6):
        if d[i] == 0xff and d[i + 1] == 0x25:
            disp = struct.unpack_from('<I', d, i + 2)[0]
            target = (GADGET_SCAN_RVA + i + 6 + disp) & 0xffffffff
            if target == SLOT_RVA:
                return BASE + GADGET_SCAN_RVA + i
    return None

def build_shellcode(code_page, sched_va):
    """shellcode：rcx=L 入口。命令块 @ code_page+0x80"""
    cb = code_page + 0x80
    sc = b''
    sc += b'\x53'                                      # push rbx
    sc += b'\x48\xbb' + struct.pack('<Q', cb)          # mov rbx, cmd_block
    sc += b'\x48\xff\x03'                              # inc qword [rbx]
    sc += b'\x80\x7b\x08\x01'                          # cmp byte [rbx+8], 1
    off_out = None
    jne_pos = len(sc)
    sc += b'\x75\x00'                                  # jne .out（稍后回填）
    sc += b'\xc6\x43\x08\x00'                          # mov byte [rbx+8], 0
    sc += b'\x48\x8b\x53\x10'                          # mov rdx, [rbx+0x10]
    sc += b'\x4c\x8b\x43\x18'                          # mov r8, [rbx+0x18]
    sc += b'\x49\xb9' + struct.pack('<Q', sched_va)    # mov r9, scheduler
    sc += b'\x48\x83\xec\x20'                          # sub rsp, 0x20
    sc += b'\x41\xff\xd1'                              # call r9
    sc += b'\x48\x83\xc4\x20'                          # add rsp, 0x20
    sc += b'\x89\x43\x20'                              # mov [rbx+0x20], eax
    rel = len(sc) - (jne_pos + 2)
    sc = sc[:jne_pos + 1] + bytes([rel]) + sc[jne_pos + 2:]
    sc += b'\x5b'                                      # pop rbx
    sc += b'\xc3'                                      # ret
    assert len(sc) < 0x80, f'shellcode 超长: {len(sc)}'
    return sc

L = find_L()
assert L, 'L 未找到（跑 find_l2.py）'
print(f'[+] L = {L:#x}')
SLOT_VA = BASE + SLOT_RVA

if CMD == 'arm':
    if os.path.exists(STATE):
        print(f'[!] 已有状态文件 {STATE}，先 disarm')
        sys.exit(1)
    gadget = find_gadget()
    assert gadget, 'gadget 定位失败（ff 25 → slot 未找到）'
    orig_slot = q(SLOT_VA)
    orig_hook = q(L + 0x88)
    orig_mask = b1(L + 0x7d)
    orig_allow = b1(L + 0x7e)
    print(f'[+] 原值: slot={orig_slot:#x} hook={orig_hook:#x} mask={orig_mask:#x} allow={orig_allow:#x}')
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = build_shellcode(code_page, BASE + SCHED_RVA)
    wpm(code_page, sc)
    wpm(code_page + 0x80, b'\x00' * 0x40)
    print(f'[+] shellcode @ {code_page:#x}（{len(sc)}B），命令块 @ {code_page + 0x80:#x}')
    # 挂载顺序：slot → hook → mask → allowhook
    wpq(SLOT_VA, code_page)
    wpq(L + 0x88, gadget)
    wpm(L + 0x7d, bytes([orig_mask | 1]))
    wpm(L + 0x7e, b'\x01')
    print(f'[+] 已挂载: hook=gadget {gadget:#x}, slot=shellcode, mask={orig_mask | 1:#x}, allow=1')
    json.dump({'pid': PID, 'L': L, 'code_page': code_page, 'gadget': gadget,
               'orig_slot': orig_slot, 'orig_hook': orig_hook,
               'orig_mask': orig_mask, 'orig_allow': orig_allow},
              open(STATE, 'w'), indent=1)
    print('[OK] arm 完成')

elif CMD == 'status':
    st = json.load(open(STATE))
    cp = st['code_page']
    print(f"L={L:#x}  hook={q(L + 0x88):#x}  mask={b1(L + 0x7d):#x}  allow={b1(L + 0x7e):#x}  slot={q(SLOT_VA):#x}")
    print(f"counter={q(cp + 0x80):#x} ({q(cp + 0x80)})  flag={b1(cp + 0x88):#x}  result={struct.unpack('<I', rd(cp + 0xa0, 4) or b'\\x00\\x00\\x00\\x00')[0]:#x}")

elif CMD == 'closures':
    WANT = {b'UnitHealth', b'strfind', b'CastSpell', b'CastSpellByID', b'RunScript',
            b'GetTime', b'GetSpellBookItemName', b'UseAction', b'UnitCastingInfo'}
    gt = q(L + 0x90)
    print(f'gt = {gt:#x}')
    node = q(gt, 0x28)
    res = {}
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if not nz or nz not in WANT:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        cf = q(vptr, 0x30)
        res[nz.decode()] = {'closure': hex(vptr), 'cf': hex(cf),
                            'cf_rva': hex(cf - BASE) if BASE <= cf < BASE + 0x10000000 else None}
        print(f'{nz.decode():24s} closure={vptr:#x} cf={cf:#x} (rva {cf - BASE:#x})')
    json.dump(res, open('gt_closures_now.json', 'w'), indent=1)
    print('saved gt_closures_now.json')

elif CMD == 'call':
    FN = int(sys.argv[3], 16)
    ARG = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0
    st = json.load(open(STATE))
    cp = st['code_page']
    wpq(cp + 0x90, BASE + FN)
    wpq(cp + 0x98, ARG)
    wpm(cp + 0x88, b'\x01')
    c0 = q(cp + 0x80)
    for i in range(50):
        time.sleep(0.1)
        if b1(cp + 0x88) == 0:
            r = struct.unpack('<I', rd(cp + 0xa0, 4) or b'\x00\x00\x00\x00')[0]
            print(f'[OK] 已执行: counter={q(cp + 0x80)} result(eax)={r:#x} ({r})')
            break
    else:
        print(f'[!] 5s 未执行（hook 没被调用？）counter={q(cp + 0x80)}')

elif CMD == 'flash':
    # arm-flash：arm -> 等计数上涨 -> 立即 disarm，暴露窗口最小化
    import time as _t
    gadget = find_gadget()
    assert gadget, 'gadget 定位失败'
    orig_slot = q(SLOT_VA)
    orig_hook = q(L + 0x88)
    orig_mask = b1(L + 0x7d)
    orig_allow = b1(L + 0x7e)
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = build_shellcode(code_page, BASE + SCHED_RVA)
    wpm(code_page, sc)
    wpm(code_page + 0x80, b'\x00' * 0x40)
    wpq(SLOT_VA, code_page)
    wpq(L + 0x88, gadget)
    wpm(L + 0x7d, bytes([orig_mask | 1]))
    wpm(L + 0x7e, b'\x01')
    c0 = q(code_page + 0x80)
    armed = _t.time()
    grew = False
    for i in range(20):
        _t.sleep(0.25)
        if q(code_page + 0x80) > c0:
            grew = True
            break
    exposure = _t.time() - armed
    # 立即还原
    wpm(L + 0x7e, bytes([orig_allow]))
    wpm(L + 0x7d, bytes([orig_mask]))
    wpq(L + 0x88, orig_hook)
    wpq(SLOT_VA, orig_slot)
    print(f'[flash] 暴露 {exposure:.2f}s，计数 {q(code_page + 0x80) - c0} 次上涨={grew}')
    print('[OK] 已还原全部四项')

elif CMD == 'disarm':
    st = json.load(open(STATE))
    wpm(L + 0x7e, bytes([st['orig_allow']]))
    wpm(L + 0x7d, bytes([st['orig_mask']]))
    wpq(L + 0x88, st['orig_hook'])
    wpq(SLOT_VA, st['orig_slot'])
    os.remove(STATE)
    print('[OK] 已还原（hook/mask/allow/slot）')

else:
    print(f'未知命令 {CMD}')
