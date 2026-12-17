import ctypes, ctypes.wintypes as wt, os, sys

k32 = ctypes.WinDLL('kernel32')

# 1) 进程枚举数（EnumProcesses）
psapi = ctypes.WinDLL('psapi')
arr = (wt.DWORD * 4096)()
cb = wt.DWORD()
psapi.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(cb))
n = cb.value // ctypes.sizeof(wt.DWORD)
print("exe=%s" % sys.executable)
print("EnumProcesses_count=%d" % n)

# 2) Job 对象成员
injob = wt.BOOL()
k32.IsProcessInJob(k32.GetCurrentProcess(), None, ctypes.byref(injob))
print("in_job=%s" % bool(injob.value))

# 3) 完整性级别（GetTokenInformation TokenIntegrityLevel）
a32 = ctypes.WinDLL('advapi32')
tok = wt.HANDLE()
a32.OpenProcessToken(k32.GetCurrentProcess(), 0x0008, ctypes.byref(tok))
TI = 25
rl = wt.DWORD()
a32.GetTokenInformation(tok, TI, None, 0, ctypes.byref(rl))
buf = ctypes.create_string_buffer(rl.value)
ok = a32.GetTokenInformation(tok, TI, buf, rl.value, ctypes.byref(rl))
# TOKEN_MANDATORY_LABEL: PSID ptr(8) + attrs(4)；SID: rev(1) count(1) auth(6) rid...
cnt = buf[8+1]
u32s = ctypes.cast(buf, ctypes.POINTER(ctypes.c_ulong * (rl.value // 4))).contents
rid = u32s[(8 + 8 + 4*(cnt-1))//4]
labels = {0x1000:'Low',0x2000:'Medium',0x2100:'Medium+',0x3000:'High',0x4000:'System'}
print("IL=0x%04X (%s) sub_count=%d" % (rid, labels.get(rid,'?'), cnt))

# 4) 是否 Admin
print("IsUserAnAdmin=%s" % bool(ctypes.windll.shell32.IsUserAnAdmin()))

