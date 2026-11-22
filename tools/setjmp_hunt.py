import ctypes, ctypes.wintypes as wt, struct
import numpy as np
from capstone import *

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 29112)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

# ---- get msvcrt base via ctypes module enumeration (proven method) ----
psapi0 = ctypes.WinDLL("psapi")
LPMI0 = ctypes.Structure
class MBI0(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]

# enumerate modules via EnumProcessModulesEx + GetModuleFileNameExW
psapi0.EnumProcessModulesEx.restype = wt.BOOL
psapi0.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi0.GetModuleFileNameExW.restype = wt.DWORD
psapi0.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]
needed = wt.DWORD(0)
psapi0.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), 0x03)
cnt = needed.value // ctypes.sizeof(ctypes.c_void_p)
arr = (ctypes.c_void_p * max(cnt, 1))()
psapi0.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), 0x03)
nb = ctypes.create_unicode_buffer(512)
msvcrt_base = None
wow_base = None
for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
    psapi0.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512)
    nbl = nb.value.lower()
    if nbl.endswith("msvcrt.dll"):
        msvcrt_base = arr[i]
    if nbl.endswith("wow.exe"):
        wow_base = arr[i]
print(f"msvcrt: {msvcrt_base if msvcrt_base is None else hex(msvcrt_base)}  wow: {wow_base if wow_base is None else hex(wow_base)}")

# find _setjmp3 export in msvcrt
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
hmod_msvcrt = k32.LoadLibraryW("msvcrt.dll")
sj = None
for nm in (b"_setjmp3", b"_setjmp", b"_setjmpex", b"__setjmp3", b"_setjmp$ASM"):
    sj = k32.GetProcAddress(ctypes.c_void_p(hmod_msvcrt), nm)
    if sj:
        print(f"found export {nm.decode()}")
        break
print(f"_setjmp fn in our msvcrt: {sj:#x}")
# offset within msvcrt
import ctypes.wintypes as wtt
psapi = ctypes.WinDLL("psapi")
class LPMI(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wt.DWORD), ("EntryPoint", ctypes.c_void_p)]
mi = LPMI()
psapi.GetModuleInformation.restype = wt.BOOL
psapi.GetModuleInformation.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(LPMI), wt.DWORD]
psapi.GetModuleInformation(ctypes.c_void_p(int(ctypes.windll.kernel32.GetCurrentProcess())), ctypes.c_void_p(hmod_msvcrt), ctypes.byref(mi), ctypes.sizeof(mi))
sj_off = sj - mi.lpBaseOfDll
print(f"_setjmp3 offset in msvcrt: {sj_off:#x}")
target_setjmp = msvcrt_base + sj_off
print(f"_setjmp3 in game msvcrt: {target_setjmp:#x}")

# ---- scan Wow.exe .text for indirect calls through IAT slots containing target_setjmp ----
# IAT is in .rdata; find all qwords == target_setjmp in .rdata
rdata = rd(BASE + 0x42be000, 0x19f8c9e)
iat_slots = []
i = 0
while True:
    i = rdata.find(struct.pack("<Q", target_setjmp), i)
    if i < 0:
        break
    iat_slots.append(0x42be000 + i)
    i += 1
print(f"IAT slots with _setjmp3: {[hex(x) for x in iat_slots]}")

# scan .text for FF 15 (call [rip+disp]) referencing those slots
text = rd(BASE + 0x1000, 0x42bcf0c)
TV = BASE + 0x1000
callers = []
u8 = np.frombuffer(text, dtype=np.uint8)
for slot in iat_slots:
    # FF 15 disp32: rip = pos+6; slot_va = TV+pos+6+disp
    needed = {}
    # brute force: for each pos with FF 15, compute
    for pos in np.nonzero((u8 == 0xFF) & (np.roll(u8, -1) == 0x15))[0]:
        pos = int(pos)
        if pos + 6 > len(text):
            continue
        disp = struct.unpack_from("<i", text, pos + 2)[0]
        if TV + pos + 6 + disp == BASE + slot:
            callers.append(TV + pos - BASE)
print(f"callers of _setjmp3: {[hex(c) for c in callers]}")

# disassemble those functions
md = Cs(CS_ARCH_X86, CS_MODE_64)
for c in callers[:3]:
    print(f"\n===== function calling _setjmp3, context rva {c:#x} =====")
    code = rd(BASE + c - 0x60, 0xC0)
    n = 0
    for ins in md.disasm(code, BASE + c - 0x60):
        note = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            note = f"   -> rva {int(ins.op_str,16)-BASE:#x}"
        if "rip" in ins.op_str and ins.mnemonic == "call":
            note = "   <<< indirect call (IAT)"
        print(f"{ins.address-BASE:#x}  {ins.mnemonic:7s} {ins.op_str}{note}")
        n += 1
        if n > 30:
            break
