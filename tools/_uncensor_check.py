# -*- coding: utf-8 -*-
# _uncensor_check.py - 只读体检：当前 Wow.exe 的 overrideArchive 反和谐真值
# 用法: python tools/_uncensor_check.py [pid]
# 判据: 默认值字节 ==0 且 svc 四个槽位指向的字符串全部 =='0' 才算反和谐在
# 退出码: 0=已反和谐 1=被重置(和谐) 2=没游戏 3=读不到
import ctypes, ctypes.wintypes as wt, struct, sys

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
# ★2026-12-19 71542 重标定（客户端今日更新，活体扫描唯一定点，pid=14752 在世界实扫）。
# 71427 旧偏移：0x85E15C8/0x85E1510/0x855DF64（仅存档，不再使用）。
# ★71542 三偏移相对 71427 全部统一 +0x49000（.data 段整体平移，交叉自洽）。
UNCENSOR_RVA = 0x862A5C8
SVC_RVA      = 0x862A510
# ★2026-12-14 71346 [forever] violenceLevel 运行时全局（71542=0x85A6F64，.text
# FindViolenceRva 签名扫描唯一命中；2=国际服正常档红血，zhCN 进世界被钳 1）。
# 12-07 建环起从未写过它 = 血液/gore 层从未反和谐（12-14 根因实锤，pin 已补写）。
VIOLENCE_RVA = 0x85A6F64
SIG_RVA      = None   # ★71346 定案：.text 内 0F94C3 达 301 处，单点签名废弃
# ★2026-12-09 判据更正（对齐上游 CNWoW_Patcher v1.24.1 写前校验 + 活体 dump）：
#   71309 的 overrideArchive in-object 真值 = 值字符串视图 +0x08/+0x50（指 "1"）
#   + 数值三元组 +0x10..+0x1B（1.0f/1/1）。
#   ★2026-12-10 定案（e47b9d5 实证，推翻 b5e4c3a 时期旧口径）：+0x118/+0x160/0x120
#   「是相邻对象、写它们=崩溃向量」的说法已被推翻——pin 写集=全量 4 槽+0x120..0x12B
#   归零，收窄反而画面失效；改写集必须过用户视觉确认。本工具只把 +0x118/+0x160
#   作信息展示、不参与 pass/fail，这是判定口径，不是写集上限。
SLOTS        = (0x08, 0x50)          # 参与判定的真值槽位
INFO_SLOTS   = (0x118, 0x160)       # 仅信息展示；写集仍含它们（e47b9d5 实证）
TRIPLE_OFF   = 0x10                 # 数值三元组 (1.0f,1,1) → (0,0,0)

k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenProcess.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.restype = wt.BOOL


class PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('pid', wt.DWORD),
                ('defHeap', ctypes.c_void_p), ('modID', wt.DWORD), ('cntThreads', wt.DWORD),
                ('ppid', wt.DWORD), ('priClass', ctypes.c_long), ('flags', wt.DWORD),
                ('exe', ctypes.c_wchar * 260)]


class ME32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('mid', wt.DWORD), ('ppid', wt.DWORD),
                ('gcnt', wt.DWORD), ('pcnt', wt.DWORD),
                ('base', ctypes.POINTER(ctypes.c_byte)), ('size', wt.DWORD),
                ('hmod', ctypes.c_void_p), ('name', ctypes.c_wchar * 256),
                ('path', ctypes.c_wchar * 260)]


