# -*- coding: utf-8 -*-
# B2 live step: wait for the real game (WS>1.5GB), then sweep RAM for pointers
# to the "Usage: CastSpellByID(spellID[, target])" string (rva 0x57ce778).
# Pointer entry -> adjacent func ptr -> CastSpellByID_C (decrypted .text in RAM).
import ctypes, ctypes.wintypes as wt, struct, json, time, sys, os

k32 = ctypes.WinDLL("kernel32")
psapi = ctypes.WinDLL("psapi")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("RegionSize", ctypes.c_size_t),
                ("State", wt.DWORD), ("Protect", wt.DWORD), ("Type", wt.DWORD)]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualQueryEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
psapi.GetModuleInformation.restype = wt.BOOL

class MODINFO(ctypes.Structure):
    _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", wt.DWORD), ("EntryPoint", ctypes.c_void_p)]

def find_game():
    """return (pid, base, handle) of biggest Wow.exe or None"""
    import subprocess
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True).stdout
    if not out.strip():
        return None
    procs = json.loads(out)
    if isinstance(procs, dict):
        procs = [procs]
    procs = [p for p in procs if p['WorkingSet64'] > 1_500_000_000]
    if not procs:
        return None
    p = max(procs, key=lambda x: x['WorkingSet64'])
    pid = p['Id']
    h = k32.OpenProcess(0x0410, False, pid)  # VM_READ|QUERY_INFORMATION
    if not h:
        return None
    hmod = wt.HMODULE()
    need = wt.DWORD(0)
    if not psapi.EnumProcessModules(ctypes.c_void_p(h), ctypes.byref(hmod), ctypes.sizeof(hmod), ctypes.byref(need)):
        k32.CloseHandle(ctypes.c_void_p(h)); return None
    return pid, hmod.value, h

def rd(h, va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

USAGE_RVA = 0x57ce778
CTRL_RVA  = 0x57ce550  # Usage: CastSpellByName
TEXT_LO, TEXT_HI = 0x1000, 0x44d7000

print('[*] waiting for real game process (WS>1.5GB)...', flush=True)
g = None
for i in range(720):  # up to ~60 min
    g = find_game()
    if g:
        break
    time.sleep(5)
if not g:
    print('[!] timeout: game never appeared'); sys.exit(2)

pid, BASE, h = g
print(f'[+] game pid={pid} base={BASE:#x}', flush=True)

# verify usage string present
s = rd(h, BASE + USAGE_RVA, 48)
print('[*] usage string @base+rva:', s[:48], flush=True)
if b'CastSpellByID' not in s:
    print('[!] anchor mismatch, abort'); sys.exit(3)

needles = {struct.pack('<Q', BASE + USAGE_RVA): 'usage_castspellbyid',
           struct.pack('<Q', BASE + CTRL_RVA): 'usage_castspellbyname'}
text_lo, text_hi = BASE + TEXT_LO, BASE + TEXT_HI

regions = []
addr = 0
mbi = MBI()
while addr < 0x7FFFFFF0000:
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or addr
    if mbi.State == 0x1000 and (mbi.Protect & 0xFF) in (0x02, 0x04, 0x08, 0x20, 0x40):
        regions.append((base, mbi.RegionSize))
    addr = base + max(mbi.RegionSize, 0x1000)
print(f'[*] sweeping {len(regions)} regions...', flush=True)

hits = []
t0 = time.time()
CHUNK = 16 * 1024 * 1024
for base, size in regions:
    off = 0
    while off < size:
        n = min(CHUNK, size - off)
        data = rd(h, base + off, n)
        if not data:
            off += n; continue
        for nd, tag in needles.items():
            i = 0
            while True:
                i = data.find(nd, i)
                if i < 0: break
                hits.append((base + off + i, tag))
                i += 1
        off += n
print(f'[+] sweep done in {time.time()-t0:.1f}s, {len(hits)} pointer hits', flush=True)

result = []
for a, tag in hits:
    ctx = rd(h, a - 0x40, 0xC0)
    entry = {'addr': hex(a), 'tag': tag}
    if len(ctx) == 0xC0:
        words = struct.unpack('<24Q', ctx)
        fps = [w for w in words if text_lo <= w <= text_hi]
        entry['nearby_text_ptrs'] = [hex(w) for w in fps]
        entry['layout'] = [hex(w) for w in words]
    result.append(entry)
    print(json.dumps(entry), flush=True)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'b2_ptr_hits.json')
json.dump({'pid': pid, 'base': hex(BASE), 'hits': result}, open(out, 'w'), indent=1)
print('[+] saved', out, flush=True)
