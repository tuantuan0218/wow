import ctypes, sys
k32 = ctypes.WinDLL('kernel32')
pid = int(sys.argv[1])
for mask, name in [(0x0410, 'VM_READ|QUERY'), (0x0020, 'VM_WRITE'), (0x0008, 'VM_OPERATION'), (0x1FFFFF, 'ALL')]:
    k32.OpenProcess.restype = ctypes.c_void_p
    h = k32.OpenProcess(mask, False, pid)
    err = ctypes.GetLastError()
    print(f'{name:15s} -> handle={bool(h)} err={err}')
    if h: k32.CloseHandle(ctypes.c_void_p(h))
