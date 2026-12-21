import socket, struct, sys
HOST, PORT = '192.168.1.12', 5900
s = socket.create_connection((HOST, PORT), timeout=8)
ver = s.recv(12)
print('RFB version:', ver)
s.sendall(b'RFB 003.008\n')
n = s.recv(1)
ntypes = n[0]
types = s.recv(ntypes) if ntypes else b''
print('security types:', list(types))
NAMES = {0:'Invalid',1:'None',2:'VNC password',5:'RA2',6:'RA2ne',16:'Tight',18:'TLS',19:'VeNCrypt',30:'Apple ARD',35:'MSLogonII'}
print('meaning:', [NAMES.get(t, f'unk{t}') for t in types])
s.close()
