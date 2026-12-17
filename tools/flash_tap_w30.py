# -*- coding: utf-8 -*-
# flash_tap.py — 闪修 c.f tap（v4 偷梁换柱）：把 strfind 闭包的 c.f 指针闪改为
# shellcode 页地址，游戏自己 precall 分发命中 tap 时，改写当前已盖章 CallInfo 的
# func 槽与参数（不嵌套新调用——嵌套 luaD_call 已被令牌守卫证伪），直接 call 目标
# 闭包的 c.f，eax 原样返回 precall，poscall 正常收算。patch 窗口 <2s/命令。
#
# 原理（flash_tap_report.md §8 + crash_41552_analysis.md §6.2/§9）：
#   1) 令牌守卫 0x42c2630 拦一切"非游戏发起"的 precallC——嵌套调用不继承令牌
#      （e2e stage=0xc div-trap 实证）；唯一合法上下文 = 游戏自己发起的调用
#   2) 偷梁换柱：复用本次已盖章调用的 CallInfo——ci->func 槽换目标闭包、栈上
#      重写参数，直调目标 c.f。包装器经 -10003 读 ci->func，协议天然成立
#   3) c.f patch 唯一死因 = 周期检测器 → patch 窗口毫秒~秒级
#
# cmd block @ code_page+0x400（v4.4 起：shellcode 531B 超 0x200 界，cb 后移）
#   +0x00 counter（哨兵命中数）+0x08 flag  +0x10 target_closure  +0x18 arg位型
#   +0x20 done  +0x28 errcode  +0x30 stage  +0x40 argmode  +0x48 orig_cf
#   argmode（v4.6）：0=写 number 双参 1=keep 原参槽不动 2=zero 无参（top=func+0x18）
#   3=string 单参（v4.6 新增：arg1.value=[cb+0x18] 预置 TString*、tt=4、top=func+0x30
#   —— RunScript 通道，万能 Lua 执行的前提）
#   ★教训：GetGameTime 零参 API 用 number 双参（number+nil）会触发严格校验抛错；
#   strlen 等字符串 API 用 number 双参必 argerror——换柱 call 抛错 = longjmp 路径
#   = 杀死哨兵帧（2026-11-25 实测，闭包未变、驱动 OnUpdate 永久停摆）
#   +0x50 sec_ctx指针  +0x58 sec_ctx[0]原值（还原用）
# shellcode @ code_page+0（tap 入口，rcx=L，strfind c.f 约定）：
#   哨兵校验（arg1 必须是 MAGIC 串）→ 计数++ → flag? → target? → 偷梁换柱
#   （ci->func/参数）→ ★清 [sec+0]（安全上下文伪造）→ call 目标 c.f
#   → 还原 [sec+0] → done/stage=0x21 → ret（eax=nresults）
#   ｜ .pass: mov rcx=L; jmp [orig_cf]
#
# ★哨兵过滤（v4.1，2026-11-25）：连续两个 boot 的 Security Crash（SECURITY-CODE
#   <340> INT_DIVIDE_BY_ZERO）实证——tap 偷到 secure 路径（宏执行/UseAction 链）的
#   strfind 帧（crash_7776/28148：MacroExecutionManager→SendText→strfind）即触发
#   游戏安全完整性自杀。v4.1 起 shellcode 只偷 FlashTapDriver 用魔法串驱动的帧，
#   其余（含 secure 路径）一律透传——战斗中可安全施法的前提。
#
# 用法：
#   python flash_tap.py <pid> scan                # 列出全部 strfind 闭包副本
#   python flash_tap.py <pid> arm                 # 活跃度选点 → patch c.f
#   python flash_tap.py <pid> status
#   python flash_tap.py <pid> call [spellid] [target_closure_hex]
#   python flash_tap.py <pid> disarm
import ctypes, ctypes.wintypes as wt, struct, sys, os, json, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ARGS = sys.argv[3:]
CMD = sys.argv[2] if len(sys.argv) > 2 else 'arm'
PID = int(sys.argv[1])

# ★2026-12-04：STATE 必须绝对路径——相对路径版从仓库根目录跑
# `python tools/flash_tap.py` 会读到根目录的陈旧 state（pid 29612 死地址），
# disarm 对野地址 WPM（本日实测：WPM 硬拒侥幸未腐蚀，但 disarm 链路已断）。
# 产线调用方（auto_recover/unlocker）都用 cwd=TOOLS/HERE，此处再兜一层。
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flash_tap_state.json')

# ══ build 感知锚点（2026-11-27，71139 事件驱动）══
# 旧版在此硬编码 70959 rva（lua_d_call=0x42c2a10 / setjmp=0x446fa00 /
# gadget=0x449e798 / slot1=0x874a708 / L 槽三件套）——只在磁盘 exe 恰为 70959
# 时正确；客户端自动更新后每条都可能变（71139 实证：全部漂移，L 槽也换）。
# 改为启动时按 exe FileVersion 从 build_anchors.json 取值；门禁（check_build，
# unlocker 写路径已强制）保证产线锚点非空。v3 legacy 锚点（lua_d_call/setjmp）
# 可为 None——v4 偷梁换柱路径不依赖。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I 下脚本目录不入 path
import check_build as _cb


def _load_build_anchors():
    ver = _cb.exe_version()
    assert ver, 'exe FileVersion 读取失败——不猜 build，拒跑'
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_anchors.json')
    table = json.load(open(path, encoding='utf-8'))
    entry = table.get(ver)
    assert entry, f'build {ver} 不在 build_anchors.json——先跑 check_build 门禁/派生'
    return entry


_A = None
_A_ERR = None


def _anchors():
    """build 档案懒加载（reviewer 2026-11-27 问题1）：disarm/status 等安全还原
    路径不得因档案缺失/exe 版本读取失败而崩溃——已 patch 的 c.f 必须永远可关。
    写路径（arm/call/hotscan/cfswap/gtswap）入口必须 assert 加载成功。"""
    global _A, _A_ERR
    if _A is None and _A_ERR is None:
        try:
            _A = _load_build_anchors()
        except Exception as ee:
            _A_ERR = ee
    return _A


def _rv(name):
    a = _anchors()
    v = a.get(name) if a else None
    return int(v, 16) if v else None


CB_OFF = 0x400
# 哨兵魔法串：与 FlashTapDriver.lua 的 SENT 必须一致（前 8 字节参与比较）
SENTINEL = b'PbTap5v4'

# ══ cave trampoline（RunScript 门2 破解，2026-11-27 终裁配方）══
# 终裁依据：UNICORN_RUNSCRIPT_FINDINGS.md（终版）+ _gate2b_verdict.json P1 实证 PASS。
# 门2b 表区是运行期状态（桶键含 low32(BASE)）→ 每 boot 选点必须重验（flash_runscript）。
# 选点（本 boot pid19112 BASE=0x7ff799630000 实证）：
#   call_at=0x699aec（函数 0x699a80 的 nop 雪橇尾 5B，控制流不可达）
#   ret=0x699af1（gate2b 实证通过点；门2a 靠 [ret-5]=E8 天然满足）
#   FF25@ret 6B 落 junk 区（f8 8a c9 73 29 56，不可达）→ slot2 .data 槽回堆页续行
CAVE_CALL_RVA = 0x699aec
CAVE_RET_RVA = 0x699af1          # = CAVE_CALL_RVA + 5
CAVE_SLOT2_RVA = 0x84aa238       # slot2（.data 冷槽群第 2 槽，gadget 0x431d89d 同构；
                                 #  群内各槽当前全指 ret0 桩 0x2e29a0，避开 slot1 0x84a9bb8 邻对；
                                 #  每次调用快照原值、finally 还原——窗口内该 gadget 若被真实
                                 #  调用会跳堆页续行（cold_slot_scan 定案占位群 watch 零变化，
                                 #  概率≈0，接受）
RUNSCRIPT_CF_RVA_NAME = 'runscript_cf'  # build_anchors 键
FAKE_CLO_OFF = 0x500             # 假闭包 @code page+0x500（STR_OFF=0x600 之前）
NOP_SLED_SIG = bytes.fromhex('0f1f40006666660f1f84000000000090')
# ↑ 0x699ae1 起 16B 特征（nop dword + nop word + nop）——每 boot RO 校验选点未漂移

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
    mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
    assert mods[0], 'EnumProcessModulesEx 空——进程已死或模块枚举被剥（8槽地雷已修：进世界后模块数>8 时旧版整体失败）'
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
        return False, 'no-handle'
    k32.GetExitCodeProcess(hh, ctypes.byref(code))
    return code.value == 259, hex(code.value)

def find_L():
    """槽位表 = main_vm ∪ login_vm（进世界前后两态都找得到）。
    档案加载失败 → 空表 → 返回 None（不抛——disarm/status 不得被档案问题拦死）。"""
    a = _anchors() or {}
    rvas = []
    for key in ('L_slots_main_vm', 'L_slots_login_vm'):
        for x in (a.get(key) or []):
            v = int(x, 16)
            if v not in rvas:
                rvas.append(v)
    for rva in rvas:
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
    assert GADGET_SCAN_RVA and SLOT1_RVA, 'gadget/slot1 锚点未加载（仅限已 assert 档案的写路径调用）'
    d = rd(BASE + GADGET_SCAN_RVA, 0x20)
    for i in range(len(d) - 6):
        if d[i] == 0xff and d[i + 1] == 0x25:
            disp = struct.unpack_from('<I', d, i + 2)[0]
            if (GADGET_SCAN_RVA + i + 6 + disp) & 0xffffffff == SLOT1_RVA:
                return BASE + GADGET_SCAN_RVA + i
    return None

