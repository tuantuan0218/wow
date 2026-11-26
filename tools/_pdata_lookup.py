# -*- coding: utf-8 -*-
# _pdata_lookup.py — 从 .pdata（文件原始字节，零进程接触）二分查 RunScript 函数边界
import struct, sys

EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
PD_RVA, PD_RAW, PD_SIZE = 0x8507000, 0x5eda400, 0x285800  # .pdata rva / 文件偏移 / 文件大小

target = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x12fd970

with open(EXE, 'rb') as f:
    f.seek(PD_RAW)
    blob = f.read(PD_SIZE)

n = len(blob) // 12
lo, hi = 0, n - 1
found = None
while lo <= hi:
    mid = (lo + hi) // 2
    b, e, u = struct.unpack_from('<III', blob, mid * 12)
    if b == 0 and e == 0:
        hi = mid - 1
        continue
    if target < b:
        hi = mid - 1
    elif target >= e:
        lo = mid + 1
    else:
        found = (b, e, u)
        break

if found:
    b, e, u = found
    print(f'函数: rva {b:#x} - {e:#x}  大小 {e-b:#x} ({e-b} B)  unwind_rva {u:#x}')
else:
    print('未命中任何 .pdata 条目（target 可能不在函数起点覆盖范围内或落在尾部填充）')
