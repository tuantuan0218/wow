# -*- coding: utf-8 -*-
# hook_arm2.py — hook 通道 v2.3：双槽架构 + 调度器保护 + 面包屑 + noop 二分模式
#
# 根因（tools/crash_41552_analysis.md）：
#   v1 把引擎包装器 c.f 0x6965e0 当裸函数调。包装器经伪索引 -10003
#   （curr_func 的 upvalue[0]，TValue @ closure+0x38）取真身闭包转发。hook 上下文
#   curr_func 是被打断帧的 LClosure，closure+0x38 = upvals[0] 槽被当 TValue 解释
#   → 垃圾 tt=0x18 → precall 走 __call → G->mt[0x18] 溅射 G->tm[15]="__concat"
#   → luaH_getstr 把字符串当表 → [str+0x28]=NULL → AV @0x20。
#
# v2.3（双槽）：
#   hook 路径: L+0x88 = gadget1(0x449e79d) → [slot1(0x874a708)] → shellcode_main
#   shellcode_main: 计数++; flag==1 → 清 flag → 面包屑=1 → scheduler(L, gadget2, 0)
#     （调度器：交换错误链 + setjmp + 校验器；任何 luaD_throw 被接住返回错误码）
#   返回 → 面包屑=2 → errcode/done=1。
#   gadget2 → [slot2] → stub2（shellcode 页内）：
#     enable 门 → mode（0=施法 / 1=noop 二分）→ 面包屑 11/12/13 →
#     mode0: 在 L->top 构造 func TValue(val=closure,tt=6)+arg TValue(double,tt=3)，
#            top+=0x30，luaD_call(0x42c2a10)(L, func槽, 0)，恢复 top，面包屑=13。
#
# cmd block @ code_page+0x100：
#   +0x00 counter  +0x08 flag(byte)  +0x10 closure  +0x18 arg位型
#   +0x20 done     +0x28 errcode     +0x30 enable(byte)  +0x38 stage_stub2(qword)
#   +0x40 stage_main(qword)  +0x48 mode(qword: 0=cast, 1=noop)
#
# 用法：
#   python hook_arm2.py <pid> arm
#   python hook_arm2.py <pid> status
#   python hook_arm2.py <pid> closures
#   python hook_arm2.py <pid> call [spellid] [closure_hex] [--noop]
#   python hook_arm2.py <pid> disarm
import ctypes, ctypes.wintypes as wt, struct, sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ARGS = sys.argv[3:]
CMD = sys.argv[2] if len(sys.argv) > 2 else 'arm'
PID = int(sys.argv[1])

SCHED_RVA = 0x42c36c0
LUA_D_CALL_RVA = 0x42c2a10
RET0_STUB_RVA = 0x2dce00
GADGET_SCAN_RVA = 0x449e798
SLOT1_RVA = 0x874a708
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
CB_OFF = 0x200
STATE = 'hook_arm2_state.json'
FN2_OFF = 0x60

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
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    assert mods[0], 'EnumProcessModulesEx 空——进程已死？'
    mi = MI()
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

def process_alive():
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
    code = wt.DWORD(0)
    hh = k32.OpenProcess(0x0400, False, PID)
    if not hh:
        return False
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259

def sections():
    d = rd(BASE, 0x400)
    e = struct.unpack_from('<I', d, 0x3C)[0]
    assert d[e:e+4] == b'PE\0\0', 'PE 头错'
    nsec = struct.unpack_from('<H', d, e + 6)[0]
    optsz = struct.unpack_from('<H', d, e + 20)[0]
    out = []
    for i in range(nsec):
        o = e + 24 + optsz + i * 40
        name = d[o:o+8].rstrip(b'\x00').decode()
        vsize, va, rawsz = struct.unpack_from('<III', d, o + 8)
        chars = struct.unpack_from('<I', d, o + 36)[0]
        out.append((name, va, vsize, chars))
    return out

SECS = sections()

def find_L():
    for rva in L_ANCHOR_RVAS:
        cand = q(BASE + rva)
        if not (0x100000000 < cand < 0x800000000000):
            continue
        gt = q(cand + 0x90)
        if not (0x100000000 < gt < 0x800000000000):
            continue
        if b1(gt + 0x10) == 5:
            return cand
    return None

