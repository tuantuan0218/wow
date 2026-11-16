import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
for pat in [b'GetURLIndexAndLoadURL', b'PhotoSharingAuthURL', b'ExternalEventURL', b'C_PhotoSharing']:
    print('='*72); print('PATTERN:', pat.decode())
    hits=list(re.finditer(re.escape(pat), data))
    print('  count:', len(hits))
    for m in hits[:5]:
        s=max(0,m.start()-100); e=min(len(data), m.end()+140)
        txt=''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e])
        print(f'  @0x{m.start():08x} {txt}')
