# -*- coding: utf-8 -*-
# thunk_survey2.py — 深扫 API c.f 函数体（前 64B）内的 ff 25 + e9 跳转链
# 用法：python thunk_survey2.py <pid>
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

api_map = json.load(open(r'D:\tdsh\wow\tools\api_full_map.json'))
cold = json.load(open(r'D:\tdsh\wow\tools\cold_slots.json'))
cold_slots = {int(k, 16): v for k, v in cold['slots'].items()}
watch_changes = cold.get('changes', {})
print(f'[+] api_full_map: {len(api_map)} API')

results = []
for name, cf_rva_s in sorted(api_map.items()):
    cf_rva = int(cf_rva_s, 16)
    cur = cf_rva
    seen = set()
    for hop in range(4):   # 跟 e9 跳转链最多 4 跳
        d = rd(BASE + cur, 64)
        if len(d) < 8:
            break
        if d[:2] == b'\xff\x25':
            disp = struct.unpack_from('<i', d, 2)[0]
            slot_rva = cur + 6 + disp
            slot_val = q(BASE + slot_rva)
            cs = cold_slots.get(slot_rva)
            stable = (hex(slot_rva) not in watch_changes) if watch_changes else '?'
            info = {'name': name, 'thunk_rva': hex(cur), 'slot_rva': hex(slot_rva),
                    'slot_val_rva': hex(slot_val - BASE) if slot_val >= BASE else hex(slot_val),
                    'hops': hop}
            if cs:
                info.update(sec=cs['sec'], gcount=cs['gcount'], watch_stable=stable)
            results.append(info)
            print(f"  [THUNK] {name:34s} thunk={cur:#x} slot={slot_rva:#x} "
                  f"val={info['slot_val_rva']} hop={hop} sec={info.get('sec')} "
                  f"gcount={info.get('gcount')} stable={info.get('watch_stable')}")
            break
        if d[0] == 0xe9:   # jmp rel32 → 可能跳到 thunk
            rel = struct.unpack_from('<i', d, 1)[0]
            nxt = cur + 5 + rel
            if nxt == cur or nxt in seen:
                break
            seen.add(nxt)
            cur = nxt
            continue
        # 体内扫 ff 25（前 64B，跳过首 2 字节）
        for off in range(2, len(d) - 6):
            if d[off] == 0xff and d[off + 1] == 0x25:
                disp = struct.unpack_from('<i', d, off + 2)[0]
                slot_rva = cur + off + 6 + disp
                slot_val = q(BASE + slot_rva)
                print(f"  [body ff25 @{cur + off:#x}] {name:34s} slot={slot_rva:#x} val={slot_val - BASE:#x} (体内偏移 {off:#x}，非入口)")
        break

print(f'\n=== c.f（含 e9 链后）= thunk 的 API 共 {len(results)} ===')
json.dump(results, open(r'D:\tdsh\wow\tools\thunk_survey2.json', 'w'), indent=1)
print('saved thunk_survey2.json')
