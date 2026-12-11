# -*- coding: utf-8 -*-
"""sio_lua_dump.py — SIO.Client 授权态明文 Lua dump（readprocess.py 的增强版）

用法:
  python -X utf8 sio_lua_dump.py [--pid N] [--count-only] [--outdir DIR] [--since-addr HEX]
  python -X utf8 sio_lua_dump.py --help

模式:
  --count-only   只统计命中数不落盘（解锁判定用，退出码 0=完整遍历）
  默认           提取 Lua chunk(1b 4c 75 61 头) + local function 明文段 + 关键词命中区域
输出:
  <outdir>/<序列>.lua                    提取的脚本
  <outdir>/index.json                    每个提取物的偏移/大小/首行/来源类型
  <outdir>/keywords.txt                  关键词命中行（定位任务脚本正文用）
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import re
import sys
import time

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
READABLE_PROTECT = (0x02, 0x04, 0x20, 0x40)
MAX_REGION = 0x10000000
MAX_ADDR = 0x7FFFFFFFFFFF
MAX_ITEMS = 20000

LUA_HEADER = b'\x1bLua'
PAT_LOCALFN = re.compile(rb'local function [\x20-\x7e\n\r\t]{50,}')
KEYWORDS = ['输出循环', '时光服', 'buff', 'Buff', 'aura', 'Aura', 'CastSpell',
            'GetTime', 'cooldown', 'Combat', 'combat', 'PBRotate']
KEY_PAT = re.compile(('|'.join(re.escape(k) for k in KEYWORDS)).encode('utf-8'))


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wt.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wt.DWORD), ('Protect', wt.DWORD), ('Type', wt.DWORD)]


def find_pid(name='SIO.Client'):
    arr = (wt.DWORD * 4096)()
    cb = wt.DWORD()
    k32.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(cb))
    for i in range(cb.value // ctypes.sizeof(wt.DWORD)):
        if not arr[i]:
            continue
        h = k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, arr[i])
        if not h:
            continue
        buf = ctypes.create_unicode_buffer(260)
        sz = wt.DWORD(260)
        k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz))
        k32.CloseHandle(h)
        if name.lower() in buf.value.lower():
            return arr[i], buf.value
    return None, None


def extract_chunk(data, start):
    """从 Lua chunk 头起提取到明显边界：连续可打印段结束后再吃 64KB 容错窗，
    截到最后一个 end/until/end) 关键字。"""
    end = min(len(data), start + 2 * 1024 * 1024)
    body = data[start:end]
    # 截断点：找最后一个块级结束关键字
    last = 0
    for kw in (b'\nend', b'\nuntil', b'end)', b'end]', b'\nend)'):
        p = body.rfind(kw)
        if p > last:
            last = p + len(kw)
    if last < 64:  # 太小视为噪声
        return None
    return body[:last]


def scan(h, outdir, count_only, start_addr=0):
    addr = start_addr
    mbi = MBI()
    items = []
    kw_hits = []
    regions = scanned = 0
    t0 = time.time()
    while addr < MAX_ADDR:
        res = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
        if not res:
            break
        size = mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Protect in READABLE_PROTECT and size < MAX_REGION:
            buf = ctypes.create_string_buffer(size)
            got = ctypes.c_size_t()
            if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)):
                data = buf.raw[:got.value]
                scanned += 1
                # 1) Lua chunk 头
                p = 0
                while True:
                    p = data.find(LUA_HEADER, p)
                    if p < 0:
                        break
                    body = extract_chunk(data, p)
                    if body:
                        items.append({'va': addr + p, 'size': len(body),
                                      'kind': 'lua_chunk', 'head': body[:80]})
                        if not count_only:
                            fn = os.path.join(outdir, f'chunk_{len(items):05d}.lua')
                            open(fn, 'wb').write(body)
                    p += 5
                # 2) local function 明文段（chunk 头没抓到的源码字符串形态）
                for m in PAT_LOCALFN.finditer(data):
                    va = addr + m.start()
                    if any(abs(it['va'] - va) < 4096 for it in items[-200:]):
                        continue
                    seg = m.group()[:65536]
                    items.append({'va': va, 'size': len(seg),
                                  'kind': 'local_fn', 'head': seg[:80]})
                    if not count_only:
                        fn = os.path.join(outdir, f'fn_{len(items):05d}.lua')
                        open(fn, 'wb').write(seg)
                # 3) 关键词命中（只记行，定位用）
                for m in KEY_PAT.finditer(data):
                    s = max(0, m.start() - 120)
                    line = data[s:m.end() + 160]
                    kw_hits.append({'va': addr + m.start(),
                                    'ctx': line.decode('utf-8', 'replace')[:280]})
                regions += 1
        addr += size
        if len(items) > MAX_ITEMS:
            break
    dt = time.time() - t0
    return items, kw_hits, regions, dt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', type=int)
    ap.add_argument('--count-only', action='store_true')
    ap.add_argument('--outdir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lua_dump'))
    ap.add_argument('--since-addr', default='0')
    a = ap.parse_args()

    pid, path = (a.pid, None) if a.pid else find_pid()
    if not pid:
        print('未找到 SIO.Client 进程（可用 --pid 指定）')
        sys.exit(2)
    print(f'PID={pid} {path or ""}')
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        print(f'OpenProcess 失败 err={ctypes.get_last_error()}')
        sys.exit(3)
    if not a.count_only:
        os.makedirs(a.outdir, exist_ok=True)
    items, kw_hits, regions, dt = scan(h, a.outdir, a.count_only, int(a.since_addr, 16))
    k32.CloseHandle(h)
    print(f'遍历 {regions} 个可读区域 {dt:.1f}s  lua命中={len(items)}  关键词行={len(kw_hits)}')
    if not a.count_only:
        with open(os.path.join(a.outdir, 'index.json'), 'w', encoding='utf-8') as f:
            json.dump({'pid': pid, 'regions': regions, 'seconds': round(dt, 1),
                       'items': items}, f, ensure_ascii=False, indent=1)
        with open(os.path.join(a.outdir, 'keywords.txt'), 'w', encoding='utf-8') as f:
            for k in kw_hits[:5000]:
                f.write(f"[{k['va']:#x}] {k['ctx']!r}\n")
        print(f'落盘 → {a.outdir}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