def walk_gt_all(name):
    """返回该名字的全部函数闭包 [(closure, cf), ...]"""
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    res = []
    want = name
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        nb = rd(kptr + 0x20, 32)
        nz = nb.split(b'\x00')[0]
        if nz != want:
            continue
        if b1(nk + 8) != 6:
            continue
        vptr = q(nk, 0)
        res.append((vptr, q(vptr, 0x30)))
    return res

def build_shellcode_v4(code_page):
    """偷梁换柱版：不嵌套新调用，改写当前已盖章调用的栈帧后直调目标 c.f。

    背景（flash_tap_report.md §8）：v3 的嵌套 luaD_call 被令牌守卫拦截（e2e 实证
    stage=0xc div-trap）——嵌套调用不继承令牌。v4 改为复用当前 precallC 已盖章的
    CallInfo：把 ci->func 槽换成本次想调的闭包，在栈上重写参数，直接 call 其 c.f。
    返回 eax 原样交还 precall，poscall 正常收算。

    关键布局（crash_41552_analysis.md §9 实证）：
      TValue = 24B（val@0, tt@+8）；L: top=+0x28, base=+0x30, ci=+0x40；
      ci->func @ CallInfo+8；precallC 已设 L->base = ci->base = func+0x18；
      目标 c.f 是包装器，经 -10003 伪索引读 ci->func——换柱后协议天然成立。

    stage 标记：0x20=swap 完成，0x21=c.f 已返回（done=1）。
    throw 路径：不装 setjmp——longjmp 回游戏自己的 errorJmp（驱动 pcall 吸收），
    终态 stage=0x20, done=0 即表示抛错。

    v4.1 哨兵过滤：偷帧前先校验 arg1 是否 FlashTapDriver 的魔法串（前 8 字节）。
    非魔法串（含 secure 路径：宏执行/UseAction 链）一律透传，不碰 CallInfo——
    否则触发 Security Crash（SECURITY-CODE<340>，两个 boot 实证，见文件头）。
    counter 只统计哨兵命中帧（arm 探测在 flag=0 时也依赖它测流量）。
    """
    cb = code_page + CB_OFF
    sc = bytearray()
    # ---- tap 入口（rcx=L，precallC `call rdi` 进入；返回地址在栈顶）----
    sc += b'\x53'                                        # push rbx
    sc += b'\x56'                                        # push rsi
    sc += b'\x48\x83\xec\x28'                            # sub rsp, 0x28（影子空间+对齐：call 前 rsp%16=0）
    sc += b'\x48\x89\xcb'                                # mov rbx, rcx            rbx = L
    sc += b'\x48\xbe' + struct.pack('<Q', cb)            # mov rsi, cmd_block
    # ---- 哨兵校验：arg1 必须是魔法串，否则透传（不读不写 CallInfo）----
    sc += b'\x48\x8b\x43\x40'                            # mov rax, [rbx+0x40]     ci = L->ci
    sc += b'\x48\x8b\x50\x08'                            # mov rdx, [rax+8]        func = ci->func (TValue*)
    sc += b'\x0f\xb6\x42\x20'                            # movzx eax, byte [rdx+0x20]  arg1.tt
    sc += b'\x83\xe0\x0f'                                # and eax, 0x0F           tt 低 nibble==4（TString，含可收集位变体）
    sc += b'\x83\xf8\x04'                                # cmp eax, 4
    jne_pass = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .pass（非字符串，透传）
    sc += b'\x48\x8b\x42\x18'                            # mov rax, [rdx+0x18]     arg1.value = TString*
    sc += b'\x48\xb9' + struct.pack('<Q', struct.unpack('<Q', SENTINEL)[0])  # movabs rcx, MAGIC
    sc += b'\x48\x39\x48\x20'                            # cmp [rax+0x20], rcx     TString data 前 8 字节
    jne_pass2 = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .pass（非魔法串，透传）
    # ---- 哨兵命中：计数 + 命令判定 ----
    sc += b'\x48\xff\x06'                                # inc qword [rsi]         哨兵命中计数
    sc += b'\x80\x7e\x08\x01'                            # cmp byte [rsi+8], 1
    jne_pass3 = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .pass（无命令）
    sc += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]     target closure
    sc += b'\x48\x85\xc9'                                # test rcx, rcx
    je_pass = len(sc)
    sc += b'\x0f\x84\x00\x00\x00\x00'                    # je .pass（无目标透传，flag 不清）
    sc += b'\xc6\x46\x08\x00'                            # mov byte [rsi+8], 0     清 flag
    # ---- 偷梁换柱：ci->func 槽换目标闭包 + 重写参数 ----
    # v4.3：换柱前把原 func TValue（24B）与参数槽原值存 cb（返回前逐一还原）。
    # 崩溃教训（crash_23848, 09:21 AV）：v4.2 返回路径不还原 ci->func/参数——
    # 脏 CallInfo 被后续复用即雷（0xffffffffffffffff 野读）。
    sc += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]     target（rcx 被魔法串覆写，重载）
    sc += b'\x48\x89\x96\xd8\x00\x00\x00'                # mov [rsi+0xD8], rdx     存原 func TValue 指针（还原校验用）
    # 存原 func TValue：cb+0xA0/0xA8/0xB0 = value/tt+extra/extra
    sc += b'\x48\x8b\x02'                                # mov rax, [rdx]
    sc += b'\x48\x89\x86\xa0\x00\x00\x00'                # mov [rsi+0xA0], rax
    sc += b'\x48\x8b\x42\x08'                            # mov rax, [rdx+8]
    sc += b'\x48\x89\x86\xa8\x00\x00\x00'                # mov [rsi+0xA8], rax
    sc += b'\x48\x8b\x42\x10'                            # mov rax, [rdx+0x10]
    sc += b'\x48\x89\x86\xb0\x00\x00\x00'                # mov [rsi+0xB0], rax
    # 存原 arg1/arg2 槽（value+tt）：cb+0xB8..0xE8
    sc += b'\x48\x8b\x42\x18'                            # mov rax, [rdx+0x18]
    sc += b'\x48\x89\x86\xb8\x00\x00\x00'                # mov [rsi+0xB8], rax
    sc += b'\x48\x8b\x42\x20'                            # mov rax, [rdx+0x20]
    sc += b'\x48\x89\x86\xc0\x00\x00\x00'                # mov [rsi+0xC0], rax
    sc += b'\x48\x8b\x42\x30'                            # mov rax, [rdx+0x30]
    sc += b'\x48\x89\x86\xc8\x00\x00\x00'                # mov [rsi+0xC8], rax
    sc += b'\x48\x8b\x42\x38'                            # mov rax, [rdx+0x38]
    sc += b'\x48\x89\x86\xd0\x00\x00\x00'                # mov [rsi+0xD0], rax
    # 换柱：func.value = target；参数按 argmode 分支（v4.4）
    sc += b'\x8b\x46\x40'                                # mov eax, [rsi+0x40]     argmode
    sc += b'\x85\xc0'                                    # test eax, eax（ZF ⇔ argmode==0）
    jz_num = len(sc)
    sc += b'\x74\x00'                                    # jz .mode_num（0=写 number 双参）
    sc += b'\xff\xc8'                                    # dec eax（ZF ⇔ 原值==1）
    jz_keep = len(sc)
    sc += b'\x74\x00'                                    # jz .mode_done（1=keep 原参槽，零改动）
    sc += b'\xff\xc8'                                    # dec eax（ZF ⇔ 原值==2）
    jz_zero = len(sc)
    sc += b'\x74\x00'                                    # jz .mode_zero（2=0 参调用）
    # fallthrough（3=string，v4.6）：arg1 = TValue{value=[cb+0x18]=TString*, tt=4}，
    # arg2=nil，top=func+0x30（1 参）。★单参必须重设 top：否则 lua_gettop=2，
    # 严格校验型 API（RunScript 实现若查 argc）会 argerror → longjmp 杀哨兵帧。
    mode_str = len(sc)
    sc += b'\x48\x8b\x4e\x18'                            # mov rcx, [rsi+0x18]     TString*（call --str 预写 code page 数据区）
    sc += b'\x48\x89\x4a\x18'                            # mov [rdx+0x18], rcx     arg1.value
    sc += b'\x48\xc7\x42\x20\x44\x00\x00\x00'            # mov qword [rdx+0x20], 0x44 arg1.tt = ctb(LUA_VSHRSTR)=4|64（官方 5.4：栈上 collectable TValue 带 ctb 位；Node 里 4/20 无 ctb 是 Table 编码——number tt=3 成功/string tt=4、0x14 全抛错与此吻合）
    sc += b'\x48\xc7\x42\x30\x00\x00\x00\x00'            # mov qword [rdx+0x30], 0 arg2.value = nil
    sc += b'\x48\xc7\x42\x38\x00\x00\x00\x00'            # mov qword [rdx+0x38], 0 arg2.tt = nil
    sc += b'\x48\x8d\x4a\x30'                            # lea rcx, [rdx+0x30]     1 参调用
    sc += b'\x48\x89\x4b\x28'                            # mov [rbx+0x28], rcx     L->top = func+0x30
    jmp_done1 = len(sc)
    sc += b'\xeb\x00'                                    # jmp .mode_done
    mode_zero = len(sc)
    sc += b'\x48\x8d\x4a\x18'                            # lea rcx, [rdx+0x18]     mode2：0 参调用
    sc += b'\x48\x89\x4b\x28'                            # mov [rbx+0x28], rcx     L->top = func+0x18
    jmp_done2 = len(sc)
    sc += b'\xeb\x00'                                    # jmp .mode_done
    mode_num = len(sc)
    sc += b'\x48\x8b\x4e\x18'                            # mov rcx, [rsi+0x18]     arg 位型
    sc += b'\x48\x89\x4a\x18'                            # mov [rdx+0x18], rcx     arg1.value
    sc += b'\x48\xc7\x42\x20\x03\x00\x00\x00'            # mov qword [rdx+0x20], 3 arg1.tt = number
    sc += b'\x48\xc7\x42\x30\x00\x00\x00\x00'            # mov qword [rdx+0x30], 0 arg2.value（nil 化原 pattern）
    sc += b'\x48\xc7\x42\x38\x00\x00\x00\x00'            # mov qword [rdx+0x38], 0 arg2.tt = nil
    mode_done = len(sc)
    sc += b'\xc7\x46\x30\x20\x00\x00\x00'                # mov dword [rsi+0x30], 0x20  stage=swap 完成
    # ---- 安全上下文伪造：清 [L+0xE0]+0（secure gate，实测 0x1a89cd9：非 0 即静默 bail）----
    sc += b'\x48\x8b\x83\xe0\x00\x00\x00'                # mov rax, [rbx+0xE0]     sec_ctx = [L+0xE0]
    sc += b'\x48\x89\x46\x50'                            # mov [rsi+0x50], rax     存 sec_ctx 指针
    sc += b'\x48\x85\xc0'                                # test rax, rax
    je_nosec1 = len(sc)
    sc += b'\x74\x00'                                    # je .nosec1（sec 为空，跳过清零）
    sc += b'\x48\x8b\x08'                                # mov rcx, [rax]          原值
    sc += b'\x48\x89\x4e\x58'                            # mov [rsi+0x58], rcx     存原值
    sc += b'\x48\xc7\x00\x00\x00\x00\x00'                # mov qword [rax], 0      清 gate
    # ---- 直调目标 c.f（无 precall，无守卫；包装器经 -10003 读 ci->func=刚换的闭包）----
    nosec1 = len(sc)
    sc += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]     target closure
    sc += b'\x48\x89\x0a'                                # mov [rdx], rcx           ★func.value = target（v4.7 补回：注释声称换柱但写入在重构中丢失——包装器型 c.f（0x6965e0）经 -10003 读 ci->func 取 upvalue 真身，func 不换则读 strfind 的 upvalue → 行为未定义/炸；还原逻辑 386-406 行本来就在，证明设计本意是换）
    sc += b'\x48\x8b\x41\x30'                            # mov rax, [rcx+0x30]     target c.f
    sc += b'\x48\x89\xd9'                                # mov rcx, rbx            rcx = L
    sc += b'\xff\xd0'                                    # call rax                eax = nresults
    sc += b'\x89\x46\x68'                                # mov [rsi+0x68], eax     存 nresults
    # ---- v4.3 结果回读（无分支版）：res0 地址 = L->top - nres*0x18 ----
    # 不钳位不分支：nres=0 时 rcx=top（res0 槽无意义，Python 侧按 nres 拒打印）；
    # nres=1 时 res1 读到 res0 之前的槽（Python 侧按 nres 决定展示）。
    sc += b'\x8b\x46\x68'                                # mov eax, [rsi+0x68]     nresults
    sc += b'\x48\x98'                                    # cdqe                    eax→rax（符号扩展）
    sc += b'\x48\x6b\xc0\x18'                            # imul rax, rax, 0x18     ×24
    sc += b'\x48\x8b\x8b\x28\x00\x00\x00'                # mov rcx, [rbx+0x28]     rcx = L->top
    sc += b'\x48\x29\xc1'                                # sub rcx, rax            rcx = res0 地址
    sc += b'\x48\x8b\x01'                                # mov rax, [rcx]          res0.value
    sc += b'\x48\x89\x46\x70'                            # mov [rsi+0x70], rax
    sc += b'\x48\x8b\x41\x08'                            # mov rax, [rcx+8]        res0.tt+extra
    sc += b'\x48\x89\x46\x78'                            # mov [rsi+0x78], rax
    sc += b'\x48\x8b\x41\x10'                            # mov rax, [rcx+0x10]     res0.extra
    sc += b'\x48\x89\x86\x80\x00\x00\x00'                # mov [rsi+0x80], rax
    sc += b'\x48\x8b\x41\x18'                            # mov rax, [rcx+0x18]     res1.value
    sc += b'\x48\x89\x86\x88\x00\x00\x00'                # mov [rsi+0x88], rax
    sc += b'\x48\x8b\x41\x20'                            # mov rax, [rcx+0x20]     res1.tt
    sc += b'\x48\x89\x86\x90\x00\x00\x00'                # mov [rsi+0x90], rax
    sc += b'\x48\x8b\x41\x28'                            # mov rax, [rcx+0x28]     res1.extra
    sc += b'\x48\x89\x86\x98\x00\x00\x00'                # mov [rsi+0x98], rax
    # ---- 还原 [sec+0]（throw longjmp 会跳过此处——由游戏自己的回调收尾兜底）----
    sc += b'\x48\x8b\x46\x50'                            # mov rax, [rsi+0x50]     sec_ctx
    sc += b'\x48\x85\xc0'                                # test rax, rax
    je_nosec2 = len(sc)
    sc += b'\x74\x00'                                    # je .nosec2
    sc += b'\x48\x8b\x4e\x58'                            # mov rcx, [rsi+0x58]     原值
    sc += b'\x48\x89\x08'                                # mov [rax], rcx          还原 gate
    nosec2 = len(sc)
    # ---- v4.3 还原 ci->func 与参数槽（必须先于 stage=0x21/done=1）----
    # rdx 不可信（caller-saved，call 后可能被改写）：重取 ci = [L+0x40]，
    # 校验其 func TValue 指针 == 进入时存的指针（cb+0xD8）；不一致=ci 已被换，
    # 绝不写回（写坏别人的帧比留着脏槽更糟）。
    sc += b'\x48\x8b\x43\x40'                            # mov rax, [rbx+0x40]     rax = L->ci（当前）
    sc += b'\x48\x8b\x48\x08'                            # mov rcx, [rax+8]        rcx = 当前 ci->func TValue*
    sc += b'\x48\x8b\x86\xd8\x00\x00\x00'                # mov rax, [rsi+0xD8]     rax = 进入时 func TValue*
    sc += b'\x48\x39\xc8'                                # cmp rax, rcx
    jne_skip_restore = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .skip_restore（ci 被换，放弃还原）
    sc += b'\x48\x8b\x86\xd8\x00\x00\x00'                # mov rax, [rsi+0xD8]     rdx 替身 = 原指针
    sc += b'\x48\x8b\x8e\xa0\x00\x00\x00'                # mov rcx, [rsi+0xA0]     原 func.value
    sc += b'\x48\x89\x08'                                # mov [rax], rcx
    sc += b'\x48\x8b\x8e\xa8\x00\x00\x00'                # mov rcx, [rsi+0xA8]     原 func.tt+extra
    sc += b'\x48\x89\x48\x08'                            # mov [rax+8], rcx
    sc += b'\x48\x8b\x8e\xb0\x00\x00\x00'                # mov rcx, [rsi+0xB0]     原 func.extra
    sc += b'\x48\x89\x48\x10'                            # mov [rax+0x10], rcx
    sc += b'\x48\x8b\x8e\xb8\x00\x00\x00'                # mov rcx, [rsi+0xB8]     原 arg1.value
    sc += b'\x48\x89\x48\x18'                            # mov [rax+0x18], rcx
    sc += b'\x48\x8b\x8e\xc0\x00\x00\x00'                # mov rcx, [rsi+0xC0]     原 arg1.tt
    sc += b'\x48\x89\x48\x20'                            # mov [rax+0x20], rcx
    sc += b'\x48\x8b\x8e\xc8\x00\x00\x00'                # mov rcx, [rsi+0xC8]     原 arg2.value
    sc += b'\x48\x89\x48\x30'                            # mov [rax+0x30], rcx
    sc += b'\x48\x8b\x8e\xd0\x00\x00\x00'                # mov rcx, [rsi+0xD0]     原 arg2.tt
    sc += b'\x48\x89\x48\x38'                            # mov [rax+0x38], rcx
    skip_restore = len(sc)
    sc += b'\xc7\x46\x30\x21\x00\x00\x00'                # mov dword [rsi+0x30], 0x21  stage=已返回
    sc += b'\x48\xc7\x46\x20\x01\x00\x00\x00'            # mov qword [rsi+0x20], 1 done=1
    # ---- v4.5 ★关键修复：重载 eax=nresults 再返回----
    # 22:47 AV 根因（register 铁证）：上方还原块把 eax 当 scratch 用光（读结果/查 gate/帧还原），
    # 返回时 eax=func TValue 指针低 32 位≈0x2Dxxxxxx；precallC 用 movsxd(eax) 当 nresults
    # 算 firstResult=top-nres*0x18 → 野指针 → poscall AV（09:21/17:34/22:47 三 AV 归一此因）
    sc += b'\x8b\x46\x68'                                # mov eax, [rsi+0x68]     eax = nresults
    # ---- 换柱路径返回：eax = nresults 交还 precall ----
    sc += b'\x48\x83\xc4\x28'                            # add rsp, 0x28
    sc += b'\x5e'                                        # pop rsi
    sc += b'\x5b'                                        # pop rbx
    sc += b'\xc3'                                        # ret
    # .pass（flag=0 或无目标）:透传给原 c.f
    pass_start = len(sc)
    sc += b'\x48\x89\xd9'                                # mov rcx, rbx            rcx = L（透传）
    sc += b'\x48\x8b\x46\x48'                            # mov rax, [rsi+0x48]     orig c.f
    sc += b'\x48\x83\xc4\x28'                            # add rsp, 0x28
    sc += b'\x5e'                                        # pop rsi
    sc += b'\x5b'                                        # pop rbx
    sc += b'\xff\xe0'                                    # jmp rax                 尾跳原 c.f
    for pos in (jne_pass, jne_pass2, jne_pass3, je_pass):
        struct.pack_into('<i', sc, pos + 2, pass_start - (pos + 6))
    # v4.3：skip_restore 标签在换柱路径内（.pass 之前），目标不是 pass_start
    struct.pack_into('<i', sc, jne_skip_restore + 2, skip_restore - (jne_skip_restore + 6))
    # 短跳转（rel8）：.nosec1/.nosec2/.mode 落点
    struct.pack_into('<b', sc, je_nosec1 + 1, nosec1 - (je_nosec1 + 2))
    struct.pack_into('<b', sc, je_nosec2 + 1, nosec2 - (je_nosec2 + 2))
    struct.pack_into('<b', sc, jz_num + 1, mode_num - (jz_num + 2))
    struct.pack_into('<b', sc, jz_keep + 1, mode_done - (jz_keep + 2))
    struct.pack_into('<b', sc, jz_zero + 1, mode_zero - (jz_zero + 2))
    struct.pack_into('<b', sc, jmp_done1 + 1, mode_done - (jmp_done1 + 2))
    struct.pack_into('<b', sc, jmp_done2 + 1, mode_done - (jmp_done2 + 2))
    assert len(sc) < CB_OFF, f'shellcode 总长超限: {len(sc)}'
    return bytes(sc)

