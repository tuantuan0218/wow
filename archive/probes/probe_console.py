import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
i = data.find(b'WowClient_ConsoleCommands.cpp')
s=max(0,i-6000); e=min(len(data), i+6000)
blob=data[s:e]
# extract printable strings
strs=re.findall(rb'[ -~]{4,120}', blob)
print('=== ConsoleCommands.cpp 区域内的命令名（前 90 条）===')
for x in strs[:90]:
    print('  ', x.decode('latin1'))
