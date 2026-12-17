# -*- coding: utf-8 -*-
# hook_arm2.py — hook 通道 v2.4：手工 setjmp 保护 + 协议正确的 Lua 调用
#
# 根因（tools/crash_41552_analysis.md）：
#   v1 把引擎包装器 c.f 0x6965e0 当裸函数调。包装器经伪索引 -10003
#   （curr_func 的 upvalue[0]，TValue @ closure+0x38）取真身闭包转发。hook 上下文
#   curr_func 是被打断帧的 LClosure，closure+0x38 = upvals[0] 槽被当 TValue 解释
#   → 垃圾 tt=0x18 → precall 走 __call → G->mt[0x18] 溅射 G->tm[15]="__concat"
#   → luaH_getstr 把字符串当表 → [str+0x28]=NULL → AV @0x20。
#
# v2.4 实测演进：
#   v2.2/v2.3 用调度器 0x42c36c0 做保护壳 → 实测（noop 面包屑）证明调度器**从不
#   返回调用方**（协程/fiber 语义：stub2 执行完、[L+0xd0] 被恢复、游戏存活，但
#   callhook/shellcode_main 帧被整体跳过，allowhook 永久=0）。调度器不可用。
#   v2.4：单 shellcode，手工复刻调度器的错误保护节点：
#     node@栈: prev@+0, jmp_buf@+0x10（0x100B，call 0x446fa00(rcx=buf, rdx=0) 生成，
#     buf[0]=0 走 longjmp 0x446f8f0 快路径，落点 eax=errcode）。
#     [L+0xd0] = node → 施法 throw 落回 setjmp 之后 → 恢复 errorJmp → errcode/done。
#   调用协议：L->top 构造 func TValue(val=CastSpellByID CClosure, tt=6)
#     + arg TValue(double 1006, tt=3)，top+=0x30，luaD_call(0x42c2a10)(L, func槽, 0)，
#     precall 正确建立 curr_func=CClosure → -10003 upvalue[0] 合法。
#
# cmd block @ code_page+0x200：
#   +0x00 counter  +0x08 flag(byte)  +0x10 closure  +0x18 arg位型
#   +0x20 done  +0x28 errcode  +0x30 stage(11=noop/12=pre-call/13=post-call/14=throw已接)
#   +0x40 mode(0=cast, 1=noop)
#
# 用法：
#   python hook_arm2.py <pid> arm | status | closures | call [spellid] [--noop] | disarm
import ctypes, ctypes.wintypes as wt, struct, sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ARGS = sys.argv[3:]
CMD = sys.argv[2] if len(sys.argv) > 2 else 'arm'
PID = int(sys.argv[1])

SCHED_RVA = 0x42c36c0
LUA_D_CALL_RVA = 0x42c2a10
SETJMP_RVA = 0x446fa00
GADGET_SCAN_RVA = 0x449e798
SLOT1_RVA = 0x874a708
L_ANCHOR_RVAS = (0x65481b0, 0x65481e0, 0x828b6f8)
STATE = 'hook_arm2_state.json'
CB_OFF = 0x200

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

