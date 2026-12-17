"""顺藤摸瓜：搜内存里「暗言术：痛」字符串 → 找到渲染它的数据结构。

原理（用户提示：屏幕上能画出来，内存里就有）：
  游戏把目标 debuff 名字渲染到屏幕（名字板/目标框架），
  那么内存中必然存在 UTF-8 的 "暗言术：痛" TString。
  找到它 → dump 周边内存 → 识别持有结构（Lua table? C++ 对象?）
  → 战斗中差分（挂痛 vs 不挂）→ 锁定目标 debuff 的数据源。

用法：
    python tools/hunt_pain_str.py            # 单次扫描
    python tools/hunt_pain_str.py -d 2       # dump 每个命中前后 0x80 字节
    python tools/hunt_pain_str.py --save f1  # 存快照供差分
    python tools/hunt_pain_str.py --diff f1  # 与快照差分（新出现的实例）
"""
import argparse
import ctypes
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP_DIR = os.path.join(HERE, '_pain_str_snaps')
os.makedirs(SNAP_DIR, exist_ok=True)

k32 = ctypes.WinDLL('kernel32', use_last_error=True)

# 目标串（UTF-8）：暗言术：痛
NEEDLE = '暗言术：痛'.encode('utf-8')
# 兄弟串（用于确认这是 debuff 数据源而非法术书/宏文本）
SIBLINGS = {
    '噬灵瘟疫': '噬灵瘟疫'.encode('utf-8'),
    '吸血鬼的拥抱': '吸血鬼的拥抱'.encode('utf-8'),
    '吸血鬼拥抱': '吸血鬼拥抱'.encode('utf-8'),
}


def wow_pid():
    try:
        import psutil
    except ImportError:
        return 0
    for p in psutil.process_iter(['name']):
        try:
            if (p.info['name'] or '').lower() == 'wow.exe':
                return p.pid
        except Exception:
            continue
    return 0


def open_proc(pid):
    h = k32.OpenProcess(0x0410, False, pid)
    return h if h else None


def regions(h):
    """私有可写区（≥64KB）。"""
    class MBI(ctypes.Structure):
        _fields_ = [('BaseAddress', ctypes.c_void_p),
                    ('AllocationBase', ctypes.c_void_p),
                    ('AllocationProtect', ctypes.c_ulong),
                    ('RegionSize', ctypes.c_size_t),
                    ('State', ctypes.c_ulong),
                    ('Protect', ctypes.c_ulong),
                    ('Type', ctypes.c_ulong)]
    out = []
    addr = 0
    while addr < 0x7fffffffffff:
        mbi = MBI()
        if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr),
                                  ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xCC):
            if mbi.RegionSize >= 65536:
                out.append((mbi.BaseAddress or 0, mbi.RegionSize))
        addr = (mbi.BaseAddress or 0) + mbi.RegionSize
    return out


def rd(h, va, n):
    b = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(va), b, n,
                               ctypes.byref(got))
    if not ok and got.value == 0:
        return b''
    return b.raw[:got.value]


def find_needle(h):
    """扫全堆 → [(va, 上下文特征)]。"""
    needle = NEEDLE
    probe = np.frombuffer(needle, dtype=np.uint8)
    hits = []
    for base, size in regions(h):
        off = 0
        while off < size:
            n = min(8 * 1024 * 1024, size - off)
            data = rd(h, base + off, n)
            if not data:
                off += n
                continue
            arr = np.frombuffer(data, dtype=np.uint8)
            if len(arr) < len(needle):
                off += n
                continue
            # ★修复：滑动窗口精确匹配（原广播写法有 bug，导致全量 0 命中）
            windows = np.lib.stride_tricks.sliding_window_view(arr, len(needle))
            mask = (windows == probe).all(axis=1)
            for i in np.nonzero(mask)[0]:
                va = base + off + int(i)
                hits.append(va)
            off += n
    return hits


def dump_ctx(h, va, before=0x40, after=0x80):
    return rd(h, va - before, before + after)


