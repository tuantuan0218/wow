import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
for pat in [b'LoadURLIndex', b'VisitPromotionURL', b'NavigateHome']:
    print('='*72); print('PATTERN:', pat.decode(), 'count=', len(list(re.finditer(re.escape(pat), data))))
    for m in list(re.finditer(re.escape(pat), data))[:4]:
        s=max(0,m.start()-200); e=min(len(data), m.end()+240)
        print('  ',''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e]))
