#!/usr/bin/env python3
"""pull_air_d.py — 艾尔→D: 归档拉取 lane（universe + 小目录）
断点续跑（.done 标记）+ 完整性验收（tar 全读）+ sha256 + MANIFEST 追加。
失败重试 3 次；串行执行；进度写 lane_d_log.txt。
"""
import subprocess, time, os, hashlib

SSH = r'D:\Git\usr\bin\ssh.exe'
ROOT = r'D:\tdsh\air_backup_20261223'
HOST = 'zhaozicheng@192.168.1.12'
LOG = os.path.join(ROOT, 'lane_d_log.txt')
MAN = os.path.join(ROOT, 'MANIFEST.md')
os.makedirs(ROOT, exist_ok=True)

TARGETS = [
    ('/Users/zhaozicheng/Downloads', '一个人的宇宙', 'universe_一个人的宇宙_2026.10录音.tar'),
    ('/Users/zhaozicheng', 'Documents', 'Documents.tar'),
    ('/Users/zhaozicheng', 'Pictures', 'Pictures.tar'),
    ('/Users/zhaozicheng', 'Movies', 'Movies.tar'),
    ('/Users/zhaozicheng', '.air_backup_staging', 'staging_logs.tar'),
    ('/Users/zhaozicheng', 'air_backup_task.md', 'air_backup_task.tar'),
]

def log(m):
    line = f'[{time.strftime("%m-%d %H:%M:%S")}] {m}'
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

for src, name, out in TARGETS:
    outp = os.path.join(ROOT, out)
    if os.path.exists(outp + '.done'):
        log(f'SKIP {out}（已完成）')
        continue
    ok = False
    for attempt in range(1, 4):
        t0 = time.time()
        log(f'PULL {name} -> {out}（第{attempt}次）')
        try:
            with open(outp, 'wb') as fo:
                p = subprocess.run(
                    [SSH, '-n', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new',
                     HOST, f"tar cf - -C {src} '{name}'"],
                    stdout=fo, stderr=subprocess.PIPE, timeout=8 * 3600)
        except subprocess.TimeoutExpired:
            log(f'TIMEOUT {name}')
            continue
        dt = time.time() - t0
        if p.returncode != 0:
            log(f'RC!=0 {name} rc={p.returncode} err={p.stderr[:300]}')
            time.sleep(20)
            continue
        vt = subprocess.run(['tar', '-tf', outp], capture_output=True)
        n = len(vt.stdout.splitlines()) if vt.returncode == 0 else -1
        if vt.returncode != 0:
            log(f'TAR_VERIFY_FAIL {name}（重试）')
            time.sleep(20)
            continue
        h = hashlib.sha256()
        with open(outp, 'rb') as f:
            for c in iter(lambda: f.read(1 << 22), b''):
                h.update(c)
        size = os.path.getsize(outp)
        with open(outp + '.done', 'w') as f:
            f.write('ok')
        sp = size / 1048576 / dt if dt else 0
        log(f'OK {out} size={size}B {dt:.0f}s {sp:.1f}MB/s entries={n} sha={h.hexdigest()[:16]}…')
        if not os.path.exists(MAN):
            with open(MAN, 'a', encoding='utf-8') as f:
                f.write('# 艾尔→D: 归档清单（tar 全读验收 + sha256）\n\n| 文件 | 字节数 | SHA256 | 验证 |\n|---|---|---|---|\n')
        with open(MAN, 'a', encoding='utf-8') as f:
            f.write(f'| {out} | {size} | {h.hexdigest()} | tar全读✓ {n}条 |\n')
        ok = True
        break
    if not ok:
        log(f'GIVEUP {out}')
log('LANE_D_ALL_DONE')
