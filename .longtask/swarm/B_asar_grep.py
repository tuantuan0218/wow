# asar_grep.py — parse app.asar, find files mentioning the CUA broker protocol
import struct, json, re, io

ASAR = '/Applications/ZCode.app/Contents/Resources/app.asar'
OUT = '/tmp/asar_hits.txt'
NEEDLES = ['zcode-cua', 'broker.sock', 'computer-use', 'ghost-cursor', 'pip-mode', 'captureWindowScreenshot']

f = open(ASAR, 'rb')
size1 = struct.unpack('<I', f.read(4))[0]
size2 = struct.unpack('<I', f.read(4))[0]
size3 = struct.unpack('<I', f.read(4))[0]
json_size = struct.unpack('<I', f.read(4))[0]
header = f.read(json_size)
data_offset = 8 + size2
print('hdr u32s:', size1, size2, size3, json_size, 'json starts:', header[:1])
tree = json.loads(header.decode('utf-8', 'replace'))

hits = []  # (path, size, offset, needle_count)
def walk(node, prefix):
    if 'files' in node:
        for name, child in node['files'].items():
            walk(child, prefix + '/' + name if prefix else name)
    elif 'offset' in node:
        sz = node.get('size', 0)
        if sz > 6_000_000:
            return
        p = prefix
        if not (p.endswith('.js') or p.endswith('.cjs') or p.endswith('.mjs')):
            return
        f.seek(data_offset + int(node['offset']))
        data = f.read(sz)
        text = data.decode('utf-8', 'replace')
        cnt = sum(text.count(n) for n in NEEDLES)
        if cnt:
            hits.append((p, sz, node['offset'], cnt, text))

walk(tree, '')
hits.sort(key=lambda h: -h[3])
print('total hit files:', len(hits))
for p, sz, off, cnt, _ in hits[:20]:
    print(f'{cnt:5d}  {sz:9d}  {p}')

with io.open(OUT, 'w', encoding='utf-8') as o:
    for p, sz, off, cnt, text in hits:
        o.write('=' * 20 + ' FILE ' + p + f' (size={sz})\n')
        lines = text.split('\n')
        for i, ln in enumerate(lines):
            if any(n in ln for n in NEEDLES):
                s = max(0, i - 3)
                e = min(len(lines), i + 4)
                o.write(f'---- line {i}\n')
                for j in range(s, e):
                    o.write(f'{j:6d}| {lines[j][:300]}\n')
print('detail written to', OUT)
