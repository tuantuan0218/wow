#!/usr/bin/env python3
"""verify_buckets.py — chain2 完成后的总验收（在推流结束后跑，链路空闲 ssh 才快）：
1. 经 ssh 拉取 Mac 侧六个桶的 .sha 基线 + staging 文件字节 + 链日志尾部
2. 对 J:/AirBackup/b20261223/ 每个桶：存在性 / 字节对齐 / sha256 对基线 / tar -tzf 全读
3. 输出验收表 + 写 J:/AirBackup/b20261223/VERIFY_REPORT.md
用法: python verify_buckets.py
"""
import datetime
import hashlib
import os
import subprocess

SSH = r'C:\Windows\System32\OpenSSH\ssh.exe'
HOST = 'zhaozicheng@192.168.1.12'
DEST = r'J:\AirBackup\b20261223'
BUCKETS = {
    'b1': 'b1_universe.tar.gz',
    'b5': 'b5_downloads_rest.tar.gz',
    'b0': 'b0_misc.tar.gz',
    'b2': 'b2_music_logic.tar.gz',
    'b3': 'b3_desktop_rest.tar.gz',
    'b4': 'b4_pgm.tar.gz',
}

# current.md 静态期望字节数（第三重校验，防远端基线失真）
EXPECTED = {'b0': 410041742, 'b5': 1875650556, 'b1': 7100964957,   # b1: 12-25 重压缩后实际基线（旧值 7100969647 已废）
            'b2': 11274760305, 'b3': 8282846746, 'b4': 14462861548}

def ssh_out(cmd, timeout=90):
    p = subprocess.run([SSH, '-n', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new',
                        '-o', 'ConnectTimeout=15', HOST, cmd], capture_output=True, timeout=timeout, check=False)
    return p.stdout.decode('utf-8', 'replace'), p.returncode

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''):
            h.update(c)
    return h.hexdigest()

rows, all_ok = [], True
remote_shas, rc = ssh_out('cat ' + ' '.join(f'/Users/zhaozicheng/.air_backup_staging/{b}.sha' for b in BUCKETS) + ' 2>/dev/null')
remote_stat, _ = ssh_out('stat -f%z ' + ' '.join(f'/Users/zhaozicheng/.air_backup_staging/{f}' for f in BUCKETS.values()) + ' 2>/dev/null')
chain_tail, _ = ssh_out('tail -12 /Users/zhaozicheng/.air_backup_staging/airbak_chain.log')

# 前置：远端基线不可达时直接报错退出，不产生误导性 FAIL 报告
if not remote_stat.strip():
    print('REMOTE_UNREACHABLE: 拿不到 staging 基线（艾尔 ssh 不通/带宽满）。勿在链高峰期跑验收。')
    raise SystemExit(2)
if len([x for x in remote_shas.splitlines() if len(x.split()) == 2]) < 6:
    print('REMOTE_BASELINE_INCOMPLETE: .sha 基线不全（<6 行），退出。')
    raise SystemExit(2)

# 解析基线
base_sha, base_size = {}, {}
for line in remote_shas.splitlines():
    parts = line.split()
    if len(parts) == 2:
        name = os.path.basename(parts[1])
        for b, f in BUCKETS.items():
            if f in name:
                base_sha[b] = parts[0]
sz_lines = [x for x in remote_stat.splitlines() if x.strip().isdigit()]
for (b, f), sz in zip(BUCKETS.items(), sz_lines):
    base_size[b] = int(sz)

for b, f in BUCKETS.items():
    p = os.path.join(DEST, f)
    if not os.path.exists(p):
        rows.append((b, f, '缺失', '-', '-', '-')); all_ok = False; continue
    size = os.path.getsize(p)
    h = sha256(p)
    vt = subprocess.run(['tar', '-tzf', p], capture_output=True, check=False)
    n = len(vt.stdout.splitlines()) if vt.returncode == 0 else -1
    ok_size = (b in base_size and size == base_size[b])
    ok_static = (EXPECTED.get(b) == size)
    ok_sha = (b in base_sha and h == base_sha[b])
    ok_tar = vt.returncode == 0
    verdict = 'PASS' if (ok_size and ok_sha and ok_tar and ok_static) else 'FAIL'
    if verdict == 'FAIL': all_ok = False
    rows.append((b, f, verdict, f'{size}/{base_size.get(b, "?")}', f'sha{"✓" if ok_sha else "✗"}静{"✓" if ok_static else "✗"}', f'tar✓{n}条' if ok_tar else 'tar✗'))

print(f"===== 验收 {datetime.datetime.now():%m-%d %H:%M} =====")
print('{:<4}{:<28}{:<6}{:<22}{:<8}{}'.format('桶', '文件', '判定', '字节(本/远)', '哈希', 'tar全读'))
for r in rows:
    print(f"{r[0]:<4}{r[1]:<28}{r[2]:<6}{r[3]:<22}{r[4]:<8}{r[5]}")
print(f"\n总判定: {'ALL_PASS ✅ 可以清艾尔' if all_ok else 'HAS_FAIL ❌ 见上'}")
print('--- Mac 链日志尾部 ---'); print(chain_tail)

with open(os.path.join(DEST, 'VERIFY_REPORT.md'), 'w', encoding='utf-8') as fh:
    fh.write(f"# 验收报告 {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n总判定: {'ALL_PASS' if all_ok else 'HAS_FAIL'}\n\n")
    fh.write("| 桶 | 文件 | 判定 | 字节(本/远) | sha | tar |\n|---|---|---|---|---|---|\n")
    for r in rows:
        fh.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |\n")
    fh.write(f"\n```\n{chain_tail}\n```\n")
print('报告已写 VERIFY_REPORT.md')
