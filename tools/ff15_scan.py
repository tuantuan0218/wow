# -*- coding: utf-8 -*-
# ff15_scan.py — 全 .text 扫 ff 15 (call [rip+disp32]) 间接调用，找 .data 目标槽
# 用法：python ff15_scan.py <pid> [outdir]
import ctypes, struct, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import numpy as np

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

# PE 节表
hdr = rd(BASE, 0x1000)
pe = struct.unpack_from('<I', hdr, 0x3C)[0]
nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
opt = pe + 24
sec_off = opt + struct.unpack_from('<H', hdr, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    name = hdr[o:o + 8].rstrip(b'\0').decode(errors='replace')
    vs, va, rs = struct.unpack_from('<III', hdr, o + 8)
    chars = struct.unpack_from('<I', hdr, o + 36)[0]
    secs.append({'name': name, 'rva': va, 'vsize': vs,
                 'exec': bool(chars & 0x20000000), 'write': bool(chars & 0x80000000)})
    print(f"  {name:8} rva={va:#x} vsize={vs:#x} {'X' if chars & 0x20000000 else ' '}{'.W' if chars & 0x80000000 else ''}")

text = next(s for s in secs if s['name'] == '.text')
lo, hi = text['rva'], text['rva'] + text['vsize']

CH = 8 * 1024 * 1024
calls = []   # (site_rva, slot_rva)
off = 0
buf = b''
while off < hi - lo:
    n = min(CH + 8, hi - lo - off)
    chunk = rd(BASE + lo + off, n)
    if not chunk:
        off += n; continue
    blob = buf[-5:] + chunk if buf else chunk
    start_rva = lo + off - (5 if buf else 0)
    arr = np.frombuffer(blob, dtype=np.uint8)
    m = np.nonzero((arr[:-6] == 0xFF) & (arr[1:-5] == 0x15))[0]
    for i in m:
        if i + 6 > len(blob): continue
        disp = struct.unpack_from('<i', blob, i + 2)[0]
        c_rva = start_rva + int(i)
        s_rva = c_rva + 6 + disp
        calls.append((c_rva, s_rva))
    off += CH
    buf = chunk
print(f'[+] ff 15 调用点总数 = {len(calls)}')

def sec_of(rva):
    for s in secs:
        if s['rva'] <= rva < s['rva'] + s['vsize']:
            return s['name']
    return None

# 按目标槽分组
by_slot = {}
for c, s in calls:
    nm = sec_of(s)
    if nm in ('.data', '.idata', '.tls'):
        by_slot.setdefault(s, []).append(c)
print(f'[+] .data 目标槽 = {len(by_slot)}')
out = {}
for s, cs in sorted(by_slot.items()):
    val = q(BASE + s)
    val_rva = val - BASE if BASE <= val < BASE + 0x8b34000 else 0
    out[hex(s)] = {'callers': [hex(c) for c in cs], 'val_rva': hex(val_rva) if val_rva else hex(val)}
    print(f"  slot {s:#x} callers={len(cs)} val_rva={val_rva:#x} sites={[hex(c) for c in cs[:6]]}")
json.dump(out, open(r'D:\tdsh\wow\tools\ff15_slots.json', 'w'), indent=1)
print('saved ff15_slots.json')
