# B_dump3.py — dump chunk-NTRLNFQR + list out/host files + grep whole asar for capture_app
import struct, json

ASAR = '/Applications/ZCode.app/Contents/Resources/app.asar'
f = open(ASAR, 'rb')
size1 = struct.unpack('<I', f.read(4))[0]
size2 = struct.unpack('<I', f.read(4))[0]
size3 = struct.unpack('<I', f.read(4))[0]
json_size = struct.unpack('<I', f.read(4))[0]
header = f.read(json_size)
data_offset = 8 + size2
tree = json.loads(header.decode('utf-8', 'replace'))

NEEDLES = ['capture_app', 'screen_capture_probe', 'brokerExchange']
hits = []
host_files = []

def walk(node, prefix):
    if 'files' in node:
        for name, child in node['files'].items():
            walk(child, prefix + '/' + name if prefix else name)
    elif 'offset' in node:
        p = prefix
        sz = node.get('size', 0)
        if p.startswith('out/host/') and (p.endswith('.js') or p.endswith('.cjs')):
            host_files.append((p, sz))
        if sz > 8_000_000 or not p.endswith(('.js', '.cjs', '.mjs')):
            return
        f.seek(data_offset + int(node['offset']))
        text = f.read(sz).decode('utf-8', 'replace')
        cnt = sum(text.count(n) for n in NEEDLES)
        if cnt:
            hits.append((p, sz, cnt, text))
            if 'chunk-NTRLNFQR' in p:
                open('/tmp/host_chunkN.js', 'w').write(text)
                print('dumped chunk-NTRLNFQR.js', sz)

walk(tree, '')
print('-- out/host js files:')
for p, sz in sorted(host_files):
    print('   ', sz, p)
print('-- needle hits:')
for p, sz, cnt, text in sorted(hits, key=lambda h: -h[2]):
    print(f'   {cnt:4d}  {sz:9d}  {p}')
# save the top hit file for later inspection
if hits:
    hits.sort(key=lambda h: -h[2])
    top = hits[0]
    open('/tmp/top_hit.js', 'w').write(top[3])
    print('top:', top[0], top[2])
