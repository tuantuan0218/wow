# -*- coding: utf-8 -*-
"""sio_lua_dump.py — SIO.Client 授权态明文 Lua dump（readprocess.py 的增强版）

用法:
  python -X utf8 sio_lua_dump.py [--pid N] [--list-pids] [--count-only] [--outdir DIR]
  python -X utf8 sio_lua_dump.py --help

模式:
  --list-pids    列出 sio_analysis 路径前缀下全部相关进程（含 msedgewebview2 子进程）后退出
  --count-only   只统计命中数不落盘（解锁判定用）
  默认           提取 Lua chunk(1b 4c 75 61 头) + local function 明文段 + 关键词命中行
                 ★正式授权态抓取走全新子目录（如 lua_dump/auth_20261212/），勿覆盖旧产物
输出:
  <outdir>/<序列>.lua / index.json（含跳过区域统计）/ keywords.txt
验收铁律：以 1135 路径映射的 hash+精确字节数对碰为准，不认自命名/关键词假阳性
（旧 lua_0000.lua 实为 .NET EventSource 文本的教训）。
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
psapi = ctypes.WinDLL('psapi', use_last_error=True)
try:
    _enum = k32.K32EnumProcesses
except AttributeError:
    _enum = psapi.EnumProcesses

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
# 可读 protect 掩码（低字节）：含 WRITECOPY(0x08/0x80)；GUARD(0x100) 等修饰在高字节，
# 读 GUARD 页会触发异常单步——显式排除。原 readprocess.py 只取 4 值会漏 WRITECOPY 页。
READABLE_MASK = {0x02, 0x04, 0x08, 0x20, 0x40, 0x80}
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


def _exe_path(pid):
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        return None
    buf = ctypes.create_unicode_buffer(260)
    sz = wt.DWORD(260)
    k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz))
    k32.CloseHandle(h)
    return buf.value


def _enum_pids():
    arr = (wt.DWORD * 4096)()
    cb = wt.DWORD()
    _enum(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(cb))
    return [arr[i] for i in range(cb.value // ctypes.sizeof(wt.DWORD)) if arr[i]]


def find_pid(name='SIO.Client'):
    for pid in _enum_pids():
        path = _exe_path(pid)
        if path and name.lower() in path.lower():
            return pid, path
    return None, None


def enumerate_sio_pids():
    """D:\\sio_analysis 路径前缀下的全部相关进程（Tauri 宿主+webview 子进程都要扫）。"""
    out = []
    for pid in _enum_pids():
        path = _exe_path(pid)
        if path and 'sio_analysis' in path.lower():
            out.append((pid, path))
    return out


def extract_chunk(data, start):
    """从 Lua chunk 头起提取到最后一个块级结束关键字。"""
    end = min(len(data), start + 2 * 1024 * 1024)
    body = data[start:end]
    last = 0
    for kw in (b'\nend', b'\nuntil', b'end)', b'end]', b'\nend)'):
        p = body.rfind(kw)
        if p > last:
            last = p + len(kw)
    if last < 64:
        return None
    return body[:last]


def scan(h, outdir, count_only, start_addr=0):
    addr = start_addr
    mbi = MBI()
    items = []
    kw_hits = []
    stats = {'regions': 0, 'skipped_big': 0, 'skipped_other': 0, 'skipped_bytes': 0}
    t0 = time.time()
    while addr < MAX_ADDR:
        res = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
        if not res:
            break
        size = mbi.RegionSize
        base = mbi.Protect & 0xFF
        readable = (mbi.State == 0x1000 and base in READABLE_MASK
                    and not (mbi.Protect & 0x100) and size < MAX_REGION)
        if readable:
            buf = ctypes.create_string_buffer(size)
            got = ctypes.c_size_t()
            if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got)):
                data = buf.raw[:got.value]
                stats['regions'] += 1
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
                # 2) local function 明文段（源码字符串形态；.NET EventSource 文本会假阳性）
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
                # 3) 关键词命中行（定位用，噪声多）
                for m in KEY_PAT.finditer(data):
                    s = max(0, m.start() - 120)
                    line = data[s:m.end() + 160]
                    kw_hits.append({'va': addr + m.start(),
                                    'ctx': line.decode('utf-8', 'replace')[:280]})
        else:
            if mbi.State == 0x1000 and size >= MAX_REGION:
                stats['skipped_big'] += 1
            else:
                stats['skipped_other'] += 1
            stats['skipped_bytes'] += size
        addr += size
        if len(items) > MAX_ITEMS:
            break
    return items, kw_hits, stats, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', type=int, help='显式指定进程（推荐：任务管理器确认引擎主进程后传入）')
    ap.add_argument('--list-pids', action='store_true')
    ap.add_argument('--count-only', action='store_true')
    ap.add_argument('--outdir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lua_dump'))
    ap.add_argument('--since-addr', default='0')
    a = ap.parse_args()

    if a.list_pids:
        for p, path in enumerate_sio_pids():
            print(f'{p}  {path}')
        return 0
    pid, path = (a.pid, None) if a.pid else find_pid()
    if not pid:
        print('未找到 SIO.Client 进程（可用 --pid 指定，--list-pids 查全部相关进程）')
        sys.exit(2)
    print(f'PID={pid} {path or ""}')
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        print(f'OpenProcess 失败 err={ctypes.get_last_error()}')
        sys.exit(3)
    if not a.count_only:
        os.makedirs(a.outdir, exist_ok=True)
    items, kw_hits, stats, dt = scan(h, a.outdir, a.count_only, int(a.since_addr, 16))
    k32.CloseHandle(h)
    print(f'遍历 {stats["regions"]} 个可读区域 {dt:.1f}s  lua命中={len(items)}  '
          f'关键词行={len(kw_hits)}  跳过大区={stats["skipped_big"]} '
          f'其他={stats["skipped_other"]} 跳过字节={stats["skipped_bytes"] / 1048576:.0f}MB')
    if not a.count_only:
        with open(os.path.join(a.outdir, 'index.json'), 'w', encoding='utf-8') as f:
            json.dump({'pid': pid, 'stats': stats, 'seconds': round(dt, 1),
                       'items': items}, f, ensure_ascii=False, indent=1)
        with open(os.path.join(a.outdir, 'keywords.txt'), 'w', encoding='utf-8') as f:
            for k in kw_hits[:5000]:
                f.write(f"[{k['va']:#x}] {k['ctx']!r}\n")
        print(f'落盘 → {a.outdir}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
