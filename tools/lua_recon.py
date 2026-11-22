import struct, re, sys
from capstone import *

PATH = r"D:\World of Warcraft\_forever_\Wow.exe"
data = open(PATH, "rb").read()

e = struct.unpack_from("<I", data, 0x3C)[0]
machine, nsec = struct.unpack_from("<HH", data, e+4)
opt = e + 24
magic = struct.unpack_from("<H", data, opt)[0]
pe32p = magic == 0x20B
imgbase = struct.unpack_from("<Q", data, opt+24)[0]
optsize = struct.unpack_from("<H", data, e+20)[0]
sec_off = opt + optsize
secs = []
for i in range(nsec):
    o = sec_off + i*40
    name = data[o:o+8].rstrip(b"\0").decode(errors="replace")
    vsz, va, rsz, ra = struct.unpack_from("<IIII", data, o+8)
    secs.append((name, va, vsz, ra, rsz))
    print(f"sec {name:8s} va={va:#x} vsz={vsz:#x} raw={ra:#x} rsz={rsz:#x}")
print(f"machine={machine:#x} imagebase={imgbase:#x}")

def rva2off(rva):
    for name, va, vsz, ra, rsz in secs:
        if va <= rva < va + max(vsz, rsz, 1):
            return ra + (rva - va)
    return None
def off2rva(off):
    for name, va, vsz, ra, rsz in secs:
        if ra <= off < ra + max(rsz, 1):
            return va + (off - ra)
    return None

# 1) locate key strings
targets = {}
for pat, label in [
    (b"PANIC: unprotected error in call to Lua API", "lua_panic"),
    (b"\x00Lua 5.1\x00", "lua_version"),
    (b"FrameXML", "framexml"),
    (b"FORBIDDEN", "forbidden"),
    (b"lua_State", "lua_state_name"),
]:
    i = 0
    while True:
        i = data.find(pat, i)
        if i < 0: break
        va = imgbase + off2rva(i)
        targets.setdefault(label, []).append(va)
        i += 1
for k, v in targets.items():
    print(f"{k}: {[hex(x) for x in v]}")

# 2) find RIP-relative references (lea reg, [rip+disp]) to those VAs
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = False

def find_xrefs(va_targets, scan_ranges):
    """scan code sections for rip-relative lea/mov referencing va_targets"""
    tset = set(va_targets)
    found = []
    for name, va, vsz, ra, rsz in secs:
        if "text" not in name.lower() and "CODE" not in name.upper():
            if name not in (".text",):
                continue
        code = data[ra:ra+rsz]
        # search for disp32 candidates: for each position, rip = base+va+i+7 (lea r64, [rip+disp] = 48 8d 0d xx xx xx xx)
        j = 0
        L = len(code)
        while j < L - 7:
            # lea r, [rip+d]: 48 8D /r  or 4C 8D /r
            if code[j] in (0x48, 0x4C) and code[j+1] == 0x8D and (code[j+2] & 0xC7) == 0x05:
                disp = struct.unpack_from("<i", code, j+3)[0]
                rip = imgbase + va + j + 7
                target = rip + disp
                if target in tset:
                    found.append((imgbase + va + j, target))
            j += 1
    return found

flat = [x for v in targets.values() for x in v]
xrefs = find_xrefs(flat, None)
print(f"\nrip-relative xrefs found: {len(xrefs)}")
for src, dst in xrefs[:40]:
    lbl = next((k for k, v in targets.items() if dst in v), hex(dst))
    print(f"  code {src:#x} -> {lbl} ({dst:#x})")