def build_shellcode_v24(code_page, setjmp_va, call_va):
    cb = code_page + CB_OFF
    sc = bytearray()
    # ---- hook 入口 (rcx=L, rdx=&ar) ----
    sc += b'\x53'                                        # push rbx
    sc += b'\x56'                                        # push rsi
    sc += b'\x48\x81\xec\x38\x01\x00\x00'                # sub rsp, 0x138
    sc += b'\x48\x89\xcb'                                # mov rbx, rcx            rbx = L
    sc += b'\x48\xbe' + struct.pack('<Q', cb)            # mov rsi, cmd_block
    sc += b'\x48\xff\x06'                                # inc qword [rsi]         计数器
    sc += b'\x80\x7e\x08\x01'                            # cmp byte [rsi+8], 1
    jne_out = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .out2（rel32，后回填）
    sc += b'\xc6\x46\x08\x00'                            # mov byte [rsi+8], 0     清 flag
    # --- setjmp 节点（node @ rsp: prev@+0, buf@+0x10, 划水区@+0x120）---
    sc += b'\x48\x8b\x83\xd0\x00\x00\x00'                # mov rax, [rbx+0xd0]     prev（disp32）
    sc += b'\x48\x89\x04\x24'                            # mov [rsp], rax
    sc += b'\x48\xc7\x44\x24\x10\x00\x00\x00\x00'        # mov qword [rsp+0x10], 0 buf[0]=0
    sc += b'\x48\x8d\x4c\x24\x10'                        # lea rcx, [rsp+0x10]
    sc += b'\x45\x31\xd2'                                # xor r10d, r10d
    sc += b'\x4c\x89\xd2'                                # mov rdx, r10
    sc += b'\x48\xb8' + struct.pack('<Q', setjmp_va)     # mov rax, setjmp
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x85\xc0'                                    # test eax, eax
    jne_threw = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .threw（rel32，后回填）
    # --- 正常路径 ---
    sc += b'\x48\x89\xa3\xd0\x00\x00\x00'                # mov [rbx+0xd0], rsp     errorJmp = node（disp32）
    sc += b'\x48\x83\x7e\x40\x01'                        # cmp qword [rsi+0x40], 1 noop?
    jne_docast = len(sc)
    sc += b'\x75\x00'                                    # jne .docast（rel8，后回填）
    sc += b'\x48\xc7\x46\x30\x11\x00\x00\x00'            # stage=0x11 noop
    jmp_finish = len(sc)
    sc += b'\xe9\x00\x00\x00\x00'                        # jmp .finish（rel32，后回填）
    # .docast:
    sc += b'\x48\x8b\x43\x28'                            # mov rax, [rbx+0x28]     func 槽
    sc += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]     closure
    sc += b'\x48\x89\x08'                                # mov [rax], rcx
    sc += b'\x48\xc7\x40\x08\x06\x00\x00\x00'            # mov qword [rax+8], 6
    sc += b'\x48\xc7\x40\x10\x00\x00\x00\x00'            # mov qword [rax+0x10], 0
    sc += b'\x48\x8b\x4e\x18'                            # mov rcx, [rsi+0x18]     arg 位型
    sc += b'\x48\x89\x48\x18'                            # mov [rax+0x18], rcx
    sc += b'\x48\xc7\x40\x20\x03\x00\x00\x00'            # mov qword [rax+0x20], 3
    sc += b'\x48\xc7\x40\x28\x00\x00\x00\x00'            # mov qword [rax+0x28], 0
    sc += b'\x48\x83\x43\x28\x30'                        # add qword [rbx+0x28], 0x30
    sc += b'\x48\x83\x7e\x40\x03'                        # cmp qword [rsi+0x40], 3 mode==3(清mask施法)?
    jne_m3 = len(sc)
    sc += b'\x75\x00'                                    # jne .m0
    sc += b'\xc6\x43\x7d\x00'                            # mov byte [rbx+0x7d], 0  清 hookmask
    sc += b'\x48\xc7\x46\x30\x0c\x00\x00\x00'            # stage=12 pre-call
    sc += b'\x48\x89\x84\x24\x20\x01\x00\x00'            # mov [rsp+0x120], rax    存 func 槽
    sc += b'\x48\x89\xc2'                                # mov rdx, rax
    sc += b'\x45\x31\xc0'                                # xor r8d, r8d            nresults=0
    sc += b'\x48\x89\xd9'                                # mov rcx, rbx
    sc += b'\x48\xb8' + struct.pack('<Q', call_va)       # mov rax, luaD_call
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x48\x8b\x94\x24\x20\x01\x00\x00'            # mov rdx, [rsp+0x120]
    sc += b'\x48\x89\x53\x28'                            # mov [rbx+0x28], rdx     恢复 top
    sc += b'\xc6\x43\x7d\x01'                            # mov byte [rbx+0x7d], 1  复 hookmask
    sc[jne_m3 + 1] = 4                                   # 跳过4字节清mask指令
    sc += b'\x48\xc7\x46\x30\x0d\x00\x00\x00'            # stage=13 post-call
    finish = len(sc)                                     # .finish:
    # .finish:
    sc += b'\x48\x8b\x04\x24'                            # mov rax, [rsp]          prev
    sc += b'\x48\x89\xa3\xd0\x00\x00\x00'                # mov [rbx+0xd0], rax     恢复 errorJmp
    sc += b'\x48\xc7\x46\x28\x00\x00\x00\x00'            # errcode=0
    sc += b'\x48\xc7\x46\x20\x01\x00\x00\x00'            # done=1
    jmp_out2 = len(sc)
    sc += b'\xe9\x00\x00\x00\x00'                        # jmp .out2（rel32，后回填）
    # .threw:
    threw = len(sc)
    sc += b'\x48\x89\x84\x24\x20\x01\x00\x00'            # mov [rsp+0x120], rax    存 errcode
    sc += b'\x48\x8b\x04\x24'                            # mov rax, [rsp]          prev
    sc += b'\x48\x89\xa3\xd0\x00\x00\x00'                # mov [rbx+0xd0], rax     恢复 errorJmp
    sc += b'\x48\x8b\x84\x24\x20\x01\x00\x00'            # mov rax, [rsp+0x120]
    sc += b'\x48\x89\x46\x28'                            # mov [rsi+0x28], rax     errcode
    sc += b'\x48\xc7\x46\x30\x0e\x00\x00\x00'            # stage=14 throw 已接住
    sc += b'\x48\xc7\x46\x20\x01\x00\x00\x00'            # done=1
    # .out2:
    out2 = len(sc)
    struct.pack_into('<i', sc, jne_out + 2, out2 - (jne_out + 6))
    struct.pack_into('<i', sc, jne_threw + 2, threw - (jne_threw + 6))
    docast = jne_docast + 2 + 8 + 5                      # 跳过 stage11(8B)+jmp(5B)
    sc[jne_docast + 1] = (docast - (jne_docast + 2)) & 0xff
    struct.pack_into('<i', sc, jmp_finish + 1, finish - (jmp_finish + 5))
    struct.pack_into('<i', sc, jmp_out2 + 1, out2 - (jmp_out2 + 5))
    sc += b'\x48\x81\xc4\x38\x01\x00\x00'                # add rsp, 0x138
    sc += b'\x5e'                                        # pop rsi
    sc += b'\x5b'                                        # pop rbx
    sc += b'\xc3'                                        # ret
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
    d = rd(BASE + SETJMP_RVA, 3)
    assert d == bytes.fromhex('488911'), f'setjmp 首字节漂移: {d.hex()}'
    g1 = find_gadget1()
    assert g1, 'gadget1 定位失败'
    print(f'[+] gadget1={g1:#x}→[slot1 {SLOT1_VA:#x}]')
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
    print(f'[+] 原值: slot1={orig_slot1:#x} hook={orig_hook:#x} mask={orig_mask:#x} allow={orig_allow:#x}')
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = build_shellcode_v24(code_page, BASE + SETJMP_RVA, BASE + LUA_D_CALL_RVA)
    wpm(code_page, sc)
    wpm(code_page + CB_OFF, b'\x00' * 0x50)
    wpq(code_page + CB_OFF + 0x10, clo)
    wpq(code_page + CB_OFF + 0x18, struct.unpack('<Q', struct.pack('<d', 1006.0))[0])
    print(f'[+] shellcode @ {code_page:#x}（{len(sc)}B），cmd_block @ {code_page + CB_OFF:#x}')
    wpq(SLOT1_VA, code_page)
    wpq(L + 0x88, g1)
    wpm(L + 0x7d, bytes([orig_mask | 1]))
    wpm(L + 0x7e, b'\x01')
    print(f'[+] 已挂载: hook=gadget1 {g1:#x}, slot1=shellcode, mask={orig_mask | 1:#x}, allow=1')
    json.dump({'pid': PID, 'L': L, 'code_page': code_page, 'gadget1': g1,
               'closure': clo, 'cf': cf,
               'orig_slot1': orig_slot1, 'orig_hook': orig_hook,
               'orig_mask': orig_mask, 'orig_allow': orig_allow},
              open(STATE, 'w'), indent=1)
    print('[OK] arm 完成')

