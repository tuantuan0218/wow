import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
def ctx(pat, before=60, after=90, limit=10, label=None):
    print('='*72); print('PATTERN:', label or pat)
    for m in list(re.finditer(re.escape(pat), data, re.I))[:limit]:
        s=max(0,m.start()-before); e=min(len(data), m.end()+after)
        txt=''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e])
        print(f'  @0x{m.start():08x} {txt}')
for pat in [b'C_ExternalEventURL', b'LaunchURL(', b'not available in-game', b'CreateSocket', b'OpenSocket', b'socket_', b'sockets']:
    ctx(pat, limit=6)