def hexdump(data, base_va, highlight):
    lines = []
    for i in range(0, len(data), 16):
        row = data[i:i + 16]
        hexs = ' '.join(f'{b:02x}' for b in row)
        chars = ''.join(chr(b) if 32 <= b < 127 else '.' for b in row)
        va = base_va + i
        mark = ' <<<' if highlight[0] <= va < highlight[1] else ''
        lines.append(f'  {va:012x}  {hexs:<48} {chars}{mark}')
    return lines


def classify_around(h, va):
    """看命中周边：前 8 字节与后 8 字节，猜结构（TString 头? table 节点?）。"""
    ctx = rd(h, va - 0x20, 0x20)
    if len(ctx) != 0x20:
        return 'readfail'
    w = struct.unpack('<4Q', ctx)
    # TString 布局（pbread 实证）：+0x10 tt/标记, +0x18 len(size_t), +0x20 data
    # 若命中是 data 起点，则 va-0x18 应该是长度 12（暗言术：痛 = 17 字节? 算一下）
    ln = len(NEEDLE)
    # va-0x18 处若 == ln → 这是 Lua TString 的 data 区
    head = struct.unpack('<Q', rd(h, va - 0x18, 8))[0] if True else 0
    return f'headQ@-0x18={head} (len={ln}?)'


def main():
    ap = argparse.ArgumentParser(description='搜「暗言术：痛」字符串实例')
    ap.add_argument('-d', '--dump', type=int, default=0,
                    help='dump 前 N 个命中周边内存')
    ap.add_argument('--save', metavar='NAME', help='快照存为 NAME')
    ap.add_argument('--diff', metavar='NAME', help='与快照 NAME 差分')
    args = ap.parse_args()

    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    h = open_proc(pid)
    if not h:
        print('[FAIL] OpenProcess 失败')
        return 1
    print(f'[INFO] Wow pid={pid}  needle={NEEDLE.decode("utf-8")} '
          f'({len(NEEDLE)} 字节)')

    t0 = time.time()
    hits = find_needle(h)
    print(f'[扫描 {time.time()-t0:.1f}s] 命中 {len(hits)} 处')

    if not hits:
        print('  （0 处——检查：① 是否真在战斗且目标有痛 ② 编码是否 UTF-8）')
        return 2

    if args.diff:
        snapf = os.path.join(SNAP_DIR, f'{args.diff}.json')
        try:
            with open(snapf, encoding='utf-8') as f:
                old = set(json.load(f)['addrs'])
        except (OSError, ValueError, KeyError):
            print(f'[FAIL] 快照 {snapf} 不存在')
            return 1
        new = [a for a in hits if a not in old]
        gone = [a for a in old if a not in hits]
        print(f'\n[差分 vs {args.diff}] 新增 {len(new)}，消失 {len(gone)}')
        print('新增（这些实例是「挂上痛」后出现的 → 高度疑似目标 debuff 数据）:')
        for a in new[:20]:
            print(f'  {a:012x}')
        print(f'消失 {len(gone)} 处（前 5）: '
              + ', '.join(f'{a:012x}' for a in gone[:5]))
        if args.dump:
            for a in new[:args.dump]:
                print(f'\n=== 新增实例 {a:012x} 周边 ===')
                ctx = dump_ctx(h, a)
                for ln in hexdump(ctx, a - 0x40, (a, a + len(NEEDLE))):
                    print(ln)
        return 0

    if args.save:
        snapf = os.path.join(SNAP_DIR, f'{args.save}.json')
        with open(snapf, 'w', encoding='utf-8') as f:
            json.dump({'addrs': hits, 'ts': time.time()}, f)
        print(f'[快照已存] {len(hits)} 地址 → {snapf}')

    for a in hits[:12]:
        info = classify_around(h, a)
        print(f'  {a:012x}  {info}')

    if args.dump:
        for a in hits[:args.dump]:
            print(f'\n=== {a:012x} 周边（±0x40/0x80）===')
            ctx = dump_ctx(h, a)
            for ln in hexdump(ctx, a - 0x40, (a, a + len(NEEDLE))):
                print(ln)
    return 0


if __name__ == '__main__':
    sys.exit(main())