def build_shellcode_v3(code_page, setjmp_va, call_va):
    cb = code_page + CB_OFF
    sc = bytearray()
    # ---- tap 入口 (rcx=L；strfind c.f 约定，args 在 Lua 栈上不动) ----
    sc += b'\x53'                                        # push rbx
    sc += b'\x56'                                        # push rsi
    sc += b'\x48\x81\xec\x48\x01\x00\x00'                # sub rsp, 0x148（0x140 槽给 nCcalls，避免与 ci@0x130 重叠）
    sc += b'\x48\x89\xcb'                                # mov rbx, rcx            rbx = L
    sc += b'\x48\xbe' + struct.pack('<Q', cb)            # mov rsi, cmd_block
    sc += b'\x48\x8b\x43\x40'                            # mov rax, [rbx+0x40]     ci（tap 入口=ci_strfind）
    sc += b'\x48\x89\x84\x24\x30\x01\x00\x00'            # mov [rsp+0x130], rax    存 ci
    sc += b'\x66\x8b\x43\x78'                            # mov ax, [rbx+0x78]      nCcalls
    sc += b'\x66\x89\x84\x24\x40\x01\x00\x00'            # mov [rsp+0x140], ax     存 nCcalls（独立槽，勿与 ci@0x130 重叠！）
    sc += b'\x48\xff\x06'                                # inc qword [rsi]         tap 计数
    sc += b'\x80\x7e\x08\x01'                            # cmp byte [rsi+8], 1
    jne_pass = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .pass（rel32）
    sc += b'\xc6\x46\x08\x00'                            # mov byte [rsi+8], 0     清 flag
    # --- setjmp 节点（node @ rsp: prev@+0, buf@+0x10, 划水@+0x120/0x128）---
    sc += b'\x48\x8b\x83\xd0\x00\x00\x00'                # mov rax, [rbx+0xd0]
    sc += b'\x48\x89\x04\x24'                            # mov [rsp], rax
    sc += b'\x48\xc7\x44\x24\x10\x00\x00\x00\x00'        # mov qword [rsp+0x10], 0
    sc += b'\x48\x8d\x4c\x24\x10'                        # lea rcx, [rsp+0x10]
    sc += b'\x45\x31\xd2'                                # xor r10d, r10d
    sc += b'\x4c\x89\xd2'                                # mov rdx, r10
    sc += b'\x48\xb8' + struct.pack('<Q', setjmp_va)     # mov rax, setjmp
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x85\xc0'                                    # test eax, eax
    jne_threw = len(sc)
    sc += b'\x0f\x85\x00\x00\x00\x00'                    # jne .threw
    # --- 嵌套 luaD_call（cast）---
    sc += b'\x48\x89\xa3\xd0\x00\x00\x00'                # mov [rbx+0xd0], rsp     errorJmp = node
    sc += b'\x48\x8b\x43\x28'                            # mov rax, [rbx+0x28]     func 槽
    sc += b'\x48\x8b\x4e\x10'                            # mov rcx, [rsi+0x10]     target closure
    sc += b'\x48\x89\x08'                                # mov [rax], rcx
    sc += b'\x48\xc7\x40\x08\x06\x00\x00\x00'            # mov qword [rax+8], 6
    sc += b'\x48\xc7\x40\x10\x00\x00\x00\x00'            # mov qword [rax+0x10], 0
    sc += b'\x48\x8b\x4e\x18'                            # mov rcx, [rsi+0x18]     arg 位型
    sc += b'\x48\x89\x48\x18'                            # mov [rax+0x18], rcx
    sc += b'\x48\xc7\x40\x20\x03\x00\x00\x00'            # mov qword [rax+0x20], 3
    sc += b'\x48\xc7\x40\x28\x00\x00\x00\x00'            # mov qword [rax+0x28], 0
    sc += b'\x48\x83\x43\x28\x30'                        # add qword [rbx+0x28], 0x30
    sc += b'\x48\xc7\x46\x30\x0c\x00\x00\x00'            # stage=12 pre-call
    sc += b'\x48\x89\x84\x24\x20\x01\x00\x00'            # mov [rsp+0x120], rax    存 func 槽
    sc += b'\x48\x89\xc2'                                # mov rdx, rax
    sc += b'\x45\x31\xc0'                                # xor r8d, r8d
    sc += b'\x48\x89\xd9'                                # mov rcx, rbx
    sc += b'\x48\xb8' + struct.pack('<Q', call_va)       # mov rax, luaD_call
    sc += b'\xff\xd0'                                    # call rax
    sc += b'\x48\x8b\x94\x24\x20\x01\x00\x00'            # mov rdx, [rsp+0x120]
    sc += b'\x48\x89\x53\x28'                            # mov [rbx+0x28], rdx     恢复 top
    sc += b'\x48\xc7\x46\x30\x0d\x00\x00\x00'            # stage=13 post-call
    jmp_finish = len(sc)
    sc += b'\xe9\x00\x00\x00\x00'                        # jmp .finish
    # .threw:
    threw = len(sc)
    sc += b'\x48\x89\x84\x24\x28\x01\x00\x00'            # mov [rsp+0x128], rax    存 errcode
    sc += b'\x48\x8b\x94\x24\x20\x01\x00\x00'            # mov rdx, [rsp+0x120]    func 槽
    sc += b'\x48\x89\x53\x28'                            # mov [rbx+0x28], rdx     恢复 top
    sc += b'\x48\x8b\x84\x24\x28\x01\x00\x00'            # mov rax, [rsp+0x128]
    sc += b'\x48\x89\x46\x28'                            # mov [rsi+0x28], rax     errcode
    sc += b'\x48\xc7\x46\x30\x0e\x00\x00\x00'            # stage=14 throw 已接住
    sc += b'\x48\x8b\x84\x24\x30\x01\x00\x00'            # mov rax, [rsp+0x130]    saved ci
    sc += b'\x48\x89\x43\x40'                            # mov [rbx+0x40], rax     还原 L->ci（luaD_throw 不还原 ci！）
    sc += b'\x66\x8b\x84\x24\x40\x01\x00\x00'            # mov ax, [rsp+0x140]     saved nCcalls
    sc += b'\x66\x89\x43\x78'                            # mov [rbx+0x78], ax      还原 nCcalls（throw 泄漏 +1）
    # .finish:
    finish = len(sc)
    sc += b'\x48\x8b\x04\x24'                            # mov rax, [rsp]          prev
    sc += b'\x48\x89\x83\xd0\x00\x00\x00'                # mov [rbx+0xd0], rax     恢复 errorJmp
    sc += b'\x48\xc7\x46\x20\x01\x00\x00\x00'            # done=1
    # .pass（含 flag=0 直通）:
    sc += b'\x48\x89\xd9'                                # mov rcx, rbx            rcx = L（透传）
    sc += b'\x48\x8b\x46\x48'                            # mov rax, [rsi+0x48]     orig c.f
    sc += b'\x48\x81\xc4\x48\x01\x00\x00'                # add rsp, 0x148
    sc += b'\x5e'                                        # pop rsi
    sc += b'\x5b'                                        # pop rbx
    sc += b'\xff\xe0'                                    # jmp rax                 尾跳原 c.f
    out2 = threw                                         # jne_pass 直通目标 = .threw? 不——直通应跳过全部
    # 修正：jne_pass 目标 = .pass 起点（=当前位置之前的 passthrough 序列）
    # passthrough 序列起点 = len(sc) - 23（mov rcx(3)+mov rax(4)+add(7)+pop(1)+pop(1)+jmp(2)=18? 实际算）
    pass_start = len(sc) - (3 + 4 + 7 + 1 + 1 + 2)
    struct.pack_into('<i', sc, jne_pass + 2, pass_start - (jne_pass + 6))
    struct.pack_into('<i', sc, jne_threw + 2, threw - (jne_threw + 6))
    struct.pack_into('<i', sc, jmp_finish + 1, finish - (jmp_finish + 5))
    assert len(sc) < CB_OFF, f'shellcode 总长超限: {len(sc)}'
    return bytes(sc)

