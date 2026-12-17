"""诊断：probe 的 reader 为什么读不到 BPState（独立 reader 能读到）。"""
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')
from pbread import GlobalReader
from bp_tape import wow_pid

pid = wow_pid()
gr = GlobalReader(pid)
print('L =', hex(gr.L) if gr.L else None)
for attempt in range(3):
    v = gr.read('BPState')
    s = gr.read_string('BPState')
    print(f'try{attempt}: read={v} str={s!r} cache_keys={list(gr._cache)[:6]}')
    time.sleep(0.6)

print('\n--- 清缓存后再读 ---')
gr._cache.clear()
print('read=', gr.read('BPState'), 'str=', repr(gr.read_string('BPState')))

print('\n--- 与 probe 同款：fresh GlobalReader + poll_once ---')
import buffprobe_live as bl
gr2 = GlobalReader(pid)
rec, gt = bl.poll_once(gr2, None)
print('src=', rec and rec.get('src'), 'ver=', rec and rec.get('ver'))
print('frd=', rec and rec.get('frd'), 'atk=', rec and rec.get('atk'))