def find_gadget1():
    d = rd(BASE + GADGET_SCAN_RVA, 0x20)
    for i in range(len(d) - 6):
        if d[i] == 0xff and d[i + 1] == 0x25:
            disp = struct.unpack_from('<I', d, i + 2)[0]
            if (GADGET_SCAN_RVA + i + 6 + disp) & 0xffffffff == SLOT1_RVA:
                return BASE + GADGET_SCAN_RVA + i
    return None

def pick_gadget2():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gadget_hits.json')
    cand = json.load(open(here))['jmp']
    ret0 = BASE + RET0_STUB_RVA
    for e in cand:
        g, s = int(e[0], 16), int(e[1], 16)
        if g == 0x449e79d or s == SLOT1_RVA:
            continue
        sec = [x for x in SECS if x[1] <= s < x[1] + max(x[2], 1)]
        if not sec:
            continue
        name, va, vsize, chars = sec[0]
        if not (chars & 0x80000000) or (chars & 0x20000000):
            continue
        if q(BASE + s) != ret0:
            continue
        d = rd(BASE + g, 6)
        if len(d) == 6 and d[0] == 0xff and d[1] == 0x25 and \
           struct.unpack_from('<I', d, 2)[0] == (s - (g + 6)) & 0xffffffff:
            return BASE + g, BASE + s, name
    return None, None, None

def walk_gt(names):
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = {}
    want = {n: 1 for n in names}
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if not nz or nz not in want:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        cf = q(vptr, 0x30)
        res[nz.decode()] = (vptr, cf)
        want.pop(nz, None)
        if not want:
            break
    return res

def closure_diag(vptr):
    tt = b1(vptr + 0x10); isc = b1(vptr + 0x12); nup = b1(vptr + 0x13)
    uv0_tt = b1(vptr + 0x38 + 8)
    return tt, isc, nup, uv0_tt