L = find_L()
if L:
    print(f'[+] L = {L:#x}')
# SLOT1_RVA/SLOT1_VA/legacy 锚点改为各写路径分支内取值（懒加载，reviewer 问题1）；
# disarm/status 不取——安全路径零档案依赖。

if CMD == 'scan':
    cands = walk_gt_all(b'strfind')
    print(f'strfind 闭包副本 ×{len(cands)}:')
    for v, cf in cands:
        print(f'  closure={v:#x} cf={cf:#x} (rva {cf - BASE:#x})')
    json.dump([[hex(v), hex(c)] for v, c in cands], open('flash_tap_cands.json', 'w'), indent=1)

elif CMD == 'arm':
    if os.path.exists(STATE):
        print(f'[!] 已有状态文件 {STATE}，先 disarm')
        sys.exit(1)
    assert L, 'L 未找到（角色可能未进世界）'
    # 活体门禁（reviewer 2026-11-27 问题2）：磁盘 exe 版本可能 ≠ 活体进程 build
    #（预下载热更窗口），arm 直接写活体——必须活体校验 BASE+usage 串。
    _rc = _cb.main(pid=PID)
    if _rc != 0:
        print(f'[!!] 活体门禁未过 rc={_rc}——拒 arm')
        sys.exit(_rc)
    assert _anchors() is not None, f'锚点档案不可用: {_A_ERR}'
    LUA_D_CALL_RVA = _rv('lua_d_call_rva')
    SETJMP_RVA = _rv('setjmp_rva')
    GADGET_SCAN_RVA = _rv('gadget_scan_rva')
    SLOT1_RVA = _rv('slot1_rva')
    SLOT1_VA = BASE + SLOT1_RVA
    # v3 legacy 锚点断言：锚点在档案里才校验（71139 起可为 null，v4 不依赖）
    if LUA_D_CALL_RVA is not None:
        d = rd(BASE + LUA_D_CALL_RVA, 5)
        assert d == bytes.fromhex('48895c2410'), f'luaD_call 首字节漂移: {d.hex()}'
    if SETJMP_RVA is not None:
        d = rd(BASE + SETJMP_RVA, 3)
        assert d == bytes.fromhex('488911'), f'setjmp 首字节漂移: {d.hex()}'
    assert GADGET_SCAN_RVA and SLOT1_RVA, 'gadget/slot1 锚点缺失——v4 路径必需，check_build 门禁应已拦'
    g1 = find_gadget1()
    assert g1, 'gadget 定位失败'
    cands = []
    # v4.1 只探测 strfind：哨兵校验会解引用 arg1（func+0x18），0 参 API 的 arg1
    # 槽是栈外陈旧 TValue，tt 凑巧 nibble=4 时即野读 AV。strfind 的 arg1 恒为
    # 合法 TString（needle 参数），天然安全。其余候选已无意义（驱动只打哨兵）。
    for nm in (b'strfind',):
        got = walk_gt_all(nm)
        for v, cf in got:
            cands.append((nm.decode(), v, cf))
    assert cands, 'gt 走查无候选 tap 目标（角色可能未进世界）'
    print(f'[+] tap 候选 ×{len(cands)}')
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    assert code_page, 'VirtualAllocEx fail'
    sc = build_shellcode_v4(code_page)
    wpm(code_page, sc)
    wpm(code_page + CB_OFF, b'\x00' * 0xE0)
    print(f'[+] shellcode @ {code_page:#x}（{len(sc)}B）')
    # 活跃度选点：逐个闪 patch 0.4s 测计数增量，选最高者
    # 不变量：探测期内 slot1=页、cb+0x48=当前候选 orig cf（透传目标）——缺一即 jmp 0 AV
    best, best_delta, best_orig, best_nm = None, -1, None, None
    cb = code_page + CB_OFF
    tap_override = int(ARGS[0], 16) if ARGS and not ARGS[0].startswith('--') else None
    if tap_override:
        best, best_orig, best_nm, best_delta = tap_override, q(tap_override + 0x30), 'override', 999
        orig_slot1 = None
        print(f'[+] 覆盖 tap 目标: closure={tap_override:#x} orig cf={best_orig:#x}')
    else:
        orig_slot1 = q(SLOT1_VA)
        wpq(SLOT1_VA, code_page)          # slot1 → 页（探测期必需）
        try:
            deadline = time.time() + 100  # 等世界加载完成（Lua 变热）
            rnd = 0
            while time.time() < deadline and best_delta <= 0:
                rnd += 1
                for nm, v, cf in cands[:8]:
                    orig = q(v + 0x30)
                    if orig == g1:
                        # 2026-11-27 03:47 事故：候选真 c.f 恰为 gadget 地址 → patch 自环
                        # （jmp [cb+0x48]=g1 → gadget → 页 → jmp g1 死循环，烧 CPU 不崩，
                        #  终态永久挂上后游戏首次调用该闭包即冻死）。自环候选直接跳过。
                        print(f'  [!] 跳过 {nm} closure={v:#x}: orig cf == gadget（自环候选）')
                        continue
                    wpq(cb, 0)
                    wpq(cb + 0x48, orig)  # 透传目标（缺失 = tap 命中后 jmp 0 = AV！）
                    wpq(v + 0x30, g1)     # 闪 patch（c.f → gadget → [slot1] → 页）
                    time.sleep(0.4)
                    delta = q(cb)
                    wpq(v + 0x30, orig)   # 立即还原
                    if delta > 1_000_000:
                        # jmp 自环型垃圾增量（真实 Lua 调用 0.4s 不可能超百万）——防误选
                        print(f'  [!] 跳过 {nm} closure={v:#x}: 增量 {delta} 超 loop 阈值（自环/计数异常）')
                        continue
                    if delta > 0:
                        print(f'  probe r{rnd} {nm:14s} closure={v:#x}: 0.4s 增量 {delta}')
                    if delta > best_delta:
                        best, best_delta, best_orig, best_nm = v, delta, orig, nm
                    if best_delta > 0:
                        break
                if best_delta <= 0:
                    print(f'  [round {rnd}] 0 命中，等世界加载…')
        finally:
            wpq(SLOT1_VA, orig_slot1)     # 探测结束还原 slot1（终态再挂）
    assert best is not None and best_delta > 0, '无活跃 tap 候选（世界内未被调用；若 FlashTapDriver 未升级 v2 哨兵版，counter 恒 0——游戏内 /reload 并 /ftd 确认 ticks 增长）'
    assert best_orig != g1, f'选定候选 orig cf == gadget（自环，挂上即死循环）closure={best:#x}'
    print(f'[+] 选定 {best_nm} closure={best:#x}（{best_delta}/0.4s），orig cf={best_orig:#x} (rva {best_orig - BASE:#x})')
    # 终态：c.f → gadget；slot1 → 页
    if not tap_override:
        wpq(SLOT1_VA, code_page)
    wpq(best + 0x30, g1)
    wpq(cb + 0x48, best_orig)
    print(f'[+] tap 已挂: closure+0x30 → gadget {g1:#x} → [slot1] → 页')
    json.dump({'pid': PID, 'L': L, 'code_page': code_page, 'gadget1': g1,
               'tap_closure': best, 'orig_cf': best_orig, 'orig_slot1': orig_slot1,
               'probe_delta': best_delta, 'slot1': SLOT1_VA,
               'build': _cb.exe_version()},
              open(STATE, 'w'), indent=1)
    print('[OK] arm 完成（patch 窗口已开启，记得 call 后 disarm）')

