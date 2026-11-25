# -*- coding: utf-8 -*-
# frame_walk.py - 走主表找 BuffFrame/TargetFrame 等 frame 表 -> aura 数据子表
import ctypes, struct, sys, json

PID = int(sys.argv[1]); BASE = int(sys.argv[2], 16); ENV = int(sys.argv[3], 16)
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return b""
    return buf.raw[:got.value]

def q(va, off=0):
    d = rd(va + off, 8)
    return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

def b1(va):
    d = rd(va, 1)
    return d[0] if d else None

def tstr(ptr):
    if not ptr or not (0x100000000 < ptr < 0x800000000000): return None
    d = rd(ptr + 0x20, 96)
    return d.split(b'\x00')[0].decode('utf-8', 'replace') if d else None

WANT = ('BuffFrame', 'DebuffFrame', 'TargetFrameBuffFrame', 'PlayerFrame',
        'TargetFrame', 'AuraFrame', 'CooldownViewer', 'BuffFrameMixin')

node = q(ENV, 0x28)
frames = {}
for i in range(1 << 21):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not kptr or not (0x100000000 < kptr < 0x800000000000): continue
    ktt = b1(kptr + 0x10)
    if ktt != 4: continue
    nm = tstr(kptr)
    if nm in WANT:
        v = q(nk, 0); vt = b1(nk + 8)
        frames[nm] = (vt, v)
        print(f"{nm}: tt={vt} val={v:#x}")

def walk(tbl, depth, prefix, out):
    if depth > 3 or not (0x100000000 < tbl < 0x800000000000): return
    if b1(tbl + 0x10) != 5: return
    node2 = q(tbl, 0x28)
    if not node2: return
    for i in range(1 << 15):
        nk = node2 + i * 48
        kptr = q(nk, 24)
        if not kptr or not (0x100000000 < kptr < 0x800000000000): continue
        ktt = b1(kptr + 0x10)
        nm = None
        if ktt in (4, 20):
            nm = tstr(kptr)
        elif ktt == 3:
            continue
        else:
            continue
        if not nm: continue
        v = q(nk, 0); vt = b1(nk + 8)
        key = f"{prefix}{nm}"
        if vt == 6:
            cf = q(v, 0x30)
            out[key] = {"tt": 6, "cf": hex(cf) if cf else None}
        elif vt == 5 and depth < 2:
            out[key] = {"tt": 5, "tbl": hex(v)}
            walk(v, depth + 1, key + ".", out)
        elif vt == 3:
            out[key] = {"tt": 3, "num": struct.unpack('<d', struct.pack('<Q', v))[0]}

allout = {}
for nm, (vt, v) in frames.items():
    if vt == 5:
        print(f"--- walking {nm} ---")
        walk(v, 0, nm + ".", allout)
# 找 aura 相关输出
for k, d in allout.items():
    kl = k.lower()
    if 'aura' in kl or 'buff' in kl or 'debuff' in kl:
        print(f"{k}: {d}")
json.dump(allout, open(r"D:\tdsh\wow\tools\frame_walk_out.json", "w"), ensure_ascii=False, indent=1)
print(f"saved frame_walk_out.json ({len(allout)} entries)")
