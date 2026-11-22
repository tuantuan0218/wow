"""semantic_scan.py - locate index2adr in pid 6008 by instruction-pattern (polymorphism-proof)
Pattern (from confirmed 28220-era disassembly):
  sub rsp, 0x28 / test edx,edx / jle / movsxd rax,edx / lea rdx,[rax+rax*2] /
  mov rax,[rcx+0x30] / lea rcx,[rip+X] / lea rax,[rax+rdx*8] / add rax,-0x18 /
  cmp rax,[r8+0x28] / cmovae rax,rcx / add rsp,0x28 / ret
Match on: mnemonic sequence + key operand shapes (not exact bytes).
Also hunt lua_tolstring pattern (proximity to index2adr).
"""
import ctypes, ctypes.wintypes as wt, struct, time, json, sys
from capstone import *

BASE = 0x7ff7c5a80000
PID = 6008
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

TEXT_VA = BASE + 0x1000
TEXT_SZ = 0x42bcf0c
print(f"reading .text {TEXT_SZ//1048576}MB...")
text = rd(TEXT_VA, TEXT_SZ)
print(f"read ok: {len(text)//1048576}MB")

md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

# index2adr semantic pattern: mnemonic sequence (registers may vary)
# key invariants: [reg+0x30] read (base), [reg+0x28] cmp (top), -0x18 add, *3*8 mult chain, cmovae
# We scan for the byte pattern of "add rax, -0x18" followed shortly by "cmp rax,[r8+0x28]"
# Actually polymorphism may change registers; match on: "add r64, -0x18" near "cmovae r64, r64"
# Simplest robust approach: find all "cmovae" instructions; index2adr has exactly one, small func, sub rsp,0x28
print("scanning for cmovae-based small functions (index2adr shape)...")
# find cmovae occurrences (0F 44-4F /r)
import re
cmovae_pat = re.compile(rb"\x0f[\x40-\x4f]")  # 0F 40-4F = cmovcc family
hits = []
for m in cmovae_pat.finditer(text):
    pos = m.start()
    # check context: preceding 0x60 bytes should contain "sub rsp, 0x28" (48 83 EC 28) and "add rax,-0x18" (48 83 E8 18 or 48 83 C8/E8)
    ctx = text[max(0, pos - 0x60):pos + 0x10]
    if b"\x48\x83\xec\x28" in ctx or b"\x48\x83\xc8" in ctx or b"\x48\x83\xe8" in ctx:
        # check for lea rdx,[rax+rax*2] (48 8D 14 00 or with scale) — "48 8d 14" is lea rdx,[rax*1] variants; use: 48 8d 14 c5? no. Look for add rax,-0x18: 48 83 e8 18 or 48 83 c0 e8(neg)
        if b"\x48\x83\xe8\x18" in ctx or b"\x48\x83\xc0\xe8" in ctx:
            hits.append(pos)
print(f"cmovae+shape candidates: {len(hits)}")
for pos in hits[:10]:
    print(f"  off {pos:#x} va {TEXT_VA + pos:#x}")

# for each candidate, disassemble and verify full semantic match
md.detail = False
results = []
for pos in hits[:20]:
    code = text[max(0, pos - 0x80):pos + 0x80]
    ins_list = list(md.disasm(code, TEXT_VA + max(0, pos - 0x80)))
    # find function start pattern: sub rsp, 0x28
    for i, ins in enumerate(ins_list):
        if ins.mnemonic == "sub" and ins.op_str == "rsp, 0x28":
            # disassemble from here
            seq = []
            for j in ins_list[i:]:
                seq.append((j.mnemonic, j.op_str))
                if j.mnemonic == "ret":
                    break
            mn = [s[0] for s in seq]
            # index2adr shape: sub rsp,0x28 / (mov/test edx) / jle|jg / movsxd / lea scale / [x+0x30] / lea rip / lea scale / add -0x18 / cmp [y+0x28] / cmovae / add rsp / ret
            has_movsxd = any(m == "movsxd" for m, _ in seq)
            has_scale = any("r" in o and ("*2]" in o or "*3]" in o or "+ r*" in o) for m, o in seq if m == "lea")
            has_cmovae = any(m == "cmovae" for m, _ in seq)
            reads_0x30 = any("+ 0x30]" in o for m, o in seq if "[" in o)
            cmps_0x28 = any("+ 0x28]" in o for m, o in seq if m == "cmp" or m == "cmovae")
            if has_movsxd and has_cmovae and reads_0x30 and len(seq) < 25:
                va = ins.address
                results.append(va)
                print(f"\n*** index2adr CANDIDATE @ {va:#x} (rva {va - BASE:#x})")
                for m, o in seq:
                    print(f"    {m:7s} {o}")
                break
    if results:
        break

print(f"\ntotal confirmed: {len(results)}")
if results:
    new_base_delta = results[0] - (BASE + 0x40a6b10)
    print(f"delta from old rva: {new_base_delta:#x}")
    json.dump({"index2adr_new": hex(results[0]), "delta": hex(new_base_delta)},
              open(r"D:\tdsh\wow\tools\semantic_found.json", "w"), indent=1)
    print("saved semantic_found.json")
