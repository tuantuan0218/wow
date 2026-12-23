import json, urllib.request, hashlib, os, sys, ctypes

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 53934

buf = ctypes.create_string_buffer(4096)
lib = ctypes.CDLL('/usr/lib/libproc.dylib')
lib.proc_pidpath(os.getpid(), buf, 4096)
mypath = buf.value.decode()
auth = hashlib.sha256(mypath.encode()).hexdigest()
print('mypath=', mypath)
print('auth  =', auth)

body = json.dumps({
    'install_path': '/Applications',
    'game_dir': '/Applications/Battle.net.app',
    'selected_locale': 'zhCN',
    'finalized': True,
}).encode()
req = urllib.request.Request(
    'http://127.0.0.1:%d/install/battle.net' % PORT,
    data=body, method='POST',
    headers={'Authorization': auth, 'pid': str(os.getpid()),
             'Content-Type': 'application/json'})
try:
    r = urllib.request.urlopen(req, timeout=20)
    print('STATUS', r.status)
    print(r.read().decode())
except Exception as e:
    print('ERR', type(e).__name__, e)
    try:
        print(e.read().decode())
    except Exception:
        pass
