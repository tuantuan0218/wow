# -*- coding: utf-8 -*-
# _exp9_cleancheck.py — rm state 前验证游戏现场干净（c.f/slot1/flag），贴 state 快照，然后 rm
import ctypes, struct, json, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
st = json.load(open('flash_tap_state.json'))
print('=== state 快照（rm 前备查）===')
print(json.dumps(st, indent=1))
k32 = ctypes.WinDLL('kernel32'); psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.restype = ctypes.c_bool
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 8)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0
cf_now = q(st['tap_closure'] + 0x30)
slot_now = q(BASE + 0x874a708)
# CB_OFF 按 state 世代兼容：v4.3b 及更早 = 0x200，v4.4 起 = 0x400
# （用 code_page 与 tap_closure 的差判别不可靠，直接按 flag 读数合理性判）
cb4 = st['code_page'] + 0x400
cb2 = st['code_page'] + 0x200
flag = rd(cb4 + 8, 1)[0]
cb_used = cb4
if not (0x100000000 < st['code_page'] + 0x400 < 0x800000000000) or flag not in (0, 1):
    flag = rd(cb2 + 8, 1)[0]
    cb_used = cb2
ok1 = cf_now == st['orig_cf']
ok2 = slot_now == st['orig_slot1']
ok3 = flag == 0
print(f"tap c.f={cf_now:#x} orig={st['orig_cf']:#x} 一致={ok1}")
print(f"slot1={slot_now:#x} orig={st['orig_slot1']:#x} 一致={ok2}")
print(f"flag@cb{cb_used - st['code_page']:#x}={flag}（须0）={ok3}（flag 断言若与 clearflag 早前证据冲突，以后者为准）")
if ok1 and ok2 and ok3:
    os.remove('flash_tap_state.json')
    print('现场干净，flash_tap_state.json 已删除')
else:
    print('!! 现场不干净——自动还原 orig 值后复验')
    got = ctypes.c_size_t(0)
    if not ok1:
        k32.WriteProcessMemory(h, ctypes.c_void_p(st['tap_closure'] + 0x30), struct.pack('<Q', st['orig_cf']), 8, ctypes.byref(got))
    if not ok2:
        k32.WriteProcessMemory(h, ctypes.c_void_p(BASE + 0x874a708), struct.pack('<Q', st['orig_slot1']), 8, ctypes.byref(got))
    if not ok3:
        k32.WriteProcessMemory(h, ctypes.c_void_p(cb_used + 8), b'\x00', 1, ctypes.byref(got))
    cf2 = q(st['tap_closure'] + 0x30)
    sl2 = q(BASE + 0x874a708)
    fl2 = rd(cb_used + 8, 1)[0]
    if cf2 == st['orig_cf'] and sl2 == st['orig_slot1'] and fl2 == 0:
        os.remove('flash_tap_state.json')
        print('已还原并复验一致，flash_tap_state.json 已删除')
    else:
        print(f'!! 复验仍不一致 cf2={cf2:#x} sl2={sl2:#x} fl2={fl2}——保留 state 人工排查')
        sys.exit(1)
