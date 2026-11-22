import ctypes, ctypes.wintypes as wt, struct, subprocess
import numpy as np
from capstone import *

BASE = 0x7ff7c5a80000
pid = int(subprocess.run(["powershell", "-NoProfile", "-Command",
    "(Get-Process -Name Wow | Sort-Object StartTime -Descending | Select-Object -First 1).Id"],
    capture_output=True, text=True).stdout.strip())
k32 = ctypes.WinDLL("kernel32")
h = k32.OpenProcess(0x0410, False, pid)
print("pid:", pid)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

md = Cs(CS_ARCH_X86, CS_MODE_64)

# 1. dispatch head
print("===== command dispatcher 0x63436b0 head =====")
code = rd(BASE + 0x63436b0, 0x100)
n = 0
for ins in md.disasm(code, BASE + 0x63436b0):
    note = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
    if ins.mnemonic == "jmp" and ins.op_str.startswith("0x"):
        note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
    print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
    n += 1
    if n > 40:
        print("  ...")
        break

# 2. find slash-command table via "run" near other known commands
rdata = rd(BASE + 0x42be000, 0x19f8c9e)
# WoW slash commands cluster: reload, dump, run, cast, whisper...
# search for the distinctive pair "reload" close to "run"
for pat, nm in [(b"\x00run\x00", "run"), (b"\x00dump\x00", "dump"), (b"\x00reload\x00", "reload")]:
    i = 0
    cnt = 0
    while True:
        i = rdata.find(pat, i)
        if i < 0:
            break
        a = 0x42be000 + i + 1
        # context: check if other slash commands within 0x200
        ctx = rdata[max(0, i - 0x100):i + 0x100]
        has_reload = b"reload" in ctx
        has_dump = b"dump" in ctx
        if (has_reload or has_dump) and nm == "run":
            print(f"\n*** {nm} @rva {a:#x} (slash-command cluster!)")
            c2 = rdata[max(0, i - 0x80):i + 0x120]
            pretty = "".join(chr(c) if 32 <= c < 127 else ("|" if c == 0 else ".") for c in c2)
            print(f"   ctx: {pretty[:280]}")
            cnt += 1
            if cnt >= 3:
                break
        i += 1