def build_shellcode_v23(code_page, sched_va, call_va, g2_va):
    cb = code_page + CB_OFF
    sc = bytearray()
    # ---- hook 入口 (rcx=L, rdx=&ar) ----
    sc += b'\x53'                                        # push rbx
    sc += b'\x48\xbb' + struct.pack('<Q', cb)            # mov rbx, cmd_block
    sc += b'\x48\xff\x03'                                # inc qword [rbx]
    sc += b'\x80\x7b\x08\x01'                            # cmp byte [rbx+8], 1
    jne_pos = len(sc)
    sc += b'\x75\x00'                                    # jne .out
    sc += b'\xc6\x43\x08\x00'                            # mov byte [rbx+8], 0
    sc += b'\xc6\x43\x30\x01'                            # mov byte [rbx+0x30], 1  enable
    sc += b'\x48\xc7\x43\x40\x01\x00\x00\x00'            # 面包屑 main=1（进调度器前）
    sc += b'\x48\xba' + struct.pack('<Q', g2_va)         # mov rdx, gadget2
    sc += b'\x45\x31\xc0'                                # xor r8d, r8d
    sc += b'\x48\x83\xec\x20'                            # sub rsp, 0x20
    sc += b'\x48\xb8' + struct.pack('<Q', sched_va)      # mov rax, scheduler
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x48\x83\xc4\x20'                            # add rsp, 0x20
    sc += b'\x48\xc7\x43\x40\x02\x00\x00\x00'            # 面包屑 main=2（调度器已返回）
    sc += b'\x48\x98'                                    # cdqe
    sc += b'\x48\x89\x43\x28'                            # mov [rbx+0x28], rax     errcode
    sc += b'\x48\xc7\x43\x20\x01\x00\x00\x00'            # mov qword [rbx+0x20], 1 done
    sc[jne_pos + 1] = len(sc) - (jne_pos + 2)            # .out
    sc += b'\x5b'                                        # pop rbx
    sc += b'\xc3'                                        # ret
    assert len(sc) <= FN2_OFF, f'hook 段超长: {len(sc)}'
    # ---- stub2 (rcx=L, rdx=arg) ----
    while len(sc) < FN2_OFF:
        sc += b'\x90'
    s2 = bytearray()
    s2 += b'\x53'                                        # push rbx
    s2 += b'\x56'                                        # push rsi
    s2 += b'\x48\x83\xec\x28'                            # sub rsp, 0x28
    s2 += b'\x48\x89\xcb'                                # mov rbx, rcx            rbx = L
    s2 += b'\x48\xbe' + struct.pack('<Q', cb)            # mov rsi, cmd_block
    s2 += b'\x80\x7e\x30\x01'                            # cmp byte [rsi+0x30], 1
    jne2 = len(s2)
    s2 += b'\x75\x00'                                    # jne .out2
    s2 += b'\xc6\x46\x30\x00'                            # mov byte [rsi+0x30], 0
    s2 += b'\x48\x83\x7e\x48\x01'                        # cmp qword [rsi+0x48], 1 mode==noop?
    jne3 = len(s2)
    s2 += b'\x75\x00'                                    # jne .docast
    s2 += b'\x48\xc7\x46\x38\x11\x00\x00\x00'            # 面包屑 stub2=11（noop）
    s2 += b'\xe9\x00\x00\x00\x00'                        # jmp .out2（占位）
    jmp3 = len(s2)                                       # jmp 指令结束位置
    # .docast:
    s2 += b'\x48\x8b\x43\x28'                            # mov rax, [rbx+0x28]
    s2 += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]
    s2 += b'\x48\x89\x08'                                # mov [rax], rcx
    s2 += b'\x48\xc7\x40\x08\x06\x00\x00\x00'            # mov qword [rax+8], 6
    s2 += b'\x48\xc7\x40\x10\x00\x00\x00\x00'            # mov qword [rax+0x10], 0
    s2 += b'\x48\x8b\x4e\x18'                            # mov rcx, [rsi+0x18]
    s2 += b'\x48\x89\x48\x18'                            # mov [rax+0x18], rcx
    s2 += b'\x48\xc7\x40\x20\x03\x00\x00\x00'            # mov qword [rax+0x20], 3
    s2 += b'\x48\xc7\x40\x28\x00\x00\x00\x00'            # mov qword [rax+0x28], 0
    s2 += b'\x48\x83\x43\x28\x30'                        # add qword [rbx+0x28], 0x30
    s2 += b'\x48\xc7\x46\x38\x0c\x00\x00\x00'            # 面包屑 stub2=12（即将 luaD_call）
    s2 += b'\x48\x89\x44\x24\x20'                        # mov [rsp+0x20], rax
    s2 += b'\x48\x89\xc2'                                # mov rdx, rax
    s2 += b'\x45\x31\xc0'                                # xor r8d, r8d
    s2 += b'\x48\x89\xd9'                                # mov rcx, rbx
    s2 += b'\x48\xb8' + struct.pack('<Q', call_va)       # mov rax, luaD_call
    s2 += b'\xff\xd0'                                    # call rax
    s2 += b'\x48\x8b\x54\x24\x20'                        # mov rdx, [rsp+0x20]
    s2 += b'\x48\x89\x53\x28'                            # mov [rbx+0x28], rdx     恢复 top
    s2 += b'\x48\xc7\x46\x38\x0d\x00\x00\x00'            # 面包屑 stub2=13（luaD_call 已返回）
    out2 = len(s2)                                       # .out2 位置
    s2[jne2 + 1] = out2 - (jne2 + 2)
    s2[jne3 + 1] = (jne2 + 2 + 8 + 5) - (jne3 + 2)   # jne .docast（跨面包屑11+jmp）
    # jne3 的目标 = jne3+2 之后跳过「面包屑11(8B)+jmp(5B)」= jne2+2+8+5 的位置
    s2[jmp3 - 4:jmp3] = struct.pack('<i', out2 - jmp3)   # jmp .out2 rel32
    s2 += b'\x48\x83\xc4\x28'                            # add rsp, 0x28
    s2 += b'\x5e'                                        # pop rsi
    s2 += b'\x5b'                                        # pop rbx
    s2 += b'\xc3'                                        # ret
    assert len(s2) <= CB_OFF - FN2_OFF, f'stub2 段超长: {len(s2)}'
    sc += s2
    assert len(sc) < CB_OFF, f'shellcode 总长超限: {len(sc)}'
    return bytes(sc)

