# asar_dump.py — extract chosen asar files to /tmp and print protocol context windows
import struct, json, sys

ASAR = '/Applications/ZCode.app/Contents/Resources/app.asar'
WANT = {
    'out/host/index.js': '/tmp/host_index.js',
    'out/main/chunk-DREVA5LZ.js': '/tmp/main_chunk.js',
    'out/scheduler/index.js': '/tmp/scheduler_index.js',
}

f = open(ASAR, 'rb')
size1 = struct.unpack('<I', f.read(4))[0]
size2 = struct.unpack('<I', f.read(4))[0]
size3 = struct.unpack('<I', f.read(4))[0]
json_size = struct.unpack('<I', f.read(4))[0]
header = f.read(json_size)
data_offset = 8 + size2
tree = json.loads(header.decode('utf-8', 'replace'))

found = {}
def walk(node, prefix):
    if 'files' in node:
        for name, child in node['files'].items():
            walk(child, prefix + '/' + name if prefix else name)
    elif 'offset' in node:
        if prefix in WANT:
            found[prefix] = node

walk(tree, '')
for p, node in found.items():
    f.seek(data_offset + int(node['offset']))
    data = f.read(node['size'])
    open(WANT[p], 'wb').write(data)
    print('dumped', p, node['size'], '->', WANT[p])

# context windows
def ctx(path, needle, width=260, maxhits=6):
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError as e:
        print('!!', path, e)
        return
    print(f'== {path} :: {needle} ({t.count(needle)} hits)')
    start = 0
    shown = 0
    while shown < maxhits:
        i = t.find(needle, start)
        if i < 0:
            break
        lo = max(0, i - width)
        hi = min(len(t), i + width)
        print('  ...' + t[lo:hi].replace('\n', '\\n') + '...')
        print('  ---')
        start = i + len(needle)
        shown += 1

for needle in ['authenticateParams', 'clientApiVersion', 'claimOwner', 'method:"screenshot',
               'screenshot', 'takeScreenshot', 'method:"capture']:
    ctx('/tmp/host_index.js', needle)
