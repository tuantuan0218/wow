import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
print('=== SendChatMessage 周围字符串（确认是位置参数还是 params 表）===')
for m in list(re.finditer(rb'C_ChatInfo\.SendChatMessage', data))[:3]:
    s=max(0,m.start()-300); e=min(len(data), m.end()+500)
    print(''.join(chr(b) if 32<=b<127 else '.' for b in data[s:e]))
    print('-'*60)
print('=== 全局 SendChatMessage（非 C_ChatInfo）是否存在 Lua 全局 ===')
print('  "SendChatMessage" 总数:', data.count(b'SendChatMessage'))
print('  "C_ChatInfo.SendChatMessage" 次数:', data.count(b'C_ChatInfo.SendChatMessage'))
