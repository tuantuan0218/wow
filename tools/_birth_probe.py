# -*- coding: utf-8 -*-
# _birth_probe.py — 出生窗口侦查：挂起期 .text/.rdata 可写性验证（emo 路线判据实验）
# 纪律：写单字节=原值回写（幂等）；探针点=终裁 cave 点 0x699aec 与界槽 0x540e778；
#       放行后游戏应正常到登录界面；全程不 patch 任何逻辑。
# 用法: python tools/_birth_probe.py
# 输出: tools/_birth_probe.json
import ctypes, ctypes.wintypes as wt, struct, time, sys, os, json

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.SuspendThread.argtypes = [ctypes.c_void_p]
k32.ResumeThread.argtypes = [ctypes.c_void_p]
k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]


class PE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ProcessID', wt.DWORD),
                ('th32DefaultHeapID', ctypes.POINTER(ctypes.c_ulong)), ('th32ModuleID', wt.DWORD),
                ('cntThreads', wt.DWORD), ('th32ParentProcessID', wt.DWORD),
                ('pcPriClassBase', ctypes.c_void_p), ('dwFlags', wt.DWORD),
                ('szExeFile', ctypes.c_char * 260)]


class TE32(ctypes.Structure):
    _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD), ('th32ThreadID', wt.DWORD),
                ('th32OwnerProcessID', wt.DWORD), ('tpDeltaPri', ctypes.c_long),
                ('tpPri', ctypes.c_long)]


k32.Thread32First.restype = wt.BOOL
k32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.POINTER(TE32)]
k32.Thread32Next.restype = wt.BOOL
k32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.POINTER(TE32)]


def wow_pids():
    # psutil 版（Toolhelp A 版在此环境 szExeFile 错位，实测不可靠）
    import psutil
    out = set()
    for p in psutil.process_iter(['name']):
        try:
            if p.info['name'] and p.info['name'].lower() == 'wow.exe':
                out.add(p.pid)
        except Exception:
            pass
    return out


def thread_ids(pid):
    snap = k32.CreateToolhelp32Snapshot(0x4, pid)
    if not snap:
        return []
    te = TE32()
    te.dwSize = ctypes.sizeof(te)
    out = []
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid:
            out.append(te.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap)
    return out


def rpm(h, va, n):
    buf = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)) and got.value == n:
        return buf.raw
    return None


def wpm(h, va, data):
    got = ctypes.c_size_t(0)
    return bool(k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), ctypes.byref(got)))


def module_base(h):
    psapi = ctypes.WinDLL('psapi')
    class MI(ctypes.Structure):
        _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
    mods = (ctypes.c_void_p * 8)()
    need = ctypes.c_uint32(0)
    psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 0x03)
    if not mods[0]:
        return None
    mi = MI()
    psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
    return mi.lpBaseOfDll


result = {'phases': []}

# ══ Phase 1: 出生抓捕 ══
print('[P1] 等待新 Wow.exe 出生（10ms 轮询）…')
old = wow_pids()
print(f'    现存: {old or "无"}')
t_end = time.time() + 120
new_pid = None
while time.time() < t_end:
    cur = wow_pids()
    born = cur - old
    if born:
        new_pid = born.pop()
        print(f'[P1] 新生 pid={new_pid}')
        break
    old = cur
    time.sleep(0.01)
if not new_pid:
    print('[!!] 120s 无新 Wow.exe——请先跑 relaunch_game.py')
    sys.exit(2)

# 抓出生时间线：OpenProcess + 快速挂起（初始化被冻结）
h = k32.OpenProcess(0x1FFFFF, False, new_pid)
assert h, f'OpenProcess fail err={ctypes.GetLastError()}'
tids = thread_ids(new_pid)
suspended = 0
for tid in tids:
    th = k32.OpenThread(0x0002, False, tid)  # THREAD_SUSPEND_RESUME
    if th:
        c = k32.SuspendThread(th)
        if c != 0xFFFFFFFF:
            suspended += 1
        k32.CloseHandle(th)
    time.sleep(0.002)
print(f'[P1] 已挂起 {suspended}/{len(tids)} 线程')
result['phases'].append({'phase': 'P1_birth', 'pid': new_pid, 'threads': len(tids), 'suspended': suspended})