elif CMD == 'status':
    st = json.load(open(STATE))
    cp = st['code_page']; cb = cp + CB_OFF
    alive = process_alive()
    print(f"alive={alive}  L={st['L']:#x}  hook={q(L + 0x88):#x}  mask={b1(L + 0x7d):#x}  allow={b1(L + 0x7e):#x}  slot1={q(SLOT1_VA):#x}")
    print(f"errorJmp[L+0xd0]={q(L + 0xd0):#x}")
    print(f"counter={q(cb)}  flag={b1(cb + 8):#x}  closure={q(cb + 0x10):#x}  arg={q(cb + 0x18):#x}")
    print(f"done={q(cb + 0x20)}  errcode={q(cb + 0x28):#x}  stage={q(cb + 0x30)}  mode={q(cb + 0x40)}")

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
    fake = '--fake' in ARGS
    nums = [a for a in ARGS if not a.startswith('--')]
    ARG = int(nums[0], 0) if nums else 1006
    st = json.load(open(STATE))
    cp = st['code_page']; cb = cp + CB_OFF
    clo = st['closure']
    if fake:
        # 伪造 C 闭包 @页+0x300：tt=6, isC=1, nup=0, f=映像内 ret0 stub
        fk = cp + 0x300
        wpq(fk, 0)                                   # next
        wpq(fk + 8, 0)
        wpm(fk + 0x10, bytes([6, 1, 1, 0]))          # tt=6, marked, isC=1, nup=0
        wpq(fk + 0x18, 0)
        wpq(fk + 0x20, 0)
        wpq(fk + 0x28, 0)
        wpq(fk + 0x30, BASE + 0x2dce00)              # f = ret0 stub
        clo = fk
    elif len(nums) > 1:
        clo = int(nums[1], 16)
    argbits = struct.unpack('<Q', struct.pack('<d', float(ARG)))[0]
    mode = 1 if noop else 0
    print(f'[+] 提交: closure={clo:#x} arg={ARG} (bits {argbits:#x}) mode={mode}')
    wpq(cb + 0x10, clo)
    wpq(cb + 0x18, argbits)
    wpq(cb + 0x20, 0)
    wpq(cb + 0x28, 0)
    wpq(cb + 0x30, 0)
    wpq(cb + 0x40, mode)
    wpm(cb + 8, b'\x01')
    c0 = q(cb)
    for i in range(150):
        time.sleep(0.1)
        done = q(cb + 0x20)
        if done == 1:
            err = q(cb + 0x28)
            print(f'[OK] 通道完成: counter={q(cb)} (Δ{q(cb) - c0})  errcode={err:#x} ({err})'
                  f'  stage={q(cb + 0x30)}'
                  + ('' if err == 0 else '  ← 施法抛错但被 setjmp 接住，游戏存活'))
            break
        if not process_alive():
            print(f'[!!] 游戏进程死亡: stage={q(cb + 0x30)}  counter={q(cb)}')
            sys.exit(2)
    else:
        print(f'[!] 15s 未完成: stage={q(cb + 0x30)} counter={q(cb)}')

elif CMD == 'disarm':
    st = json.load(open(STATE))
    wpm(L + 0x7e, bytes([st['orig_allow']]))
    wpm(L + 0x7d, bytes([st['orig_mask']]))
    wpq(L + 0x88, st['orig_hook'])
    wpq(SLOT1_VA, st['orig_slot1'])
    os.remove(STATE)
    print('[OK] 已还原（hook/mask/allow/slot1）')

else:
    print(f'未知命令 {CMD}')
