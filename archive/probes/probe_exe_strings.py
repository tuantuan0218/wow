import re, sys, io
p = r'D:\World of Warcraft\_forever_\Wow.exe'
data = open(p,'rb').read()
print('size', len(data))
low = data.lower()
pats = [b'socket', b'httppost', b'httpget', b'httprequest', b'curl_', b'winhttp', b'wininet', b'websocket', b'urlopen', b'c_browser', b'launchurl', b'c_externaleventurl']
for pat in pats:
    n = low.count(pat)
    print(f'{pat.decode():22s} {n}')
