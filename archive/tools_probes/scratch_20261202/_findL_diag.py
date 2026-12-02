"""深挖：为何进程内 reader 读不到 BPState，而独立进程可以。

关键怀疑：find_L() 在 /reload 后返回【旧 Lua state】的 L，
而 BPState 在新 state 里 → read 拿到 None。
"""
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow')
sys.path.insert(0, r'D:\tdsh\wow\tools')
from pbread import GlobalReader
from bp_tape import wow_pid

pid = wow_pid()
gr = GlobalReader(pid)
print('首建 L =', hex(gr.L) if gr.L else None)
print('BPState 首读 =', repr((gr.read_string('BPState') or '')[:40]))

for i in range(5):
    time.sleep(0.5)
    L_before = gr.L
    ok = gr.refresh()
    print('refresh#%d ok=%s L: %s -> %s' % (
        i, ok,
        hex(L_before) if L_before else None,
        hex(gr.L) if gr.L else None))
    print('   BPState =', repr((gr.read_string('BPState') or '')[:40]))

print('\n--- tables() 对比 ---')
for name, addr in gr.tables():
    print('  %-12s %s' % (name, hex(addr) if addr else None))
