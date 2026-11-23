# -*- coding: utf-8 -*-
# movcall_scan.py — 扫「mov reg,[rip+disp32] … call/jmp reg」形态的 .data 间接调用
# 用法：python movcall_scan.py <pid>
import ctypes, struct, sys, json
import numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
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

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

hdr = rd(BASE, 0x1000)
pe = struct.unpack_from('<I', hdr, 0x3C)[0]
nsec = struct.unpack_from('<H', hdr, pe + 6)[0]
opt = pe + 24
sec_off = opt + struct.unpack_from('<H', hdr, pe + 20)[0]
secs = []
for i in range(nsec):
    o = sec_off + i * 40
    name = hdr[o:o + 8].rstrip(b'\0').decode(errors='replace')
    vs, va = struct.unpack_from('<II', hdr, o + 8)
    chars = struct.unpack_from('<I', hdr, o + 36)[0]
    secs.append({'name': name, 'rva': va, 'vsize': vs, 'write': bool(chars & 0x80000000)})

def sec_of(rva):
    for s in secs:
        if s['rva'] <= rva < s['rva'] + s['vsize']:
            return s['name']
    return None

lo, hi = 0x1000, 0x44d72ec
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

CH = 8 * 1024 * 1024
hits = []   # (call_site_rva, reg, slot_rva)
off = lo
prev_tail = b''
while off < hi:
    n = min(CH, hi - off)
    chunk = rd(BASE + off, n)
    if not chunk:
        off += n; continue
    # 每个位置：找 mov r64,[rip+disp32]（48 8b xx / 4c 8b xx）
    limit = len(chunk) - 7
    i = 0
    code = chunk
    # 用 capstone 快扫这块：只取 mov reg,[rip+d] 指令
    for ins in md.disasm(code, off):
        if ins.mnemonic != 'mov':
            continue
        op = ins.op_str
        # mov rax, qword ptr [rip + 0x...]
        if 'qword ptr [rip' not in op:
            continue
        # 找到 mov reg,[rip+d]：解析 disp
        try:
            disp_str = op.split('rip + ')[1].rstrip(']')
            disp = int(disp_str, 16) if disp_str.startswith('0x') else int(disp_str)
        except Exception:
            continue
        slot_rva = ins.address + ins.size + disp
        sec = sec_of(slot_rva)
        if sec not in ('.data', '.idata', '.tls'):
            continue
        reg = op.split(',')[0].strip()
        # 在其后 40 字节内找 call/jmp reg
        sub = rd(BASE + ins.address + ins.size, 40)
        for ins2 in md.disasm(sub, ins.address + ins.size):
            if ins2.mnemonic in ('call', 'jmp') and ins2.op_str == reg:
                hits.append((ins2.address, reg, slot_rva, ins.address))
                break
            if ins2.mnemonic in ('ret', 'int3') or ins2.address > ins.address + 40:
                break
    off += CH
print(f'mov reg,[rip] + call/jmp reg 的 .data 间接调用 = {len(hits)}')
out = {}
for cs_, reg, slot, mv in hits:
    key = hex(slot)
    out.setdefault(key, []).append({'call_site': hex(cs_), 'reg': reg, 'mov_site': hex(mv)})
for slot, lst in sorted(out.items()):
    s = int(slot, 16)
    val = rd(BASE + s, 8)
    v = struct.unpack('<Q', val)[0] if len(val) == 8 else 0
    vrva = v - BASE if BASE <= v < BASE + 0x8b34000 else 0
    print(f'slot {slot} val_rva={vrva:#x} sites={[x["call_site"] for x in lst[:6]]}')
json.dump(out, open(r'D:\tdsh\wow\tools\movcall_slots.json', 'w'), indent=1)
print('saved movcall_slots.json')
