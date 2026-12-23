import json, urllib.request, urllib.error, hashlib, os, sys

PORT = sys.argv[1] if len(sys.argv) > 1 else '53934'
SETUP_PID = sys.argv[2] if len(sys.argv) > 2 else ''
SESSION = sys.argv[3] if len(sys.argv) > 3 else ''
BASE = 'http://127.0.0.1:%s' % PORT
INNER = '/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app/Contents/MacOS/Battle.net-Setup'
BUNDLE = '/Users/Shared/Battle.net/Setup/bna/Battle.net-Setup.app'
AGENTBIN = '/Users/Shared/Battle.net/Agent/Agent.9922/Agent.app/Contents/MacOS/Agent'

def h64(s):
    return hashlib.sha256(s.encode()).hexdigest()

def probe(name, headers):
    r = urllib.request.Request(BASE + '/agent', method='GET', headers=headers)
    try:
        resp = urllib.request.urlopen(r, timeout=8)
        print(f'{name}: {resp.status} OK {resp.read().decode()[:80]}')
        return True
    except urllib.error.HTTPError as e:
        print(f'{name}: HTTP {e.code}')
    except Exception as e:
        print(f'{name}: ERR {type(e).__name__}')
    return False

probe('inner+pid', {'Authorization': h64(INNER), 'pid': SETUP_PID})
probe('bundle+pid', {'Authorization': h64(BUNDLE), 'pid': SETUP_PID})
probe('inner-nopid', {'Authorization': h64(INNER)})
probe('session-auth', {'Authorization': SESSION, 'pid': SETUP_PID})
probe('session-hdr', {'session': SESSION, 'pid': SETUP_PID})
probe('agentbin', {'Authorization': h64(AGENTBIN), 'pid': SETUP_PID})
