#!/usr/bin/env python3
"""verify_legacy_six.py — 老六项（艾尔迁移批次）最终哈希复扫，对入档基线。
树2/批2/分轨/三zip，全部 PASS 才输出 ALL_PASS。
"""
import hashlib

ITEMS = [
    ('树林2',      r'J:\Apple Mac Air 的备份\工程批次1\再见金黄色的树林2.tar.gz', '91648d0c106136ccd67c4deb49acd3d2d1aa306061e775c012f8f69a0c975073'),
    ('批次2',      r'J:\AirBackup\批次2_敕勒歌_breakoff_沙丘_执念_温州面馆.tar.gz', 'f8b1f3f6daeb582e471f8d0382fa237b3faf817aaf82773d7372282ccb136d69'),
    ('超长12分轨', r'J:\Apple Mac Air 的备份\分轨\超长12分轨.tar.gz.stream',       '5956237a8f63fd5d2865117c8bbd3d6c27171cf4769958985f210a9b830eaf97'),
    ('超长12zip',  r'J:\Apple Mac Air 的备份\zip残留\超长12.zip.stream',           '20d07afe21fe41882515b827c5be7597eb456d93f63eb511a681a974cfb506ae'),
    ('大切口zip',  r'J:\Apple Mac Air 的备份\zip残留\大切口.zip.stream',           '1260bce4c0b9e25ce8aacce02822f477165f37b5c22836ae541376b60909090b'),
    ('科幻后摇zip',r'J:\Apple Mac Air 的备份\zip残留\科幻后摇.zip.stream',         '722cc638a7b99dc1964d6ab3a14acdae1dec4f0675266024d6d89378e33741d2'),
]

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''):
            h.update(c)
    return h.hexdigest()

all_ok = True
for name, path, expect in ITEMS:
    try:
        h = sha256(path)
        ok = (h == expect)
    except OSError as e:
        h, ok = f'ERR:{e}', False
    all_ok &= ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {h[:16]}…")
print('ALL_PASS' if all_ok else 'HAS_FAIL')
