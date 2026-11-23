# -*- coding: utf-8 -*-
# thunk_survey.py — 普查全部 API 闭包 c.f，找「c.f 本身就是 ff 25 thunk」的 API
# 新战术核心（增量 31）：这些 API 经 [slot] 分发且 c.f 合法不变，
# 我们只 patch slot 值=T0，全程不动闭包 → 骑游戏自己的热补丁 thunk。
# 用法：python thunk_survey.py <pid>
import ctypes, struct, json, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
k32 = ctypes.WinDLL('kernel32')
psapi = ctypes.WinDLL('psapi')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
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
print(f'BASE={BASE:#x}')

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

# 冷槽数据（上会话 watch 600s 稳定性 + 节归属）
cold = json.load(open(r'D:\tdsh\wow\tools\cold_slots.json'))
cold_slots = {int(k, 16): v for k, v in cold['slots'].items()}
watch_changes = cold.get('changes', {})
api_map = json.load(open(r'D:\tdsh\wow\tools\api_full_map.json'))
print(f'[+] api_full_map: {len(api_map)} API')

# 普查：批量读映像 .text（一次读 .text 全量，按 ff 25 解析）
# 直接逐 API 读前 16 字节（392 次小读，够快）
thunk_apis = {}   # name -> {thunk_rva, slot_rva, slot_val}
for name, cf_rva_s in sorted(api_map.items()):
    cf_rva = int(cf_rva_s, 16)
    d = rd(BASE + cf_rva, 16)
    if len(d) < 8:
        print(f'  [!] {name}: cf_rva {cf_rva_s} 读失败')
    if d[:2] == b'\xff\x25':
        disp = struct.unpack_from('<i', d, 2)[0]
        slot_rva = cf_rva + 6 + disp
        slot_val = q(BASE + slot_rva)
        thunk_apis[name] = {
            'thunk_rva': hex(cf_rva), 'slot_rva': hex(slot_rva),
            'slot_val_rva': hex(slot_val - BASE) if slot_val >= BASE else hex(slot_val),
            'head': d[:8].hex(),
        }

print(f'\n=== c.f 本身就是 ff 25 thunk 的 API = {len(thunk_apis)} 个 ===')
# 与冷槽数据交叉
for name, info in thunk_apis.items():
    sr = int(info['slot_rva'], 16)
    cs = cold_slots.get(sr)
    stable = hex(sr) not in watch_changes if watch_changes else '?'
    extra = ''
    if cs:
        extra = f" | 冷槽数据: sec={cs['sec']} gcount={cs['gcount']} watch_stable={stable} val={info['slot_val_rva']}"
    print(f"  {name:36s} thunk={info['thunk_rva']:>10s} slot={info['slot_rva']:>10s} val={info['slot_val_rva']}{extra}")

# 关注组单独报告
print('\n=== UnitHealth 系/高频关注组 ===')
for key in ['UnitHealth', 'UnitHealthMax', 'UnitPower', 'UnitName', 'strfind', 'CastSpell',
            'CastSpellByID', 'RunScript', 'UnitExists', 'UnitIsDead', 'UnitAura',
            'GetSpellBookItemName', 'UseAction', 'GetTime', 'print']:
    if key not in api_map:
        print(f'  {key:24s} 不在 api_full_map')
        continue
    cf_rva = int(api_map[key], 16)
    d = rd(BASE + cf_rva, 16)
    is_thunk = d[:2] == b'\xff\x25'
    print(f"  {key:24s} cf={cf_rva:#x} ff25={'YES' if is_thunk else 'no '} head={d[:6].hex()}")

json.dump(thunk_apis, open(r'D:\tdsh\wow\tools\thunk_survey.json', 'w'), indent=1)
print('\nsaved thunk_survey.json')
