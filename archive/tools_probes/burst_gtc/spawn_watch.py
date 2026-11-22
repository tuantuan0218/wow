"""spawn_watch.py - watch for new Wow.exe birth, inject probe DLL during libxell sleep window"""
import ctypes, ctypes.wintypes as wt, struct, time, sys, os

DLL = r"D:\tdsh\wow\tools\lua_probe2.dll"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
k32.WriteProcessMemory.restype = wt.BOOL
k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.CreateRemoteThread.restype = ctypes.c_void_p
k32.CreateRemoteThread.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]
k32.GetProcAddress.restype = ctypes.c_void_p
k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
k32.GetModuleHandleW.restype = ctypes.c_void_p
k32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, wt.DWORD]
k32.GetExitCodeThread.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]

# known pids (before spawn)
import subprocess
def current_wow_pids():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process -Name Wow -ErrorAction SilentlyContinue).Id"],
                         capture_output=True, text=True).stdout
    return set(int(x) for x in out.split() if x.isdigit())

known = current_wow_pids()
print(f"known Wow pids: {known}")
print("watching for NEW Wow.exe birth... (now launch from Battle.net)")

# fast process enumeration via toolhelp
k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
class PE32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_char * 260)]
k32.Process32First.restype = wt.BOOL
k32.Process32First.argtypes = [ctypes.c_void_p, ctypes.POINTER(PE32)]
k32.Process32Next.restype = wt.BOOL
k32.Process32Next.argtypes = [ctypes.c_void_p, ctypes.POINTER(PE32)]

def enum_pids():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # SNAPPROCESS
    if not snap:
        return set()
    pe = PE32(); pe.dwSize = ctypes.sizeof(pe)
    pids = set()
    if k32.Process32First(snap, ctypes.byref(pe)):
        while True:
            if pe.szExeFile.decode(errors="replace").lower() == "wow.exe":
                pids.add(pe.th32ProcessID)
            if not k32.Process32Next(snap, ctypes.byref(pe)):
                break
    k32.CloseHandle(snap)
    return pids

new_pid = None
t0 = time.time()
while time.time() - t0 < 300:  # 5 min window
    pids = enum_pids()
    fresh = pids - known - {0}
    if fresh:
        new_pid = min(fresh)
        print(f"*** NEW Wow.exe born: pid={new_pid} at t={time.time()-t0:.1f}s")
        break
    time.sleep(0.03)
else:
    print("timeout 300s, no spawn")
    sys.exit(1)

# inject immediately (libxell still sleeping)
PROCESS_ALL = 0x1F0FFF
h = k32.OpenProcess(PROCESS_ALL, False, new_pid)
print(f"OpenProcess(full): {h:#x} err={ctypes.get_last_error()}")
if not h:
    # try gradated
    for perm in (0x1F0FFF, 0x1FFFFF, 0x043A):
        h = k32.OpenProcess(perm, False, new_pid)
        if h:
            print(f"  fallback perm {perm:#x}: ok")
            break
if not h:
    print("INJECTION FAILED: cannot open")
    sys.exit(1)

path = ctypes.create_unicode_buffer(DLL)
remote = k32.VirtualAllocEx(h, None, (len(path) + 1) * 2, 0x3000, 0x04)
print(f"VirtualAllocEx: {remote:#x}")
w = ctypes.c_size_t(0)
ok = k32.WriteProcessMemory(h, remote, path, (len(path) + 1) * 2, ctypes.byref(w))
print(f"WriteProcessMemory: {ok} ({w.value}B)")
k32w = k32.GetModuleHandleW("kernel32.dll")
lla = k32.GetProcAddress(k32w, b"LoadLibraryW")
th = k32.CreateRemoteThread(h, None, 0, lla, remote, 0, None)
print(f"CreateRemoteThread: {th:#x}")
if th:
    code = wt.DWORD(0)
    k32.WaitForSingleObject(th, 15000)
    k32.GetExitCodeThread(th, ctypes.byref(code))
    print(f"LoadLibrary thread exit: {code.value:#x}")
print("injection phase done - game will now initialize with probe inside")
print("probe will scan for L after 25s (see probe2_log.txt / lstate_found2.json)")
