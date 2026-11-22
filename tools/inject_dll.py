#!/usr/bin/env python3
"""inject_dll.py - 通用 DLL 注入器 (x64 -> x64)

用法:
  python inject_dll.py --list                     # 列出候选目标进程
  python inject_dll.py --pid 1234 --dll X.dll     # 注入指定进程
  python inject_dll.py --name wow.exe --dll X.dll # 按进程名注入(取最新)
  python inject_dll.py --name wow.exe --dll X.dll --call Init  # 注入后调用导出(无参)
  python inject_dll.py --self-test                # 用系统 DLL 自测注入链路

原理: OpenProcess -> VirtualAllocEx(写 DLL 路径) -> CreateRemoteThread(LoadLibraryW)
      可选: CreateRemoteThread(导出函数地址) 完成初始化。
限制: 目标 DLL 位数必须与目标进程一致; 需要 DLL 在目标可见的本地磁盘路径。
"""
import ctypes, ctypes.wintypes as wt, argparse, sys, os, time, subprocess

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)

PROCESS_ALL = 0x1F0FFF
MEM_COMMIT, MEM_RESERVE, MEM_RELEASE = 0x1000, 0x2000, 0x8000
PAGE_READWRITE = 0x04
INVALID_HANDLE_VALUE = wt.HANDLE(-1)

for fn, rest, args in [
    ("OpenProcess", ctypes.c_void_p, [wt.DWORD, wt.BOOL, wt.DWORD]),
    ("VirtualAllocEx", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]),
    ("VirtualFreeEx", wt.BOOL, [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD]),
    ("WriteProcessMemory", wt.BOOL, [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]),
    ("CreateRemoteThread", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]),
    ("GetProcAddress", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_char_p]),
    ("GetModuleHandleW", ctypes.c_void_p, [wt.LPCWSTR]),
    ("WaitForSingleObject", wt.DWORD, [ctypes.c_void_p, wt.DWORD]),
    ("CloseHandle", wt.BOOL, [wt.HANDLE]),
    ("Exit", None, None),
]:
    if rest is not None:
        setattr(k32, fn, fn and getattr(k32, fn))
        getattr(k32, fn).restype = rest
        if args: getattr(k32, fn).argtypes = args
k32.GetExitCodeThread.restype = wt.BOOL
k32.GetExitCodeThread.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]

LIST_MODULES_ALL = 0x03
LAST_EXPORT_EXIT = None  # 最近一次 --call 远程导出的退出码（供自测断言）

def find_remote_base(h, dll_path, tries=20):
    """真实 64 位模块基址：外部枚举目标进程已加载模块（x64 下 exit code 会被截断，不能用）"""
    dll_name = os.path.basename(dll_path).lower()
    for _ in range(tries):
        needed = wt.DWORD(0)
        if psapi.EnumProcessModulesEx(h, None, 0, ctypes.byref(needed), LIST_MODULES_ALL) and needed.value:
            count = needed.value // ctypes.sizeof(ctypes.c_void_p)
            arr = (ctypes.c_void_p * max(count, 1))()
            if psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(needed), LIST_MODULES_ALL):
                nb = ctypes.create_unicode_buffer(512)
                for i in range(needed.value // ctypes.sizeof(ctypes.c_void_p)):
                    if psapi.GetModuleFileNameExW(h, ctypes.c_void_p(arr[i]), nb, 512):
                        if nb.value.lower().endswith(dll_name):
                            return arr[i]
        time.sleep(0.15)
    return None

psapi.EnumProcessModulesEx.restype = wt.BOOL
psapi.EnumProcessModulesEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wt.DWORD, ctypes.POINTER(wt.DWORD), wt.DWORD]
psapi.GetModuleFileNameExW.restype = wt.DWORD
psapi.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wt.DWORD]


