import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
# All Lua-callable functions that take a URL-ish argument
print('=== Usage 文档里含 url/URL 的函数 ===')
seen=set()
for m in re.finditer(rb'Usage: [^\x00]{0,180}', data):
    s=m.group(0).decode('latin1')
    if re.search(r'url|URL', s) and s not in seen:
        seen.add(s); print(f'  @0x{m.start():08x} {s[:170]}')
print()
print('=== SetURLTexture 上下文 ===')
for pat in [b'SetURLTexture', b'AddAllowedURL', b'allow list', b'allowedURL']:
    print('---', pat.decode())
    for m in list(re.finditer(re.escape(pat), data))[:3]:
        s=max(0,m.start()-130); e=min(len(data), m.end()+160)
        print('   ',''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e]))
