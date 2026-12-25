# B_ctxgrep.py — context windows for needles across dumped files
import sys

def ctx(path, needle, width=300, maxhits=8):
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError as e:
        print('!!', path, e)
        return
    n = t.count(needle)
    if not n:
        return
    print(f'== {path} :: {needle} ({n} hits)')
    start = 0
    for _ in range(min(maxhits, n)):
        i = t.find(needle, start)
        lo, hi = max(0, i - width), min(len(t), i + width)
        print('  ...' + t[lo:hi].replace('\n', '\\n') + '...')
        print('  ---')
        start = i + len(needle)

files = sys.argv[1].split(',')
needles = sys.argv[2].split('|')
for p in files:
    for n in needles:
        ctx(p, n)