elif CMD == 'status':
    st = json.load(open(STATE)) if os.path.exists(STATE) else None
    if not st:
        print('[=] 无 state（未 arm）')
        sys.exit(0)
    cp = st['code_page']; cb = cp + CB_OFF
    alive, ec = process_alive()
    patched = q(st['tap_closure'] + 0x30) == st['gadget1']
    print(f"alive={alive}({ec})  L={st['L']:#x}  tap_closure={st['tap_closure']:#x}  patched={patched}")
    print(f"counter={q(cb)}  flag={b1(cb + 8):#x}  target={q(cb + 0x10):#x}  arg={q(cb + 0x18):#x}  argmode={q(cb + 0x40)}")
    print(f"done={q(cb + 0x20)}  errcode={q(cb + 0x28):#x}  stage={q(cb + 0x30):#x}")

elif CMD == 'call':
    assert _anchors() is not None, f'锚点档案不可用: {_A_ERR}'
    SLOT1_RVA = _rv('slot1_rva')
    SLOT1_VA = BASE + SLOT1_RVA
    nums = [a for a in ARGS if not a.startswith('--')]
    STRMODE = '--str' in ARGS
    ARGMODE = 3 if STRMODE else (2 if '--zero' in ARGS else (1 if '--keep' in ARGS else 0))
    st = json.load(open(STATE))
    cp = st['code_page']; cb = cp + CB_OFF
    clo = st.get('call_target') or 0
    if len(nums) > 1:
        clo = int(nums[1], 16)
    assert clo, 'call 需要 target closure（call <spellid> <closure_hex>，闭包地址来自 arm 输出/gt 走查）'
    assert clo != st.get('tap_closure'), 'target == tap 闭包：[target+0x30] 已是 gadget，会递归透传（勿把被 tap 闭包当 target）'
    # 防御校验：目标必须是 CClosure（tt=6、isC≠0）；c.f 在映像内。
    # nup 校验只对包装器型 c.f（rva 0x6965e0，经 -10003 读 upvalue[1] 取真身）：
    # 包装器需 nup>=1；直连 C 函数（如 SitStandOrDescendStart nup=0）无此约束。
    assert b1(clo + 0x10) == 6, f'目标闭包 tt={b1(clo + 0x10)} 非 function（地址错？）'
    assert b1(clo + 0x12) == 1, f'目标闭包 isC={b1(clo + 0x12)} 非 CClosure（LClosure 无 c.f）'
    cf = q(clo + 0x30)
    assert BASE < cf < BASE + 0x10000000, f'目标 c.f={cf:#x} 不在映像内'
    if cf - BASE == 0x6965e0:
        assert b1(clo + 0x13) >= 1, f'包装器型 c.f 但 nupvalues={b1(clo + 0x13)}=0（-10003 越界静默 nil）'
    if STRMODE:
        # --str：nums[0] = Lua 源码（utf-8）。code page 数据区 @0x600 放假 TString
        #（布局对齐真 TString：GC 头 0x20B + tt@0x10=0x14 + len@0x18 + data@0x20）。
        # GC 不认识它（不在 GC 链），但 call 窗口 ~21ms 内 loadstring 只读 len/data
        # 即释放引用——窗口安全。len/data 由本进程 WPM 写入，每次 call 重写（幂等）。
        code = (nums[0] if nums else '').encode('utf-8')
        STR_OFF = 0x600
        assert 0 < len(code) <= 0x1000 - STR_OFF - 0x20, f'code 过长: {len(code)}B（上限 {0x1000 - STR_OFF - 0x20}B）'
        ARG = cp + STR_OFF
        wpm(ARG, struct.pack('<QQ', 0, 0) + struct.pack('<B7x', 0x14)
            + struct.pack('<Q', len(code)) + code)
        argbits = ARG & 0xFFFFFFFFFFFFFFFF
    else:
        ARG = int(nums[0], 0) if nums else 1006
        argbits = struct.unpack('<Q', struct.pack('<d', float(ARG)))[0]
    print(f'[+] 提交: target={clo:#x} c.f={cf:#x} (rva {cf - BASE:#x}) '
          f'arg={ARG if not STRMODE else hex(ARG)} argmode={ARGMODE}('
          + ('string' if ARGMODE == 3 else 'number' if ARGMODE == 0
             else 'keep' if ARGMODE == 1 else 'zero') + ')')
    # ★先清上次残留（flag/target/arg/done/errcode/stage）再重挂 c.f——若顺序相反，
    # 重挂（c.f→gadget 活）到清 flag 之间的哨兵帧会以「残留 flag=1 + 残留 target」
    # 误触发换柱（2026-11-25 GetGameTime 实验教训：超时残留 SitStand 差点误触发）
    wpm(cb + 8, b'\x00')
    wpq(cb + 0x10, 0)
    wpq(cb + 0x18, 0)
    wpq(cb + 0x20, 0)
    wpq(cb + 0x28, 0)
    wpq(cb + 0x30, 0)
    wpq(cb + 0x40, ARGMODE)
    # 多态引擎会秒级清零 slot——提交前重挂（幂等）
    wpq(BASE + SLOT1_RVA, st['code_page'])
    # 上次 call 的 finally 已还原 tap c.f——重挂（幂等），否则本次永不命中
    wpq(st['tap_closure'] + 0x30, st['gadget1'])
    wpq(cb + 0x10, clo)
    wpq(cb + 0x18, argbits)
    wpq(cb + 0x20, 0)
    wpq(cb + 0x28, 0)
    wpq(cb + 0x30, 0)
    c0 = q(cb)
    wpm(cb + 8, b'\x01')
    t0 = time.time()
    ok = False
    try:
        while time.time() - t0 < 30.0:
            time.sleep(0.02)
            if q(cb + 0x20) == 1:
                err = q(cb + 0x28)
                print(f'[OK] 通道完成: counter={q(cb)} errcode={err:#x} stage={q(cb + 0x30):#x} 耗时{(time.time() - t0) * 1000:.0f}ms')
                # v4.2 结果回读：cb+0x68=nresults，+0x70 起 TValue[2]（value/tt+extra/extra 各 8B）
                nres = q(cb + 0x68) & 0xffffffff
                def _tv(off):
                    v = q(cb + off); t = q(cb + off + 8) & 0xff
                    if t == 3:
                        return struct.unpack('<d', struct.pack('<Q', v))[0]
                    return f'raw({v:#x},tt={t})'
                if nres == 0:
                    print('    nresults=0（无返回值，res 槽不读）')
                elif nres == 1:
                    print(f'    nresults=1  res0={_tv(0x70)}')
                else:
                    print(f'    nresults={nres}  res0={_tv(0x70)}  res1={_tv(0x88)}')
                ok = True
                break
            alive, ec = process_alive()
            if not alive:
                print(f'[!!] 进程终止 退出码={ec} stage={q(cb + 0x30):#x}')
                sys.exit(2)
        if not ok:
            stg = q(cb + 0x30)
            hint = 'swap 后抛错（longjmp 走游戏 errorJmp）' if stg == 0x20 else 'strfind 未被调用'
            print(f'[!] 1.5s 未命中: stage={stg:#x}（{hint}）counter={q(cb)}')
    finally:
        # 无条件立即还原 c.f（窗口不变量）+ 清 flag/target（防残留误触发）
        wpq(st['tap_closure'] + 0x30, st['orig_cf'])
        wpm(cb + 8, b'\x00')
        wpq(cb + 0x10, 0)
        wpq(cb + 0x18, 0)
        print(f'[+] c.f 已还原 + flag/target 已清（窗口 {(time.time() - t0) * 1000:.0f}ms）')

