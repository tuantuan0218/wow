import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
print('=== 控制台命令里会写文件的（Logs/ 或 .csv/.txt/.log 目标）===')
seen=set()
for m in re.finditer(rb'(?:Logs/[ -~]{2,60}|[ -~]{3,40}\.csv|[A-Z][A-Za-z]{3,30}Log)', data):
    t=m.group(0).decode('latin1')
    if t not in seen:
        seen.add(t)
        s=max(0,m.start()-90)
        pre=''.join(chr(b) if 32<=b<127 else '.' for b in data[s:m.start()])
        print(f'  @0x{m.start():08x}  [{pre[-70:]}] -> {t}')
