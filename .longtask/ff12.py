import json, urllib.request, urllib.error, hashlib, os, sys, ctypes

PORT = sys.argv[1] if len(sys.argv) > 1 else '53934'
BASE = 'http://127.0.0.1:%s' % PORT

buf = ctypes.create_string_buffer(4096)
ctypes.CDLL('/usr/lib/libproc.dylib').proc_pidpath(os.getpid(), buf, 4096)
mypath = buf.value.decode()
auth_self = hashlib.sha256(mypath.encode()).hexdigest()
auth_stub = hashlib.sha256('/usr/bin/python3'.encode()).hexdigest()
pid = str(os.getpid())
print('self path:', mypath)
print('auth_self:', auth_self[:16], 'auth_stub:', auth_stub[:16], 'pid:', pid)

def probe(name, headers):
    r = urllib.request.Request(BASE + '/agent', method='GET', headers=headers)
    try:
        resp = urllib.request.urlopen(r, timeout=10)
        print(f'{name}: {resp.status} {resp.read().decode()[:120]}')
    except urllib.error.HTTPError as e:
        print(f'{name}: HTTP {e.code} {e.read().decode()[:100]}')
    except Exception as e:
        print(f'{name}: ERR {type(e).__name__} {e}')

probe('a-nohdr', {})
probe('b-self', {'Authorization': auth_self, 'pid': pid})
probe('c-stub', {'Authorization': auth_stub, 'pid': pid})
probe('d-pidonly', {'pid': pid})
probe('e-selfnopid', {'Authorization': auth_self})