elif CMD == 'hotscan':
    """全 gt C 闭包热点普查：分组批量 patch → 命中组二分 → 报告热函数。"""
    import math
    assert _anchors() is not None, f'锚点档案不可用: {_A_ERR}'
    assert L, 'L 未找到（角色可能未进世界）'
    LUA_D_CALL_RVA = _rv('lua_d_call_rva')
    SETJMP_RVA = _rv('setjmp_rva')
    SLOT1_RVA = _rv('slot1_rva')
    SLOT1_VA = BASE + SLOT1_RVA
    gt = q(L + 0x90)
    node = q(gt, 0x28)
    closures = []
    seen = set()
    for i in range(1 << 18):
        nk = node + i * 48
        kptr = q(nk, 24)
        if not (0x100000000 < kptr < 0x800000000000):
            continue
        if b1(kptr + 0x10) not in (4, 20):
            continue
        if b1(nk + 8) != 6:
            continue
        v = q(nk, 0)
        if v in seen:
            continue
        if b1(v + 0x10) != 6 or b1(v + 0x12) != 1:
            continue
        seen.add(v)
        nm = rd(kptr + 0x20, 32).split(b'\x00')[0].decode('utf-8', 'replace')
        closures.append((nm, v, q(v, 0x30)))
    print(f'[+] gt C 闭包（去重）: {len(closures)}')
    assert LUA_D_CALL_RVA and SETJMP_RVA, \
        'hotscan 走 v3 壳，需 lua_d_call/setjmp 锚点（当前 build 未定位——v4 产线用 arm/call）'
    code_page = k32.VirtualAllocEx(h, None, 0x1000, 0x3000, 0x40)
    sc = build_shellcode_v3(code_page, BASE + SETJMP_RVA, BASE + LUA_D_CALL_RVA)
    wpm(code_page, sc)
    wpm(code_page + CB_OFF, b'\x00' * 0xE0)
    cb = code_page + CB_OFF
    orig_slot = q(SLOT1_VA)
    hot = []
    try:
        G = 40
        for gi in range(0, len(closures), G):
            grp = closures[gi:gi + G]
            origs = [(v, q(v + 0x30)) for nm, v, cf in grp]
            wpq(cb, 0)
            for v, o in origs:
                wpq(v + 0x30, code_page)
            time.sleep(0.8)
            c = q(cb)
            for v, o in origs:
                wpq(v + 0x30, o)
            if c > 0:
                print(f'  组 {gi}-{gi+len(grp)}: 命中 {c} → 二分')
                cur = grp
                while len(cur) > 1:
                    half = len(cur) // 2
                    origs = [(nm, v, q(v + 0x30)) for nm, v, cf in cur]
                    wpq(cb, 0)
                    for nm, v, o in origs[:half]:
                        wpq(v + 0x30, code_page)
                    time.sleep(0.8)
                    c = q(cb)
                    for nm, v, o in origs[:half]:
                        wpq(v + 0x30, o)
                    cur = cur[:half] if c > 0 else cur[half:]
                nm, v, cf = cur[0]
                # 复测确认
                orig = q(v + 0x30)
                wpq(cb, 0)
                wpq(v + 0x30, code_page)
                time.sleep(1.0)
                c2 = q(cb)
                wpq(v + 0x30, orig)
                hot.append((nm, v, c2, c))
                print(f'  ★ 热点: {nm} closure={v:#x} cf_rva={cf - BASE:#x} 复测 {c2}/s')
            if len(hot) >= 5:
                break
    finally:
        print(f'[+] 热点清单: {[(nm, hex(v), c) for nm, v, c, _ in hot]}')
    json.dump([[nm, hex(v), c] for nm, v, c, _ in hot], open('flash_tap_hot.json', 'w'), indent=1)