def find_wow_pids():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    pe = PE32(); pe.dwSize = ctypes.sizeof(PE32)
    out = []
    ok = k32.Process32FirstW(snap, ctypes.byref(pe))
    while ok:
        if pe.exe.lower() == 'wow.exe':
            out.append(pe.pid)
        ok = k32.Process32NextW(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def module_base(pid):
    snap = k32.CreateToolhelp32Snapshot(0x18, pid)
    if not snap or snap == -1:
        return None
    me = ME32(); me.dwSize = ctypes.sizeof(ME32)
    b = None
    ok = k32.Module32FirstW(snap, ctypes.byref(me))
    while ok:
        if me.name.lower() == 'wow.exe':
            b = ctypes.cast(me.base, ctypes.c_void_p).value
            break
        ok = k32.Module32NextW(snap, ctypes.byref(me))
    k32.CloseHandle(snap)
    return b


def read_mem(h, addr, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t()
    if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
        return buf.raw[:got.value]
    return None


def read_q(h, addr):
    d = read_mem(h, addr, 8)
    return struct.unpack('<Q', d)[0] if d and len(d) == 8 else 0


def read_cstr(h, addr, n=8):
    if not addr:
        return None
    d = read_mem(h, addr, n)
    return d.split(b'\x00')[0] if d else None


def main():
    pids = find_wow_pids()
    if not pids:
        print('[!] 没有 Wow.exe 在跑')
        return 2
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else pids[0]
    if pid not in pids:
        print(f'[!] pid={pid} 不是 Wow.exe (在跑的: {pids})')
        return 2
    base = module_base(pid)
    if not base:
        print(f'[!] pid={pid} 拿不到模块基址')
        return 3
    h = k32.OpenProcess(0x1F0FFF, False, pid) or k32.OpenProcess(0x0438, False, pid)
    if not h:
        print(f'[!] OpenProcess 失败 err={ctypes.get_last_error()}')
        return 3
    try:
        sig = read_mem(h, base + SIG_RVA, 3) if SIG_RVA is not None else None
        val = read_mem(h, base + UNCENSOR_RVA, 1)
        svc = read_q(h, base + SVC_RVA)
        name = read_cstr(h, svc + 0x88, 16) if svc else None
        print(f'pid={pid} base={hex(base)}')
        if sig is not None:
            print(f'sig        = {sig.hex() if sig else None}  (期望 0f94c3)')
        else:
            print('sig        = N/A（71346 单点签名已废弃，svc 语义判据为准）')
        print(f'默认值字节 = {val.hex() if val else None}  (00=0 已反和谐 / 01=1 被重置)')
        print(f'svc        = {hex(svc)} name={name}')
        slot_vals = []
        if name == b'overrideArchive':
            for s in SLOTS:
                q = read_q(h, svc + s)
                slot_vals.append((s, q, read_cstr(h, q, 8)))
            for s, q, sv in slot_vals:
                print(f'  slot {s:#04x} -> {q and hex(q) or 0} str={sv}')
            tri = read_mem(h, svc + TRIPLE_OFF, 12)
            triple_zero = bool(tri) and tri == bytes(12)
            print(f'  triple {TRIPLE_OFF:#04x} -> {tri.hex(" ") if tri else None}'
                  f'  ({"已归零" if triple_zero else "期望 00000000 00000000 00000000"})')
            for s in INFO_SLOTS:
                q = read_q(h, svc + s)
                print(f'  info {s:#04x} -> {q and hex(q) or 0} str={read_cstr(h, q, 8)}'
                      f'  （仅展示；写集仍含它们，不参与判定）')
        else:
            print('  [!] svc 不是 overrideArchive —— 偏移/版本可能变了')
        byte_ok = bool(val) and val[0] == 0
        slots_ok = bool(name == b'overrideArchive') and bool(slot_vals) \
                   and all(sv == b'0' for _, _, sv in slot_vals) and triple_zero
        # violenceLevel（12-14 18:4x 用户视觉确认后纳入判据：双层缺一不可绿）
        vio = read_mem(h, base + VIOLENCE_RVA, 4)
        vio_val = struct.unpack('<I', vio)[0] if vio and len(vio) == 4 else None
        print(f'  violence = {vio_val}  (2=红血正常档 / 1=zhCN 钳回绿血 / None=读不到)')
        print()
        print(f'判定: 默认值字节={"0" if byte_ok else "非0"}'
              f' svc槽位={"全0" if slots_ok else "有非0/读不到"}'
              f' violence={"2" if vio_val == 2 else "非2"}')
        if byte_ok and slots_ok and vio_val == 2:
            print('>>> 状态: 反和谐在 (双层真值：overrideArchive=0 + violenceLevel=2)')
            return 0
        print('>>> 状态: 反和谐掉了（某层被重置）—— 检查 pin/watcher 后重登')
        return 1
    finally:
        k32.CloseHandle(h)


if __name__ == '__main__':
    sys.exit(main())