# 等模块表出现（进程刚出生可能模块还没 map 完）
BASE = None
for _ in range(200):
    BASE = module_base(h)
    if BASE:
        break
    time.sleep(0.01)
print(f'[P1] BASE={hex(BASE) if BASE else "未映射"}')
result['phases'].append({'phase': 'P1_base', 'base': hex(BASE) if BASE else None})
if not BASE:
    # 放行避免僵死
    for tid in tids:
        th = k32.OpenThread(0x0002, False, tid)
        if th:
            k32.ResumeThread(th)
            k32.CloseHandle(th)
    print('[!!] 模块表未就绪，放行退出')
    sys.exit(2)

# ══ Phase 2: 挂起态可写性矩阵 ══
# 探针点：.text gate2 cave 点(rva 0x699aec)、.text 入口附近(0x1000)、.rdata 界槽(0x540e778)、
#          .data slot1(0x84a9bb8，对照——运行期实证可写)
# 方法：读原值 → 写回原值（幂等）→ 判 WPM 布尔
probes = [('text_gate2_cave', 0x699aec, 1), ('text_start', 0x1000, 1),
          ('rdata_gate_lo', 0x540e778, 8), ('data_slot1', 0x84a9bb8, 8)]
matrix = []
print('\n[P2] 挂起态可写性矩阵（写原值幂等探针）:')
for name, rva, n in probes:
    orig = rpm(h, BASE + rva, n)
    if orig is None:
        matrix.append({'probe': name, 'rva': hex(rva), 'readable': False, 'writable': None})
        print(f'  {name:18s} {rva:#x}: 读失败（未解密/未提交）')
        continue
    ok = wpm(h, BASE + rva, orig)
    matrix.append({'probe': name, 'rva': hex(rva), 'readable': True, 'writable': bool(ok),
                   'orig': orig.hex()})
    print(f'  {name:18s} {rva:#x}: 读✓ 写{"✓" if ok else "✗"}  orig={orig[:8].hex()}…')
result['phases'].append({'phase': 'P2_suspend_matrix', 'probes': matrix})

# 再测 VirtualProtectEx / NtProtect（挂起态）
class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('PartitionId', wt.DWORD),
                ('RegionSize', ctypes.c_size_t), ('State', wt.DWORD),
                ('Protect', wt.DWORD), ('Type', wt.DWORD)]
prot_info = []
for name, rva, n in probes[:3]:
    page = (BASE + rva) & ~0xFFF
    mbi = MBI()
    k32.VirtualQueryEx(h, ctypes.c_void_p(page), ctypes.byref(mbi), ctypes.sizeof(mbi))
    old = wt.DWORD(0)
    ok_vp = bool(k32.VirtualProtectEx(h, ctypes.c_void_p(page), 0x1000, 0x40, ctypes.byref(old)))
    prot_info.append({'probe': name, 'page': hex(page), 'protect': hex(mbi.Protect),
                      'type': hex(mbi.Type), 'state': hex(mbi.State),
                      'vprotect_0x40': ok_vp, 'old_protect': hex(old.value)})
    if ok_vp:
        old2 = wt.DWORD(0)
        k32.VirtualProtectEx(h, ctypes.c_void_p(page), 0x1000, old.value, ctypes.byref(old2))
    print(f'  VProtect {name}: {ok_vp}  protect={hex(mbi.Protect)} type={hex(mbi.Type)}')
result['phases'].append({'phase': 'P2_protect', 'info': prot_info})

# ══ Phase 3: 放行 + 活体无损判定 ══
resumed = 0
for tid in tids:
    th = k32.OpenThread(0x0002, False, tid)
    if th:
        c = k32.ResumeThread(th)
        if c != 0xFFFFFFFF:
            resumed += 1
        k32.CloseHandle(th)
print(f'\n[P3] 已放行 {resumed}/{len(tids)} 线程')
result['phases'].append({'phase': 'P3_resume', 'resumed': resumed})

json.dump(result, open(r'D:\tdsh\wow\tools\_birth_probe.json', 'w', encoding='utf-8'), indent=1)
print('\n[ok] → tools/_birth_probe.json')
print(f'pid={new_pid} 保留运行（观察是否正常到登录界面）')