elif CMD == 'flash_runscript':
    """cave trampoline v2（三件套）：RunScript(任意 Lua) 直调——零 .text 写。
    2026-11-27 实弹定案链（UNICORN_RUNSCRIPT_FINDINGS.md 终版 + 环境死刑修正）：
      .text 全区 PAGE_EXECUTE_READ，NtProtect/VirtualProtectEx 一律 0xC0000045 拒绝
      → .text patch 死刑。替代三件套：
      ① 私有 cave 页：VirtualAllocEx(0x690000, 0x10000)（低地址，R8 low32=0x699af1
        伪装成 gate2b 实证通过点）；cave@页内 0x9aec：E8→RunScript（R8=0x9af1+页基）
        + FF25→页内自槽 0x9b00（cont_va）——cave 页是我们自己的，永久在场零还原
      ② 门1 界槽闪改：0x540e778 u64→1 / 0x540e780 u32→0xFFFFFFFF（.data 可写实证；
        watch 5s 稳定，call 前写 finally 还原，同 slot 纪律）
      ③ 假闭包 @code_page+0x500（tt=6/marked=4/isC=1，c.f=cave）→ tap 偷梁换柱直调
      Unicorn 实证：tools/_t1_3piece.py T1 PASS（界改后 + low32 伪装 + E8 + 真表全过）。
    生命周期：cave 页 arm 时分配常驻；界槽/cont 槽 call 前写 finally 还原。
    用法: flash_tap.py <pid> flash_runscript <lua 源码...>
    """
    assert _anchors() is not None, f'锚点档案不可用: {_A_ERR}'
    assert L, 'L 未找到（角色可能未进世界）'
    assert os.path.exists(STATE), '无 state（未 arm）——flash_runscript 复用 tap 基础设施'
    st = json.load(open(STATE))
    RUNSCRIPT_CF_RVA = _rv(RUNSCRIPT_CF_RVA_NAME)
    assert RUNSCRIPT_CF_RVA, 'build_anchors.json 缺 runscript_cf——71139 之外 build 拒绝'
    code = ' '.join(ARGS).encode('utf-8')
    assert code, '用法: flash_runscript <lua 源码>'

    CAVE_PAGE_LO32 = 0x00690000      # 页基 low32（选点绑定：R8 low32 = 0x699af1）
    CAVE_PAGE_SIZE = 0x10000
    CAVE_OFF = 0x9aeb                # FF15 call 页内偏移（6B，ret=0x9af1 low32=0x699af1 绑定通过点）
    CAVE_CONT_OFF = 0x9b08           # 页内自槽（cont_va qword，0x9af1 处 FF25 jmp [0x9b08]）
    cave_call_va = CAVE_PAGE_LO32 + CAVE_OFF
    cave_cont_va = CAVE_PAGE_LO32 + CAVE_CONT_OFF
    runscript_va = BASE + RUNSCRIPT_CF_RVA

    # ---- 门1 界槽原值快照 ----
    g1_lo_rva, g1_hi_rva = 0x540e778, 0x540e780
    gate_lo_orig = q(BASE + g1_lo_rva)
    gate_hi_orig = struct.unpack('<I', rd(BASE + g1_hi_rva, 4))[0]
    print(f'[+] 门1 界槽: 下界[{g1_lo_rva:#x}]={gate_lo_orig:#x} 上界[{g1_hi_rva:#x}]={gate_hi_orig:#x}')
    # ---- 界槽可写性预检（2026-11-27 实弹定案：界槽在 .rdata（rva<0x5c9e000），
    #      与 .text 同样 PAGE_EXECUTE_READ + NtProtect 0xC0000045 硬拒——内核/AC 级
    #      MEM_IMAGE 写保护。三件套②不可实施 → 本命令 fail-closed。
    #      未来 build 若 .rdata 可写（无加固），此处自动放行。）
    _w_ok = False
    try:
        import ctypes as _ct
        _k = _ct.WinDLL('kernel32')
        _h2 = _k.OpenProcess(0x1FFFFF, False, PID)
        _probe = struct.pack('<Q', gate_lo_orig)
        _ok = _k.WriteProcessMemory(_h2, _ct.c_void_p(BASE + g1_lo_rva), _probe, 8, None)
        _w_ok = bool(_ok)   # 原值回写（幂等）：可写则无副作用，不可写即 False
    except Exception:
        _w_ok = False
    assert _w_ok, (
        '门1 界槽（.rdata 0x540e778/0x540e780）不可写（NtProtect/WPM 硬拒，'
        '与 .text 同级 MEM_IMAGE 写保护）——cave trampoline v2 三件套在此环境不可实施。'
        'RunScript 用户态封存（详见 UNICORN_RUNSCRIPT_FINDINGS.md §终局）。')


    # ---- ① 分配私有 cave 页（0x690000，低地址伪装）----
    cave_page = k32.VirtualAllocEx(h, ctypes.c_void_p(CAVE_PAGE_LO32), CAVE_PAGE_SIZE, 0x3000, 0x40)
    if not cave_page:
        # 幂等复用：页已存在（上一次调用泄漏/常驻）→ 校验是 RWX 私有页后沿用
        class _MBI(ctypes.Structure):
            _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                        ('AllocationProtect', wt.DWORD), ('PartitionId', wt.DWORD),
                        ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD),
                        ('Protect', wt.DWORD), ('Type', wt.DWORD)]
        _mbi = _MBI()
        k32.VirtualQueryEx(h, ctypes.c_void_p(CAVE_PAGE_LO32), ctypes.byref(_mbi), ctypes.sizeof(_mbi))
        assert (_mbi.State == 0x1000 and _mbi.Protect == 0x40 and _mbi.Type == 0x20000
                and _mbi.AllocationBase == CAVE_PAGE_LO32), (
            f'cave 页 0x690000 被非预期占用: State={_mbi.State:#x} Protect={_mbi.Protect:#x} '
            f'Type={_mbi.Type:#x} AllocBase={_mbi.AllocationBase:#x}')
        print(f'[~] cave 页已存在（复用）')
        cave_page = CAVE_PAGE_LO32
    assert cave_page == CAVE_PAGE_LO32, (
        f'cave 页分配失败/非期望基址: {cave_page:#x}（选点绑定 0x690000——'
        f'换页基需重算 call 偏移保持 R8 low32=0x699af1）')
    print(f'[+] cave 页 @ {cave_page:#x}（{CAVE_PAGE_SIZE // 1024}KB，R8 伪装 low32=0x699af1）')

    # ---- cave 页布局（T3 终验：tools/_t3_final.py PASS）----
    #   0x9aeb: FF 15 0F 00 00 00   call [rip+0xF] → RunScript 槽（gate2a FF/2 形态，
    #           [R8-6..R8-1] 全落在本指令内；R8=0x9af1+页基 low32=0x699af1 绑定实证通过点）
    #   0x9af1: E9 <rel32>          jmp cont_va（RunScript ret 落此处——R8 恰是本指令地址）
    #   0x9b00: RunScript 绝对地址（qword，FF15 间接槽）
    #   0x9b08: cont_va（qword，E9 目标——arm 后每次 call 前写，finally 清）
    ff = b'\xff\x15' + struct.pack('<i', (CAVE_PAGE_LO32 + 0x9b00) - (CAVE_PAGE_LO32 + CAVE_RET_RVA))
    wpm(CAVE_PAGE_LO32 + 0x9aeb, ff)
    # E9 rel32 在 cont_va 写入时构造（call 前写）——这里先占位写 0
    wpm(CAVE_RET_RVA,
        b'\xff\x25' + struct.pack('<i', (CAVE_PAGE_LO32 + 0x9b08) - (CAVE_PAGE_LO32 + CAVE_RET_RVA + 6)))
    wpm(CAVE_PAGE_LO32 + 0x9b00, struct.pack('<Q', runscript_va))
    print(f'[+] cave 页布局写入（FF15@0x9aeb → 槽@0x9b00={runscript_va:#x}；E9@0x9af1 运行时填 cont）')

    # ---- ③ 假闭包 @code_page+0x500 ----
    cp = st['code_page']; cb = cp + CB_OFF
    fake_clo = cp + FAKE_CLO_OFF
    wpm(fake_clo, b'\x00' * 0x40)
    wpm(fake_clo + 0x10, bytes([6, 4, 1, 0]))            # tt=6 marked=4 isC=1
    wpq(fake_clo + 0x30, cave_call_va)                   # c.f 槽 = cave
    assert b1(fake_clo + 0x10) == 6 and b1(fake_clo + 0x12) == 1, '假闭包写入失败'

    # ---- 续行地址（shellcode call rax 下一条）----
    sc = rd(cp, 0x400)
    SEQ = bytes([0x48, 0x89, 0xD9, 0xFF, 0xD0])
    off = sc.find(SEQ)
    assert off >= 0, 'shellcode 内未找到直调段（build 不符）'
    assert sc.find(SEQ, off + 1) < 0, '直调段序列不唯一'
    cont_va = cp + off + len(SEQ)
    print(f'[+] 直调段 @shellcode+{off:#x}，续行 = {cont_va:#x}')

    # ---- TString @code_page+0x600（argmode=3）----
    STR_OFF = 0x600
    assert 0 < len(code) <= 0x1000 - STR_OFF - 0x20, f'code 过长: {len(code)}B'
    ARG = cp + STR_OFF
    wpm(ARG, struct.pack('<QQ', 0, 0) + struct.pack('<B7x', 0x14)
        + struct.pack('<Q', len(code)) + code)

    # ---- cb 就绪 ----
    wpm(cb + 8, b'\x00'); wpq(cb + 0x10, 0); wpq(cb + 0x18, 0)
    wpq(cb + 0x20, 0); wpq(cb + 0x28, 0); wpq(cb + 0x30, 0)
    wpq(cb + 0x40, 3)
    wpq(BASE + _rv('slot1_rva'), cp)
    wpq(st['tap_closure'] + 0x30, st['gadget1'])
    wpq(cb + 0x10, fake_clo)
    wpq(cb + 0x18, ARG & 0xFFFFFFFFFFFFFFFF)
    t0 = time.time()
    ok = False
    try:
        # ★② 门1 界槽闪改（最后写=最小在场窗）+ 页内自槽
        wpm(cave_cont_va, struct.pack('<Q', cont_va))
        wpq(BASE + g1_lo_rva, 1)                          # 下界 → 1
        wpm(BASE + g1_hi_rva, struct.pack('<I', 0xFFFFFFFF))  # 上界 → max
        print(f'[+] 门1 界已闪改 + cont 槽就绪')
        wpm(cb + 8, b'\x01')
        while time.time() - t0 < 30.0:
            time.sleep(0.02)
            if q(cb + 0x20) == 1:
                err = q(cb + 0x28)
                print(f'[OK] 通道完成: counter={q(cb)} errcode={err:#x} stage={q(cb + 0x30):#x} '
                      f'耗时{(time.time() - t0) * 1000:.0f}ms')
                nres = q(cb + 0x68) & 0xffffffff
                def _tv(off_):
                    v = q(cb + off_); t = q(cb + off_ + 8) & 0xff
                    if t == 3:
                        return struct.unpack('<d', struct.pack('<Q', v))[0]
                    return f'raw({v:#x},tt={t})'
                if nres == 0:
                    print('    nresults=0')
                elif nres == 1:
                    print(f'    nresults=1  res0={_tv(0x70)}')
                else:
                    print(f'    nresults={nres}  res0={_tv(0x70)}  res1={_tv(0x88)}')
                ok = True
                break
            alive, ec = process_alive()
            if not alive:
                print(f'[!!] 进程终止 退出码={ec} stage={q(cb + 0x30):#x}')
                sys.exit(2)
        if not ok:
            stg = q(cb + 0x30)
            hint = ('swap 后抛错（longjmp，游戏存活）' if stg == 0x20
                    else 'strfind 未被调用（驱动停？）')
            print(f'[!] 1.5s 未命中: stage={stg:#x}（{hint}）counter={q(cb)}')
    finally:
        # 无条件还原：门1 界槽 → cont 槽（cave 页私有可不还但保持干净）→ c.f → flag/target
        try:
            wpq(BASE + g1_lo_rva, gate_lo_orig)
            wpm(BASE + g1_hi_rva, struct.pack('<I', gate_hi_orig))
            wpm(cave_cont_va, struct.pack('<Q', 0))
            wpq(st['tap_closure'] + 0x30, st['orig_cf'])
            wpm(cb + 8, b'\x00'); wpq(cb + 0x10, 0); wpq(cb + 0x18, 0)
            print(f'[+] 界槽/cont/c.f 已还原（窗口 {(time.time() - t0) * 1000:.0f}ms）'
                  f'  界槽现值: {q(BASE + g1_lo_rva):#x}/{struct.unpack("<I", rd(BASE + g1_hi_rva, 4))[0]:#x}')
        except Exception as ee:
            print(f'[!!] 还原异常（界槽可能残留！手工检查 0x540e778/0x540e780）: {ee!r}')
    print('[done] flash_runscript v2 单发结束')

