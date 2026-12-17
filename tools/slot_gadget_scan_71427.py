# -*- coding: utf-8 -*-
"""slot_gadget_scan_71427.py — 71427 的 slot1/gadget 锚点派生

方法（71139 先例同构）：
 1) 活体读 .text，扫全部 FF25 (jmp [rip-rel]) thunk → 目标槽 ∈ .data 的配对
 2) 读每个槽的活值 → 槽值 ∈ .text 的 = 桩函数候选
 3) 桩函数分类（ret0 空桩 / 短函数 / 真函数）
 4) 冷槽校验（5s 两次读槽值不变 = 冷，flash_tap 写入不会被游戏回写）
输出：tools/slot_gadget_71427.json
"""
import ctypes, struct, sys, time, json, os
from ctypes import wintypes
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 18324
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slot_gadget_71427.json")

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x041A, False, PID)
assert h, f"OpenProcess fail err={k32.GetLastError()}"

psapi = ctypes.WinDLL('psapi')

class MODULEINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32), ("EntryPoint", ctypes.c_void_p)]
mods = (ctypes.c_void_p * 2048)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(ctypes.c_void_p(h), mods, ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MODULEINFO()
psapi.GetModuleInformation.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MODULEINFO), ctypes.c_size_t]
psapi.GetModuleInformation(ctypes.c_void_p(h), ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
print(f"pid={PID} BASE={BASE:#x}", flush=True)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return None

def q(va):
    d = rd(va, 8)
    return struct.unpack('<Q', d)[0] if d and len(d) == 8 else 0

# ---- 节范围（活体 PE 解析，71427 已知值兜底）----
e = struct.unpack('<I', rd(BASE + 0x3C, 4))[0]
pe = rd(BASE + e, 0x400)
nsec = struct.unpack_from('<H', pe, 6)[0]
opt_size = struct.unpack_from('<H', pe, 20)[0]
secs = {}
for i in range(nsec):
    off = 24 + opt_size + i * 40
    name = pe[off:off+8].rstrip(b'\0').decode('ascii', 'replace')
    vs, va = struct.unpack_from('<II', pe, off + 8)
    secs[name] = (va, vs)
TEXT_LO, TEXT_SZ = secs['.text']
TEXT_HI = TEXT_LO + TEXT_SZ
DATA_LO, DATA_SZ = secs['.data']
DATA_HI = DATA_LO + DATA_SZ
print(f".text {TEXT_LO:#x}..{TEXT_HI:#x} | .data {DATA_LO:#x}..{DATA_HI:#x}", flush=True)

# ---- 1) 读 .text + .data ----
t0 = time.time()
text = rd(BASE + TEXT_LO, TEXT_SZ)
data = rd(BASE + DATA_LO, DATA_SZ)
assert text and data, "text/data 读失败"
print(f"读完 .text {len(text)/2**20:.0f}MB + .data {len(data)/2**20:.0f}MB，{time.time()-t0:.0f}s", flush=True)

# ---- 2) 扫 FF25 thunk → .data 槽 ----
t0 = time.time()
pairs = {}   # slot_rva -> [thunk_rva, ...]
n = len(text)
arr = np.frombuffer(text, dtype=np.uint8)
# FF 25 的 disp32 是相对「指令末尾」= 当前偏移+6
mask = (arr[:-6] == 0xFF) & (arr[1:-5] == 0x25)
idx = np.nonzero(mask)[0]
print(f"FF25 指令数: {len(idx)}，过滤目标∈.data…", flush=True)
for i in idx:
    i = int(i)
    disp = struct.unpack_from('<i', text, i + 2)[0]
    tgt = TEXT_LO + i + 6 + disp
    if DATA_LO <= tgt < DATA_HI:
        pairs.setdefault(tgt, []).append(TEXT_LO + i)
print(f"FF25→.data 配对: {len(pairs)} 个槽", flush=True)

# ---- 3) 槽值 ∈ .text 的桩函数候选 ----
darr = np.frombuffer(data[:len(data)//8*8], dtype=np.uint64)
stubs = {}
for slot_rva, thunks in pairs.items():
    off = slot_rva - DATA_LO
    if off + 8 > len(darr):
        continue
    val = int(darr[off // 8])
    if TEXT_LO <= val < TEXT_HI:
        stub_rva = val - BASE
        stub_bytes = text[stub_rva - TEXT_LO: stub_rva - TEXT_LO + 16]
        # 桩分类
        if stub_bytes[:1] == b'\xC3':
            kind = 'ret0'
        elif stub_bytes[:3] == b'\x33\xC0\xC3' or stub_bytes[:3] == b'\x31\xC0\xC3':
            kind = 'xor-eax-ret'
        elif stub_bytes[:1] == b'\xC2':
            kind = 'retN'
        else:
            kind = 'func'
        stubs[slot_rva] = {"thunks": [hex(t) for t in thunks[:4]],
                           "thunk_count": len(thunks),
                           "stub_rva": hex(stub_rva), "stub_kind": kind,
                           "stub_bytes": stub_bytes[:8].hex()}
print(f"槽值∈.text 的桩候选: {len(stubs)}", flush=True)
by_kind = {}
for s in stubs.values():
    by_kind[s['stub_kind']] = by_kind.get(s['stub_kind'], 0) + 1
print("桩分类:", by_kind, flush=True)

# ---- 4) 冷槽校验（5s 两次读不变）----
time.sleep(5.0)
cold = {}
for slot_rva, info in stubs.items():
    off = slot_rva - DATA_LO
    raw = rd(BASE + slot_rva, 8)
    if raw and len(raw) == 8:
        val = struct.unpack('<Q', raw)[0]
        if val - BASE == int(info['stub_rva'], 16):
            cold[slot_rva] = info
print(f"冷槽（5s 稳定）: {len(cold)}", flush=True)

# ---- 5) 报告：优先 ret0/短桩 + thunk 群（≥2 thunks）----
ranked = sorted(cold.items(), key=lambda kv: (-kv[1]['thunk_count'],
                                              0 if kv[1]['stub_kind'] in ('ret0', 'xor-eax-ret', 'retN') else 1))
out = {"pid": PID, "base": hex(BASE), "ff25_pairs": len(pairs),
       "stub_candidates": len(stubs), "cold_slots": len(cold),
       "ranked": [{"slot_rva": hex(k), **v} for k, v in ranked[:40]]}
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print(f"WROTE {OUT}")
print("== TOP 10 ==")
for r in out['ranked'][:10]:
    print(json.dumps(r, ensure_ascii=False)[:200])
