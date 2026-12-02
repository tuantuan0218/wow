"""probe 进程 vs 独立进程差异诊断：poll_once 返回什么。"""
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')
import buffprobe_live as bl
from pbread import GlobalReader
from bp_tape import wow_pid

pid = wow_pid()
gr = GlobalReader(pid)
for i in range(4):
    rec, gt = bl.poll_once(gr, None)
    if rec is None:
        print(i, 'rec=None')
    else:
        print(i, 'src=%s ver=%s err=%r seen=%r healthy=%s fresh=%s gt=%s'
              % (rec.get('src'), rec.get('ver'), rec.get('err'),
                 rec.get('seen'), rec.get('healthy'), rec.get('fresh'),
                 rec.get('gt')))
        print('   tf=%s atk=%s enm=%s frd=%s ht=%s'
              % (rec.get('tfilter'), rec.get('atk'), rec.get('enm'),
                 rec.get('frd'), rec.get('has_target')))
    time.sleep(0.3)

print('\n--- 进程 pid 检查 ---')
import os
print('probe pid file:', open(r'D:\tdsh\wow\tools\buffprobe.pid').read().strip())
print('me:', os.getpid())
