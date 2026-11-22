import ctypes, ctypes.wintypes as wt, struct, subprocess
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

def read_str(va, maxlen=64):
    d = rd(va, maxlen)
    if not d:
        return None
    z = d.find(b"\x00")
    if z < 0:
        return None
    s = d[:z]
    if all(32 <= c < 127 for c in s) and len(s) > 0:
        return s.decode()
    return None

# global list head: instruction at rva 0x8c36fb: lea r13, [rip + 0x574ebae]
# rip = 0x8c36fb + 7 = 0x8c3702; target = 0x8c3702 + 0x574ebae = 0x6018250
GLOBAL_HEAD_RVA = 0x8c3702 + 0x574ebae
print(f"global head @ rva {GLOBAL_HEAD_RVA:#x}")
gv = struct.unpack("<Q", rd(BASE + GLOBAL_HEAD_RVA, 8))[0]
print(f"list head pointer value: {gv:#x}")
if not (0x1000000 < gv < 0x7FFFFFFFFFFF):
    print("head not a valid pointer")
    raise SystemExit

# walk list, dump node structure, look for name strings
node = gv
visited = set()
nodes = []
while node and node not in visited and len(nodes) < 200:
    visited.add(node)
    d = rd(node, 0x60)
    if len(d) < 0x60:
        break
    vals = struct.unpack_from("<12Q", d, 0)
    nodes.append((node, vals))
    # try each qword as pointer to ascii string
    name = None
    name_off = None
    for j in range(12):
        s = read_str(vals[j], 32)
        if s and 1 <= len(s) <= 24 and s.replace("_", "").replace("-", "").isalnum():
            name = s
            name_off = j * 8
            break
    nxt = vals[0]  # guess: next @0
    print(f"node {node:#x}: name={name} name@+{name_off:#x} next={nxt:#x}" if name else f"node {node:#x}: (no name) next={nxt:#x}")
    if not (0x1000000 < nxt < 0x7FFFFFFFFFFF):
        break
    node = nxt

print(f"\ntotal nodes walked: {len(nodes)}")
# dump first node structure fully
if nodes:
    node, vals = nodes[0]
    print(f"\nfirst node {node:#x} fields:")
    for j in range(12):
        v = vals[j]
        s = read_str(v, 48)
        ann = f'  "{s}"' if s else ""
        print(f"  +{j*8:#04x}: {v:#018x}{ann}")
