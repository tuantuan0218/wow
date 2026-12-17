import ctypes, ctypes.wintypes as wt, struct, json

BASE = 0x7ff778000000
k32 = ctypes.WinDLL("kernel32")
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, 28220)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

cands = json.load(open(r"D:\tdsh\wow\tools\lstate_found.json"))
print(f"verifying {len(cands)} candidates with CallInfo cross-check")

final = []
for c in cands:
    X = int(c["X"], 16)
    G = int(c["G"], 16)
    st = rd(X, 0x100)
    if len(st) < 0x50:
        continue
    if st[8] != 8:  # tt == LUA_TTHREAD
        continue
    top, base, lG, ci = struct.unpack_from("<QQQQ", st, 0x28)
    if lG != G:
        continue  # l_G must still match
    if ci == 0 or not (0x1000000 < ci < 0x7FFFFFFFFFFF):
        continue
    cid = rd(ci, 0x40)
    if len(cid) < 0x20:
        continue
    c_func, c_top = struct.unpack_from("<QQ", cid, 0)
    # CallInfo.func must point inside stack [base-24, top]; CallInfo.top near L->top
    in_stack = (base - 0x18) <= c_func <= top
    top_near = abs(c_top - top) < 0x8000 or (base <= c_top <= top + 0x2000)
    if in_stack and top_near:
        final.append(c)
        print(f"*** PASS L={X:#x} G={G:#x} top={top:#x} base={base:#x} used={top-base:#x} ci={ci:#x}")
        print(f"    ci.func={c_func:#x} (stack-rel {c_func-base:#x}) ci.top={c_top:#x} (L.top-top diff {c_top-top:#x})")

print(f"\nfinal: {len(final)}")
if final:
    json.dump(final, open(r"D:\tdsh\wow\tools\lstate_final.json", "w"), indent=1)
    print("saved lstate_final.json")