L = find_L()
assert L, 'L 未找到（角色可能未进世界）'
print(f'[+] L = {L:#x}')
SLOT1_VA = BASE + SLOT1_RVA

if CMD == 'arm':
    if os.path.exists(STATE):
        print(f'[!] 已有状态文件 {STATE}，先 disarm')
        sys.exit(1)
    d = rd(BASE + LUA_D_CALL_RVA, 5)
    assert d == bytes.fromhex('48895c2410'), f'luaD_call 首字节漂移: {d.hex()}'
    d = rd(BASE + SCHED_RVA, 5)
    assert d == bytes.fromhex('4c89442418'), f'scheduler 首字节漂移: {d.hex()}'
    g1 = find_gadget1()
    assert g1, 'gadget1 定位失败'
    g2, s2, secname = pick_gadget2()
    assert g2, 'gadget2/slot2 候选耗尽（无 ret-0 冷槽可覆盖）'
    print(f'[+] gadget1={g1:#x}→[slot1 {SLOT1_VA:#x}]   gadget2={g2:#x}→[slot2 {s2:#x}]（{secname}，原值=ret0 stub）')
    hit = walk_gt([b'CastSpellByID'])
    assert 'CastSpellByID' in hit, 'gt 走查未找到 CastSpellByID（角色可能未进世界）'
    clo, cf = hit['CastSpellByID']
    tt, isc, nup, uv0 = closure_diag(clo)
    print(f'[+] CastSpellByID closure={clo:#x} cf={cf:#x} (rva {cf - BASE:#x})')
    print(f'    closure tt={tt} isC={isc} nupvalues={nup} upvalue[0].tt={uv0}')
    assert tt == 6, f'closure tt={tt} 非 6'
    assert isc == 1, f'isC={isc}：非 C 闭包，-10003 协议不适用'
    assert nup is not None and nup >= 1, f'nupvalues={nup}，upvalue[0] 不存在'
    assert uv0 == 6, f'upvalue[0].tt={uv0} 非 6：真身闭包缺失'
    orig_slot1 = q(SLOT1_VA)
    orig_hook = q(L + 0x88)
    orig_mask = b1(L + 0x7d)
    orig_allow = b1(L + 0x7e)
    orig_slot2 = q(s2)
    print(f'[+] 原值: slot1={orig_slot1:#x} hook={orig_hook:#x} mask={orig_mask:#x} allow={orig_allow:#x} slot2={orig_slot2:#x}')
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = build_shellcode_v23(code_page, BASE + SCHED_RVA, BASE + LUA_D_CALL_RVA, g2)
    wpm(code_page, sc)
    wpm(code_page + CB_OFF, b'\x00' * 0x50)
    wpq(code_page + CB_OFF + 0x10, clo)
    wpq(code_page + CB_OFF + 0x18, struct.unpack('<Q', struct.pack('<d', 1006.0))[0])
    print(f'[+] shellcode @ {code_page:#x}（{len(sc)}B），cmd_block @ {code_page + CB_OFF:#x}')
    wpq(s2, code_page + FN2_OFF)
    wpq(SLOT1_VA, code_page)
    wpq(L + 0x88, g1)
    wpm(L + 0x7d, bytes([orig_mask | 1]))
    wpm(L + 0x7e, b'\x01')
    print(f'[+] 已挂载: hook=gadget1 {g1:#x}, slot1=main, slot2=stub2, mask={orig_mask | 1:#x}, allow=1')
    json.dump({'pid': PID, 'L': L, 'code_page': code_page, 'gadget1': g1,
               'gadget2': g2, 'slot2': s2, 'closure': clo, 'cf': cf,
               'orig_slot1': orig_slot1, 'orig_hook': orig_hook,
               'orig_mask': orig_mask, 'orig_allow': orig_allow, 'orig_slot2': orig_slot2},
              open(STATE, 'w'), indent=1)
    print('[OK] arm 完成')