elif CMD == 'disarm':
    if not os.path.exists(STATE):
        print('[=] 无 state，无需 disarm')
        sys.exit(0)
    st = json.load(open(STATE))
    wpq(st['tap_closure'] + 0x30, st['orig_cf'])
    # slot1 还原优先取 state（arm 时存入）——安全路径零档案依赖；旧 state 无
    # slot1 字段时才 fallback 档案（档案也坏则跳过 slot1 还原并明示，c.f 还原不受阻）
    slot1_va = st.get('slot1')
    if not slot1_va and st.get('orig_slot1') and _anchors() and _rv('slot1_rva'):
        slot1_va = BASE + _rv('slot1_rva')
    if st.get('orig_slot1') and slot1_va:
        wpq(slot1_va, st['orig_slot1'])
    elif st.get('orig_slot1'):
        print('[!] slot1 未还原（state 无 slot1 且档案不可用）——多态引擎秒级清零 slot，残留无害')
    os.remove(STATE)
    print('[OK] 已还原（closure c.f / slot1），与原状态逐字节一致')

elif CMD == 'cfswap':
    """调度级 c.f 直换：tap 闭包 c.f → 目标闭包 c.f（映像内），窗口期 spam 清零
    [sec+0]（门1 伪造），游戏自己 precallC 分发（门2 调用者校验天然成立）。
    用法: flash_tap.py <pid> cfswap <目标函数名> [持续秒=2.5]
    依据（2026-11-25 两道门逆向）：门1 [L+0xE0]+0 非 0 静默 bail（rva 0x1a89cd9）；
    门2 调用者校验陷阱 div rbx（rva 0x1a8a289，Security Crash 340）。"""
    import threading
    name = ARGS[0].encode() if ARGS else b'SitStandOrDescendStart'
    DUR = float(ARGS[1]) if len(ARGS) > 1 else 2.5
    assert L, 'L 未找到（角色可能未进世界）'
    sec = q(L + 0xE0)
    assert sec, 'sec_ctx 空'
    orig_sec0 = q(sec)
    print(f'[+] sec_ctx={sec:#x} 原值[+0x00]={orig_sec0:#x}')
    cands2 = walk_gt_all(name)
    assert cands2, f'{name} 无闭包'
    tgt_closure, tgt_cf = cands2[0]
    assert BASE < tgt_cf < BASE + 0x10000000, f'目标 c.f={tgt_cf:#x} 不在映像内（门2 需映像内分发）'
    print(f'[+] 目标 {name.decode()}: closure={tgt_closure:#x} c.f rva={tgt_cf - BASE:#x}')
    scands2 = walk_gt_all(b'strfind')
    assert scands2, 'strfind 无闭包'
    tap_closure, tap_orig_cf = scands2[0]
    print(f'[+] tap 闭包 strfind: {tap_closure:#x} orig c.f rva={tap_orig_cf - BASE:#x}')
    stop = threading.Event()

    def spam_sec0():
        while not stop.is_set():
            try:
                wpq(sec, 0)
            except Exception:
                break
            time.sleep(0.001)
    try:
        wpq(tap_closure + 0x30, tgt_cf)
        print(f'[+] c.f 直换生效: strfind → {name.decode()}，spam 清零 {DUR}s …')
        threading.Thread(target=spam_sec0, daemon=True).start()
        t0 = time.time()
        while time.time() - t0 < DUR:
            alive, ec = process_alive()
            if not alive:
                print(f'[!!] 进程死亡 退出码={ec}（新 boot 地址全变，无需还原）')
                stop.set()
                sys.exit(2)
            time.sleep(0.05)
    finally:
        stop.set()
        alive, _ = process_alive()
        if alive:
            wpq(tap_closure + 0x30, tap_orig_cf)
            wpq(sec, orig_sec0)
            print('[+] 已还原（c.f / sec[+0]）')
    print('[done] 观察游戏内效果')

elif CMD == 'gtswap':
    """gt 条目直换：把 gt 里 'strfind' 条目的 val 直接指向目标闭包——驱动调用
    strfind() 时 precallC 派发目标闭包本体：闭包身份/c.f/返回地址全链合法
    （c.f 直换只换指针，闭包身份仍是 strfind，身份校验会识破）。
    窗口期 spam 清零 [sec+0]（门1），门2 由游戏自身分发天然成立。
    用法: flash_tap.py <pid> gtswap <目标函数名> [持续秒=2.5]"""
    import threading
    name = ARGS[0].encode() if ARGS else b'SitStandOrDescendStart'
    DUR = float(ARGS[1]) if len(ARGS) > 1 else 2.5
    assert L, 'L 未找到（角色可能未进世界）'
    sec = q(L + 0xE0)
    assert sec, 'sec_ctx 空'
    orig_sec0 = q(sec)
    tgts = walk_gt_all(name)
    assert tgts, f'{name} 无闭包'
    tgt_closure = tgts[0][0]
    isC = b1(tgt_closure + 0x12)
    print(f'[+] 目标 {name.decode()}: closure={tgt_closure:#x} isC={isC}（0=LClosure Lua 函数，同样走游戏分发）')
    print(f'[+] 目标 {name.decode()}: closure={tgt_closure:#x}')
    # 找 gt 里 strfind 的全部节点（val TValue @ node+0，value@0/tt@+8）
    # 同时扫 l_gt(L+0x90) 与 registry globals（HANDOFF 增量11：两份表独立）
    tables = [('l_gt', q(L + 0x90))]
    G = q(L + 0x38)
    registry = q(G + 0xb8)          # registry TValue 的 value
    arr = q(registry + 0x20)        # registry array
    for idx in (1, 2):              # array[1]/array[2]（TValue 24B 步长，0 起）
        t = q(arr + idx * 24)
        if 0x100000000 < t < 0x800000000000 and b1(t + 0x10) == 5:
            tables.append((f'registry[{idx}]', t))
    nodes = []
    for tname, tbl in tables:
        if not (0x100000000 < tbl < 0x800000000000):
            continue
        node = q(tbl, 0x28)
        for i in range(1 << 18):
            nk = node + i * 48
            kptr = q(nk, 24)
            if not (0x100000000 < kptr < 0x800000000000):
                continue
            if b1(kptr + 0x10) not in (4, 20):
                continue
            nb = rd(kptr + 0x20, 32)
            if nb.split(b'\x00')[0] != b'strfind' or b1(nk + 8) != 6:
                continue
            nodes.append(nk)
            print(f'[+] strfind 节点 {nk:#x}（{tname}）')
    print(f'[+] strfind 节点 ×{len(nodes)}: {[hex(n) for n in nodes]}')
    saved = [(nk, q(nk, 0)) for nk in nodes]
    stop = threading.Event()

    def spam_sec0():
        while not stop.is_set():
            try:
                wpq(sec, 0)
            except Exception:
                break
            time.sleep(0.001)
    try:
        for nk, _ in saved:
            wpq(nk, tgt_closure)   # val.value = 目标闭包（tt 仍=6 不动）
        print(f'[+] gt 条目直换生效: strfind → {name.decode()}，spam 清零 {DUR}s …')
        threading.Thread(target=spam_sec0, daemon=True).start()
        t0 = time.time()
        while time.time() - t0 < DUR:
            alive, ec = process_alive()
            if not alive:
                print(f'[!!] 进程死亡 退出码={ec}（新 boot 地址全变，无需还原）')
                stop.set()
                sys.exit(2)
            time.sleep(0.05)
    finally:
        stop.set()
        alive, _ = process_alive()
        if alive:
            for nk, old in saved:
                wpq(nk, old)
            wpq(sec, orig_sec0)
            print('[+] 已还原（gt 条目 / sec[+0]）')
    print('[done] 观察游戏内效果')

else:
    print(f'未知命令 {CMD}')
