# -*- coding: utf-8 -*-
"""sio_keyhunt3.py — 单块判据全 dump 穷举（区间分片，无 Pool）

判据（纯 CBC 无 IV，布局已定案）：
    块1: P1 = D_k(C1) ^ C0   →  D_k(C1) == C0 ^ P1
    C1 = old[16:32], C0 = old[0:16], P1 = b'0DED4BC59C541311'
用法:
    python -X utf8 sio_keyhunt3.py --lo 0 --hi 54600000 --tag 0
每候选 1 次 AES-128 解密；命中即打印 KEY。
"""
import argparse
import os
import time

from Crypto.Cipher import AES

ROOT = os.path.dirname(os.path.abspath(__file__))
DUMP = os.path.join(ROOT, 'memdump_race/engine_full.dmp')
OLD = os.path.join(ROOT, 'memdump_race/setting_old_1332112.bin')

P1 = b'0DED4BC59C541311'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lo', type=int, required=True)
    ap.add_argument('--hi', type=int, required=True)
    ap.add_argument('--tag', default='x')
    a = ap.parse_args()
    old = open(OLD, 'rb').read()
    C0, C1 = old[0:16], old[16:32]
    E1 = bytes(x ^ y for x, y in zip(C0, P1))
    f = open(DUMP, 'rb')
    f.seek(a.lo)
    data = f.read(min(a.hi - a.lo + 16, len(open(DUMP, 'rb').read()) - a.lo))
    t0 = time.time()
    hits = 0
    last = time.time()
    for i in range(len(data) - 16):
        k = data[i:i + 16]
        if AES.new(k, AES.MODE_ECB).decrypt(C1) == E1:
            hits += 1
            print(f'KEY[{a.tag}]', k.hex(), 'at', hex(a.lo + i), flush=True)
        if time.time() - last > 20:
            print(f'progress[{a.tag}] {i}/{len(data)} {i / max(1, time.time() - t0):.0f}/s', flush=True)
            last = time.time()
    print(f'DONE[{a.tag}] scanned {len(data)} hits={hits} {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
