# -*- coding: utf-8 -*-
# _cast_test.py — 一键施法测试链：等进世界 → arm → 换发槽 → CastSpellByID(arg)
# 用法: python _cast_test.py <pid> [法术ID=1006] [秒=3]
import sys, time, json, struct, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = int(sys.argv[1])
SPELL = int(sys.argv[2]) if len(sys.argv) > 2 else 1006
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0

src = open('flash_tap.py', encoding='utf-8').read()
head = src.split('L = find_L()')[0]
ns = {'__name__': 'ftx'}
exec(head, ns)

def in_world():
    try:
        L = ns['find_L']()
        if not L:
            return None
        ns['L'] = L
        return L if ns['walk_gt_all'](b'CastSpellByID') else None
    except Exception:
        return None

L = None
deadline = time.time() + 600
while time.time() < deadline and not L:
    L = in_world()
    if not L:
        time.sleep(15)
assert L, '10 分钟内未进世界'
print(f'[+] 已进世界 L={L:#x}')
ns['L'] = L
q = ns['q']; wpq = ns['wpq']; rd = ns['rd']

# 清 stale 状态并 arm（借用 flash_tap.py 的 arm 逻辑——直接 subprocess 最稳）
import subprocess
if os.path.exists('flash_tap_state.json'):
    os.remove('flash_tap_state.json')
r = subprocess.run([sys.executable, 'flash_tap.py', str(PID), 'arm'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
print(r.stdout.strip()[-200:])
assert 'arm 完成' in r.stdout, 'arm 失败'

st = json.load(open('flash_tap_state.json'))
cb = st['code_page'] + 0x200
cnt = lambda: q(cb)

# 换发槽扫描
gt = q(L + 0x90)
node = q(gt, 0x28)
slots = {}
for i in range(1 << 18):
    nk = node + i * 48
    kptr = q(nk, 24)
    if not (0x100000000 < kptr < 0x800000000000):
        continue
    if ns['b1'](kptr + 0x10) not in (4, 20):
        continue
    nb = rd(kptr + 0x20, 32)
    nm = nb.split(b'\x00')[0]
    if nm in (b'PBTAP_FN', b'PBTAP_ARG'):
        slots[nm] = nk
assert len(slots) == 2, f'槽位缺失: {list(slots)}'
cands = ns['walk_gt_all'](b'CastSpellByID')
tgt = [v for v, cf in cands if cf - ns['BASE'] == 0x6965e0][0]
argbits = struct.unpack('<Q', struct.pack('<d', float(SPELL)))[0]
print(f'[+] 换发 CastSpellByID({SPELL}) {DUR}s …')
c0 = cnt()
wpq(slots[b'PBTAP_FN'], tgt)
wpq(slots[b'PBTAP_FN'] + 8, 6)
wpq(slots[b'PBTAP_ARG'], argbits)
wpq(slots[b'PBTAP_ARG'] + 8, 3)
time.sleep(DUR)
wpq(slots[b'PBTAP_FN'], 0)
wpq(slots[b'PBTAP_FN'] + 8, 0)
wpq(slots[b'PBTAP_ARG'], 0)
wpq(slots[b'PBTAP_ARG'] + 8, 1)
print(f'[+] 槽位已清；哨兵计数增量 {cnt()-c0}')
print('[done] 看游戏：施法动作 / [FTD-ERR] / buff 刷新')