def enable_debug_privilege():
    adv = ctypes.WinDLL("advapi32")
    class LUID(ctypes.Structure):
        _fields_ = [("LowPart", wt.DWORD), ("HighPart", wt.LONG)]
    class LUID_AND_ATTR(ctypes.Structure):
        _fields_ = [("Luid", LUID), ("Attributes", wt.DWORD)]
    class TKP(ctypes.Structure):
        _fields_ = [("PrivilegeCount", wt.DWORD), ("Privileges", LUID_AND_ATTR * 1)]
    tkp = TKP(); tkp.PrivilegeCount = 1
    SE_DEBUG = ctypes.create_unicode_buffer("SeDebugPrivilege")
    if not adv.LookupPrivilegeValueW(None, SE_DEBUG, ctypes.byref(tkp.Privileges[0].Luid)):
        return False
    htok = wt.HANDLE()
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0028, ctypes.byref(htok)):
        return False
    tkp.Privileges[0].Attributes = 2  # SE_PRIVILEGE_ENABLED
    adv.AdjustTokenPrivileges(htok, False, ctypes.byref(tkp), 0, None, None)
    k32.CloseHandle(htok)
    return True


def list_processes():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
        "Get-Process | Where-Object {$_.Path} | Sort-Object StartTime | "
        "Select-Object Id,ProcessName,Path | Format-Table -AutoSize | Out-String -Width 200"],
        capture_output=True, text=True).stdout
    return out


def find_pid(name):
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
        f"(Get-Process -Name '{name.replace('.exe','')}' -ErrorAction SilentlyContinue | "
        "Sort-Object StartTime | Select-Object -Last 1).Id"], capture_output=True, text=True)
    s = r.stdout.strip()
    return int(s) if s.isdigit() else 0


