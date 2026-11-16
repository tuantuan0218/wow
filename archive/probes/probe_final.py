import re
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
print('=== 最终复核：Lua 侧是否暴露 os/io/socket 全局 ===')
for name in [b'os.execute', b'os.remove', b'os.rename', b'os.getenv',
             b'io.write', b'io.open', b'io.read',
             b'socket.tcp', b'socket.connect', b'http.request',
             b'require(', b'loadfile', b'dofile', b'package.loaded']:
    print(f'  {name.decode():16s} {data.count(name)}')
print()
print('=== 对照：确证存在的 Lua 全局函数（同名计数应 >0）===')
for name in [b'PlaySound', b'UnitAffectingCombat', b'GetTime', b'strsplit']:
    print(f'  {name.decode():20s} {data.count(name)}')
