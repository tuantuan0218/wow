# -*- coding: utf-8 -*-
# cast_probe.py — 施法 + 即时连拍抓 UI 错误文本（诊断 stage=0x20 抛错原因）
# 用法: python cast_probe.py <pid> [spellId=1006] [张数=4]
import subprocess, sys, time, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
PID = sys.argv[1]
SPELL = sys.argv[2] if len(sys.argv) > 2 else '1006'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 4
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from PIL import Image

def snap(tag):
    subprocess.run([sys.executable, os.path.join(HERE, 'shot_wow.py')],
                   capture_output=True, timeout=60)
    raw = os.path.join(ROOT, '_login_check.png')  # BMP 字节
    try:
        Image.open(raw).save(os.path.join(ROOT, f'_{tag}.png'))
    except Exception as e:
        print('[!] 转换失败:', e)

print('=== 施法前基线 ===')
snap('castp_before')
p = subprocess.run([sys.executable, os.path.join(HERE, 'unlocker.py'), PID, 'cast', SPELL, '--force'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
tail = '\n'.join((p.stdout or '').strip().splitlines()[-6:])
print(tail)
print('=== 施法后连拍 ===')
for i in range(N):
    snap(f'castp_after{i}')
    time.sleep(0.35)
print('[done] 连拍 %d 张（_castp_before/_castp_after0..%d）' % (N, N - 1))