def inject(pid, dll_path, call_export=None, timeout=20000):
    global LAST_EXPORT_EXIT
    LAST_EXPORT_EXIT = None
    dll_path = os.path.abspath(dll_path)
    if not os.path.isfile(dll_path):
        print(f"[!] DLL not found: {dll_path}"); return False
    enable_debug_privilege()
    h = k32.OpenProcess(PROCESS_ALL, False, pid)
    if not h:
        print(f"[!] OpenProcess({pid}) failed err={ctypes.get_last_error()}"); return False
    print(f"[+] opened pid={pid}")

    path = ctypes.create_unicode_buffer(dll_path)
    nbyte = (len(path) + 1) * 2
    remote = k32.VirtualAllocEx(h, None, nbyte, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not remote:
        print("[!] VirtualAllocEx failed"); return False
    w = ctypes.c_size_t(0)
    if not k32.WriteProcessMemory(h, remote, path, nbyte, ctypes.byref(w)):
        print("[!] WriteProcessMemory failed"); return False
    print(f"[+] path written at {remote:#x} ({w.value} bytes)")

    k32w = k32.GetModuleHandleW("kernel32.dll")
    lla = k32.GetProcAddress(k32w, b"LoadLibraryW")
    th = k32.CreateRemoteThread(h, None, 0, lla, remote, 0, None)
    if not th:
        print(f"[!] CreateRemoteThread failed err={ctypes.get_last_error()}")
        nt = ctypes.WinDLL("ntdll")
        tid = wt.DWORD(0)
        st = nt.RtlCreateUserThread(ctypes.c_void_p(h), None, 0, 0, ctypes.c_size_t(0), ctypes.c_size_t(0),
                                    ctypes.c_void_p(lla), ctypes.c_void_p(remote), None, ctypes.byref(tid))
        if st:
            print(f"[!] RtlCreateUserThread status {st:#x}"); return False
        print(f"[+] thread via RtlCreateUserThread tid={tid.value}")
    else:
        print("[+] remote thread created")
    k32.WaitForSingleObject(th, timeout)
    code = wt.DWORD(0)
    k32.GetExitCodeThread(th, ctypes.byref(code))
    k32.CloseHandle(th)
    # x64: GetExitCodeThread 截断为 32 位，不能当基址用 —— 用模块枚举拿真实 64 位基址
    base = find_remote_base(h, dll_path)
    if not base:
        print(f"[!] module not found in target after load (thread exit={code.value:#x}) - load failed or crashed")
        return False
    print(f"[+] DLL loaded, real module base = {base:#x}")

    if call_export:
        # parse PE exports locally from the file to get RVA
        data = open(dll_path, "rb").read()
        e = int.from_bytes(data[0x3C:0x40], "little")
        opt = e + 24
        magic = int.from_bytes(data[opt:opt+2], "little")
        pe32 = magic == 0x10B
        optsize = int.from_bytes(data[e+20:e+22], "little")
        dd = opt + (96 if pe32 else 112)
        exp_rva = int.from_bytes(data[dd:dd+4], "little")
        sec_off = opt + optsize
        nsec = int.from_bytes(data[e+6:e+8], "little")
        secs = []
        for i in range(nsec):
            o = sec_off + i*40
            vsz, va = int.from_bytes(data[o+8:o+12], "little"), int.from_bytes(data[o+12:o+16], "little")
            ra = int.from_bytes(data[o+20:o+24], "little")
            secs.append((va, max(vsz, 1), ra))
        def r2o(rva):
            for va, vsz, ra in secs:
                if va <= rva < va + vsz:
                    return ra + (rva - va)
            return None
        eo = r2o(exp_rva)
        if eo is None:
            print("[!] export dir unmapped"); return False
        names_rva = int.from_bytes(data[eo+32:eo+36], "little")
        ao = r2o(names_rva)
        fo_table = r2o(int.from_bytes(data[eo+28:eo+32], "little"))
        oo = r2o(int.from_bytes(data[eo+36:eo+40], "little"))
        target_rva = None
        for i in range(int.from_bytes(data[eo+20:eo+24], "little")):
            nrva = int.from_bytes(data[ao+i*4:ao+i*4+4], "little")
            no = r2o(nrva)
            nm = data[no:data.index(b"\0", no)].decode(errors="replace")
            if nm == call_export:
                ordi = int.from_bytes(data[oo+i*2:oo+i*2+2], "little")
                target_rva = int.from_bytes(data[fo_table+ordi*4:fo_table+ordi*4+4], "little")
                break
        if target_rva is None:
            print(f"[!] export '{call_export}' not found"); return False
        remote_fn = base + target_rva
        print(f"[+] export {call_export} at {remote_fn:#x} (rva {target_rva:#x}), invoking...")
        th2 = k32.CreateRemoteThread(h, None, 0, ctypes.c_void_p(remote_fn), None, 0, None)
        if not th2:
            print("[!] export invoke thread failed"); return False
        k32.WaitForSingleObject(th2, timeout)
        code2 = wt.DWORD(0)
        k32.GetExitCodeThread(th2, ctypes.byref(code2))
        k32.CloseHandle(th2)
        LAST_EXPORT_EXIT = code2.value
        print(f"[+] export thread exit={code2.value:#x}")
    k32.VirtualFreeEx(h, remote, 0, MEM_RELEASE)
    k32.CloseHandle(h)
    print("[+] done")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int)
    ap.add_argument("--name")
    ap.add_argument("--dll")
    ap.add_argument("--call")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--call-selftest", action="store_true")
    a = ap.parse_args()

    if a.list:
        print(list_processes()); return
    if a.self_test:
        host = subprocess.Popen(["powershell", "-NoProfile", "-Command", "Start-Sleep 25"])
        time.sleep(2)
        print(f"[selftest] host pid={host.pid}")
        ok = inject(host.pid, os.path.join(os.environ["SystemRoot"], "System32", "dnsapi.dll"))
        print(f"[selftest] result: {'OK' if ok and host.poll() is None else 'FAIL'}")
        host.kill()
        return
    if a.call_selftest:
        # 全链路验证 --call：注入 ntdll(幂等) 并远程调用 RtlGetCurrentProcessorNumber
        # 该导出无参返回当前处理器号 => 远程线程退出码必须落在 [0, cpu_count)
        host = subprocess.Popen(["powershell", "-NoProfile", "-Command", "Start-Sleep 25"])
        time.sleep(2)
        cpus = os.cpu_count() or 1
        print(f"[call-selftest] host pid={host.pid}, cpu_count={cpus}")
        inject(host.pid, os.path.join(os.environ["SystemRoot"], "System32", "ntdll.dll"),
               call_export="RtlGetCurrentProcessorNumber")
        exit_code = LAST_EXPORT_EXIT
        ok = exit_code is not None and 0 <= exit_code < cpus and host.poll() is None
        print(f"[call-selftest] exit={exit_code} expected [0,{cpus}) -> {'OK' if ok else 'FAIL'}")
        host.kill()
        return
    if not a.dll or not (a.pid or a.name):
        ap.print_help(); return
    pid = a.pid or find_pid(a.name)
    if not pid:
        print(f"[!] process '{a.name}' not found"); return
    inject(pid, a.dll, a.call)


if __name__ == "__main__":
    main()
