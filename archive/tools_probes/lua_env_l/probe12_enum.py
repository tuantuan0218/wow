# -*- coding: utf-8 -*-
# drive probe12 cmd4 (enum globals) and dump the name list
import ctypes, ctypes.wintypes as wt, struct, json, time, sys

st12 = json.load(open(r'D:\tdsh\wow\tools\probe12_state.json'))
PID = st12['pid']
SHM = int(st12['shm'], 16)
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
L = int(lc['L'], 16)

k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0438, False, PID)

def rd(va, size):
    buf = ctypes.create_string_buffer(size)
    got = ctypes.c_size_t(0)
    k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got))
    return buf.raw[:got.value]

def wr(va, data):
    got = ctypes.c_size_t(0)
    k32.WriteProcessMemory(h, ctypes.c_void_p(va), data, len(data), ctypes.byref(got))
    return got.value == len(data)

def peek(fmt, off):
    return struct.unpack_from(fmt, rd(SHM + off, struct.calcsize(fmt)))[0]

def poke(data, off):
    wr(SHM + off, data)

def wait_done(timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = peek('<I', 0x28)
        if st in (2, 3):
            return st
        time.sleep(0.01)
    return -1

# ensure L set
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<Q', L), 0x18)
poke(struct.pack('<I', 6), 0x10)
assert wait_done() == 2
poke(struct.pack('<I', 0), 0x28)
poke(struct.pack('<I', 4), 0x10)
st = wait_done(15)
print('enum status', st)
used = peek('<Q', 0x58)
text = rd(SHM + 0x100, used).decode('utf-8', 'replace')
names = [e for e in text.split(',') if e]
print('total:', len(names))
json.dump(names, open(r'D:\tdsh\wow\tools\globals_ui.json', 'w'))
kw = sys.argv[1:] if len(sys.argv) > 1 else ['load', 'run', 'script', 'string', 'pcall', 'print', 'dofile', 'eval', 'exec', 'compile', 'assert', 'error']
for e in names:
    low = e.lower()
    if any(k in low for k in kw):
        print('  ', e)
