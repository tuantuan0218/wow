# -*- coding: utf-8 -*-
# gadget_hunt.py <pid> — 在活体 .text 里找间接跳转/调用 → .data（可写）的 gadget
# 目标形态（c.f 指向 gadget，VM 校验过 → 控制流转 HookFn）：
#   FF 25 disp32   jmp  qword [rip+disp]   目标 rva ∈ .data  ← 最优（尾跳，不回头）
#   FF 15 disp32   call qword [rip+disp]   目标 rva ∈ .data  ← 次选（返回到 gadget 后续，需看后续指令）
#   48 8B 05 disp32 + FF D0/FF E0          mov rax,[rip+d]; call/jmp rax ← 变体
import ctypes, struct, sys, json
import numpy as np

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 32116
BASE = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x7ff6e6000000
TEXT_LO, TEXT_HI = 0x1000, 0x44d7000
DATA_LO, DATA_HI = 0x5f38000, 0x87a1000   # .data va..va+vsize(取整到下一页)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID)
assert h

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''

def scan(pattern_re, label, hits):
    for m in pattern_re:
        pass

jmp_hits, call_hits = [], []
CH = 4 * 1024 * 1024
t0 = __import__('time').time()
for off in range(TEXT_LO, TEXT_HI, CH):
    blk = rd(BASE + off, min(CH, TEXT_HI - off))
    if not blk:
        continue
    arr = np.frombuffer(blk, dtype=np.uint8)
    # FF 25 / FF 15（rip 相对间接跳/调）
    for opc, out in ((0x25, jmp_hits), (0x15, call_hits)):
        idx = np.nonzero((arr[:-6] == 0xFF) & (arr[1:-5] == opc))[0]
        for i in idx:
            disp = struct.unpack_from('<i', blk, int(i) + 2)[0]
            tgt_rva = off + int(i) + 6 + disp
            if DATA_LO <= tgt_rva < DATA_HI:
                out.append((off + int(i), tgt_rva))
    # mov rax,[rip+d] (48 8B 05) —— 与 FF D0(近调用rax)/FF E0(jmp rax) 距离 <8 字节
    idx = np.nonzero((arr[:-8] == 0x48) & (arr[1:-7] == 0x8B) & (arr[2:-6] == 0x05))[0]
    for i in idx:
        disp = struct.unpack_from('<i', blk, int(i) + 3)[0]
        tgt_rva = off + int(i) + 7 + disp
        if DATA_LO <= tgt_rva < DATA_HI:
            nxt = blk[int(i) + 7:int(i) + 9]
            if nxt in (b'\xff\xd0', b'\xff\xe0'):
                jmp_hits.append((off + int(i), tgt_rva, 'mov+call/jmp'))
print(f'scan done {__import__("time").time()-t0:.0f}s: jmp-like={len(jmp_hits)} call-like={len(call_hits)}')

# 汇总：按目标槽分组
from collections import defaultdict
slots = defaultdict(list)
for a, t, *extra in jmp_hits:
    slots[t].append((hex(a), *extra))
for a, t, *extra in call_hits:
    slots[t].append((hex(a), 'call'))
print(f'独立目标槽: {len(slots)}')
for t, sites in sorted(slots.items()):
    print(f'  slot rva {t:#x}: {sites[:4]}')
json.dump({'jmp': [[hex(a), hex(t)] + list(e) for a, t, *e in jmp_hits],
           'call': [[hex(a), hex(t)] + list(e) for a, t, *e in call_hits]},
          open(r'D:\tdsh\wow\tools\gadget_hits.json', 'w'), indent=1)
print('saved gadget_hits.json')
