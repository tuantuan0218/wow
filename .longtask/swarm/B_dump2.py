# B_dump2.py — dump host chunk with callBrokerMethod + extract full method list
import struct, json

ASAR = '/Applications/ZCode.app/Contents/Resources/app.asar'
WANT = {'out/host/chunk-5IDO7J4H.js': '/tmp/host_chunk5.js'}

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
    open(WANT[p], 'wb').write(f.read(node['size']))
    print('dumped', p, node['size'])

t = open('/tmp/host_index.js', encoding='utf-8', errors='replace').read()
i = t.find('broker_info')
print('== FULL METHOD LIST ==')
print(t[i-100:i+1600])
