import re, json
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()

def find_usage(name):
    """Find 'Usage: ...' docstring for a Lua-callable name."""
    pat = re.escape(name.encode()) + rb'[\x00-\x20]{0,8}Usage:'
    out=[]
    for m in re.finditer(pat, data):
        s=m.start(); e=min(len(data), m.end()+200)
        txt=''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e])
        out.append(txt)
    # also reverse form: Usage: ... name
    for m in re.finditer(rb'Usage: [^\x00]{0,160}'+re.escape(name.encode()), data):
        s=m.start(); e=min(len(data), m.end()+20)
        txt=''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e])
        out.append(txt)
    return out

cands = ['C_ExternalEventURL','C_PhotoSharing','C_Browser','LaunchURL','C_EncodingUtil',
         'C_Log','ConsoleExec','C_ChatInfo','C_Secrets','C_Widget','C_Texture']
for c in cands:
    print('#'*72); print('##', c)
    hits = find_usage(c)
    if not hits: print('   (no Usage doc)')
    for h in hits[:4]: print('   ', h[:190])
print()
print('='*72)
print('## LaunchURL 附近完整字符串簇')
i = data.find(b'LaunchURL not available in-game')
s=max(0,i-300); e=min(len(data), i+400)
print(''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e]))