elif CMD == 'status':
    st = json.load(open(STATE))
    cp = st['code_page']; cb = cp + CB_OFF
    alive = process_alive()
    print(f"alive={alive}  L={st['L']:#x}  hook={q(L + 0x88):#x}  mask={b1(L + 0x7d):#x}  allow={b1(L + 0x7e):#x}  slot1={q(SLOT1_VA):#x}  slot2={q(st['slot2']):#x}")
    print(f"errorJmp[L+0xd0]={q(L + 0xd0):#x}")
    print(f"counter={q(cb)}  flag={b1(cb + 8):#x}  closure={q(cb + 0x10):#x}  arg={q(cb + 0x18):#x}")
    print(f"done={q(cb + 0x20)}  errcode={q(cb + 0x28):#x}  enable={b1(cb + 0x30):#x}  stage_stub2={q(cb + 0x38)}  stage_main={q(cb + 0x40)}  mode={q(cb + 0x48)}")

elif CMD == 'closures':
    WANT = [b'UnitHealth', b'strfind', b'CastSpell', b'CastSpellByID', b'RunScript',
            b'GetTime', b'GetSpellBookItemName', b'UseAction', b'UnitCastingInfo']
    hit = walk_gt(WANT)
    out = {}
    for k, (v, cf) in sorted(hit.items()):
        out[k] = {'closure': hex(v), 'cf': hex(cf),
                  'cf_rva': hex(cf - BASE) if BASE <= cf < BASE + 0x10000000 else None}
        print(f"{k:24s} closure={v:#x} cf={cf:#x} (rva {cf - BASE:#x})")
    json.dump(out, open('gt_closures2_now.json', 'w'), indent=1)
    print('saved gt_closures2_now.json')

elif CMD == 'call':
    noop = '--noop' in ARGS
    nums = [a for a in ARGS if not a.startswith('--')]
    ARG = int(nums[0], 0) if nums else 1006
    st = json.load(open(STATE))
    cp = st['code_page']; cb = cp + CB_OFF
    clo = st['closure']
    if len(nums) > 1:
        clo = int(nums[1], 16)
    argbits = struct.unpack('<Q', struct.pack('<d', float(ARG)))[0]
    mode = 1 if noop else 0
    print(f'[+] 提交: closure={clo:#x} arg={ARG} (bits {argbits:#x}) mode={mode}')
    wpq(cb + 0x10, clo)
    wpq(cb + 0x18, argbits)
    wpq(cb + 0x20, 0)
    wpq(cb + 0x28, 0)
    wpq(cb + 0x38, 0)
    wpq(cb + 0x40, 0)
    wpq(cb + 0x48, mode)
    wpm(cb + 8, b'\x01')
    c0 = q(cb)
    for i in range(150):
        time.sleep(0.1)
        done = q(cb + 0x20)
        if done == 1:
            err = q(cb + 0x28)
            print(f'[OK] 通道完成: counter={q(cb)} (Δ{q(cb) - c0})  errcode={err:#x} ({err})'
                  f'  stage_main={q(cb + 0x40)}  stage_stub2={q(cb + 0x38)}'
                  + ('' if err == 0 else '  ← 施法抛错但被调度器接住，游戏存活'))
            break
        if not process_alive():
            print(f'[!!] 游戏进程死亡: stage_main={q(cb + 0x40)}  stage_stub2={q(cb + 0x38)}  counter={q(cb)}')
            sys.exit(2)
    else:
        print(f'[!] 15s 未完成: stage_main={q(cb + 0x40)} stage_stub2={q(cb + 0x38)} counter={q(cb)}')

elif CMD == 'disarm':
    st = json.load(open(STATE))
    wpm(L + 0x7e, bytes([st['orig_allow']]))
    wpm(L + 0x7d, bytes([st['orig_mask']]))
    wpq(L + 0x88, st['orig_hook'])
    wpq(SLOT1_VA, st['orig_slot1'])
    wpq(st['slot2'], st['orig_slot2'])
    os.remove(STATE)
    print('[OK] 已还原（hook/mask/allow/slot1/slot2）')

else:
    print(f'未知命令 {CMD}')
