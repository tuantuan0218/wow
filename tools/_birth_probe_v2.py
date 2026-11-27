# -*- coding: utf-8 -*-
# _birth_probe_v2.py — 解密完成瞬间窗口探测
# 时间线：壳态 .text（f1…）→ 游戏解密 → 明文态（0000000090…）→ 防护上锁（WPM 拒）
# 目标：高频监控 0x699aec 字节，明文出现瞬间试写（原值回写幂等）——判「解密后窗口」是否存在
# 用法: 先跑本脚本（守护），再 relaunch_game.py
import ctypes, ctypes.wintypes as wt, struct, time, sys, json

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

import psutil


def wow_pids():
    out = set()
    for p in psutil.process_iter(['name']):
        try:
            if p.info['name'] and p.info['name'].lower() == 'wow.exe':
                out.add(p.pid)
        except Exception:
            pass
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


PLAIN = bytes.fromhex('0000000090f88ac9')   # 明文态签名（8B @0x699aec）
CAVE = 0x699aec
result = {}

print('[P1] 等待新生 Wow.exe…')
old = wow_pids()
t_end = time.time() + 120
pid = None
while time.time() < t_end:
    born = wow_pids() - old
    if born:
        pid = born.pop()
        break
    old = wow_pids()
    time.sleep(0.005)
if not pid:
    print('[!!] 无新生')
    sys.exit(2)
print(f'[P1] pid={pid}')
t0 = time.time()

h = k32.OpenProcess(0x1FFFFF, False, pid)
BASE = None
for _ in range(500):
    BASE = module_base(h)
    if BASE:
        break
    time.sleep(0.002)
print(f'[P1] BASE={hex(BASE)}')
if not BASE:
    sys.exit(2)

# ══ 高频监控：壳态→明文转变时刻，转变后每轮试写 ══
decrypted_at = None
write_results = []
probe_rounds = 0
while time.time() - t0 < 90:
    data = rpm(h, BASE + CAVE, 8)
    probe_rounds += 1
    if data is None:
        continue
    if data == PLAIN:
        if decrypted_at is None:
            decrypted_at = time.time() - t0
            print(f'[P2] ★明文出现 t={decrypted_at:.3f}s（{probe_rounds} 轮监控）')
        # 明文态 → 试写原值回写（幂等）
        ok = wpm(h, BASE + CAVE, data)
        write_results.append({'t': round(time.time() - t0, 3), 'writable': ok})
        if not ok:
            print(f'[P2] t={time.time() - t0:.3f}s 写被拒——上锁点')
            break
    # 500µs 轮询（高频）
print(f'[P2] 监控 {probe_rounds} 轮，明文 t={decrypted_at}，可写结果序列 {len(write_results)} 条')
if write_results:
    oks = [w for w in write_results if w['writable']]
    print(f'    可写窗口: {len(oks)} 轮，t 范围 [{oks[0]["t"]:.3f}s, {oks[-1]["t"]:.3f}s]' if oks else '    无可写轮次')

result = {'pid': pid, 'base': hex(BASE), 'decrypted_at': decrypted_at,
          'probe_rounds': probe_rounds, 'writes': write_results}
json.dump(result, open(r'D:\tdsh\wow\tools\_birth_probe_v2.json', 'w', encoding='utf-8'), indent=1)
print('[ok] → _birth_probe_v2.json')
print(f'pid={pid} 保留运行')
