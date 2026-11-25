"""spawn_watch_v2.py - guardian auto-injector for newly born Wow.exe

Flow:
  1. Poll process list every 30ms for a new Wow.exe
  2. On birth: OpenProcess(PROCESS_ALL) while libxell is still initializing
  3. Inject lua_probe7.dll via CreateRemoteThread(LoadLibraryW), retry x10
  4. Probe2 internally: waits 25s (game init), suspends all threads,
     scans stacks for lua_State, writes lstate_found2.json
  5. Heartbeats every 30s in probe2_log.txt prove the DLL survived

Run this BEFORE relaunching the game from Battle.net.
Ctrl+C to stop. Log: tools/spawn_watch2_log.txt
"""
import ctypes, ctypes.wintypes as wt, struct, time, sys, os
import numpy as np

DLL = r"D:\tdsh\wow\tools\lua_probe7.dll"
LOGF = r"D:\tdsh\wow\tools\spawn_watch2_log.txt"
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
k32.CloseHandle.argtypes = [wt.BOOL]

logf = open(LOGF, "a", encoding="utf-8")
def log(msg):
    line = time.strftime("%H:%M:%S") + " " + msg
    print(line, flush=True)
    logf.write(line + "\n")
    logf.flush()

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

def enum_wow_pids():
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap:
        return set()
    pe = PE32()
    pe.dwSize = ctypes.sizeof(pe)
    pids = set()
    if k32.Process32First(snap, ctypes.byref(pe)):
        while True:
            if pe.szExeFile.decode(errors="replace").lower() == "wow.exe":
                pids.add(pe.th32ProcessID)
            if not k32.Process32Next(snap, ctypes.byref(pe)):
                break
    k32.CloseHandle(snap)
    return pids

def inject(pid):
    h = k32.OpenProcess(0x1F0FFF, False, pid)
    if not h:
        log(f"  OpenProcess failed err={ctypes.get_last_error()}")
        return False
    path = ctypes.create_unicode_buffer(DLL)
    remote = k32.VirtualAllocEx(h, None, (len(path) + 1) * 2, 0x3000, 0x04)
    if not remote:
        log(f"  VirtualAllocEx failed")
        return False
    w = ctypes.c_size_t(0)
    if not k32.WriteProcessMemory(h, remote, path, (len(path) + 1) * 2, ctypes.byref(w)):
        log(f"  WriteProcessMemory failed err={ctypes.get_last_error()}")
        return False
    k32w = k32.GetModuleHandleW("kernel32.dll")
    lla = k32.GetProcAddress(k32w, b"LoadLibraryW")
    th = k32.CreateRemoteThread(h, None, 0, lla, remote, 0, None)
    if not th:
        log(f"  CreateRemoteThread failed err={ctypes.get_last_error()}")
        return False
    k32.WaitForSingleObject(th, 15000)
    code = wt.DWORD(0)
    k32.GetExitCodeThread(th, ctypes.byref(code))
    log(f"  LoadLibrary thread exit: {code.value:#x} (nonzero = DLL loaded)")
    return code.value != 0

def main():
    log("=== spawn_watch_v2 guardian up ===")
    log(f"watching for new Wow.exe (Ctrl+C to stop)")
    known = enum_wow_pids()
    log(f"existing Wow pids: {known}")
    t0 = time.time()
    while time.time() - t0 < 1800:  # 30 min window
        pids = enum_wow_pids()
        fresh = pids - known - {0}
        if fresh:
            pid = min(fresh)
            log(f"*** NEW Wow.exe born: pid={pid} at t={time.time()-t0:.1f}s")
            # birth-time injection with retries (libxell window ~0.5-2s)
            ok = False
            for attempt in range(10):
                if inject(pid):
                    ok = True
                    log(f"  INJECTED on attempt {attempt+1}")
                    break
                time.sleep(0.05)
            if ok:
                log("=== injection done; probe2 will scan L at +25s ===")
                log("=== monitor probe2_log.txt for heartbeats/scan results ===")
                # keep watching in case of relaunch
                known = enum_wow_pids()
            else:
                log("  all attempts failed; continuing watch")
                known.add(pid)
        time.sleep(0.03)
    log("=== 30min window ended ===")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("=== stopped by user ===")


