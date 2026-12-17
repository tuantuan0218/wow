# -*- coding: utf-8 -*-
# mini_dump.py — 外部抓取进程 minidump（看卡死现场）
import ctypes, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PID = int(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else rf'D:\tdsh\wow\tools\hang_{PID}.dmp'
k32 = ctypes.WinDLL('kernel32')
dbg = ctypes.WinDLL('dbghelp')
h = k32.OpenProcess(0x1FFFFF, False, PID)
assert h
fh = k32.CreateFileW(OUT, 0x40000000, 0, None, 2, 0x80, None)
assert fh != -1, 'create file fail'
ok = dbg.MiniDumpWriteDump(ctypes.c_void_p(h), PID, ctypes.c_void_p(fh), 2, None, None, None)
k32.CloseHandle(ctypes.c_void_p(fh))
print('MiniDumpWriteDump =', bool(ok), '->', OUT)
