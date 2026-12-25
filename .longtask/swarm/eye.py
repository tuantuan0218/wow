#!/usr/bin/env python3
# eye.py — minimal client for the ZCode CUA helper broker (newline-delimited JSON-RPC)
# Protocol (from ZCode app.asar out/host/chunk-NTRLNFQR.js):
#   connect unix socket -> (optional) {"id":0,"method":"authenticate","params":{}}\n
#   -> {"id":N,"method":M,"params":P}\n -> newline JSON {"ok":true,"result":...}
import socket, json, sys, base64, time

SOCK = '/tmp/zcode-cua-501/broker.sock'

def exchange(sock_path, method, params, timeout=30.0, do_auth=True):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(sock_path)
    buf = b''
    def readline():
        nonlocal buf
        while b'\n' not in buf:
            chunk = s.recv(1 << 16)
            if not chunk:
                raise IOError('closed: ' + repr(buf[-200:]))
            buf += chunk
        line, buf = buf.split(b'\n', 1)
        return line
    if do_auth:
        s.sendall(json.dumps({'id': 0, 'method': 'authenticate', 'params': {}}).encode() + b'\n')
        first = json.loads(readline())
        if first.get('ok') is not True:
            raise RuntimeError('auth rejected: ' + json.dumps(first)[:500])
    s.sendall(json.dumps({'id': 1, 'method': method, 'params': params}).encode() + b'\n')
    resp = json.loads(readline())
    s.close()
    return resp

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'info'
    sock = sys.argv[2] if len(sys.argv) > 2 else SOCK
    try:
        if cmd == 'info':
            r = exchange(sock, 'broker_info', {}, timeout=8)
        elif cmd == 'noauth':
            r = exchange(sock, 'broker_info', {}, timeout=8, do_auth=False)
        elif cmd == 'perm':
            r = exchange(sock, 'permission_status', {}, timeout=10)
        elif cmd == 'scstatus':
            r = exchange(sock, 'screen_capture_status', {}, timeout=10)
        elif cmd == 'probe':
            r = exchange(sock, 'screen_capture_probe', {}, timeout=15)
        elif cmd == 'apps':
            r = exchange(sock, 'list_applications', {}, timeout=15)
        elif cmd == 'windows':
            bid = sys.argv[3] if len(sys.argv) > 3 else 'com.blizzard.battlenet'
            r = exchange(sock, 'list_windows', {'app_ref': {'bundle_id': bid}}, timeout=15)
        elif cmd == 'capture':
            bid = sys.argv[3] if len(sys.argv) > 3 else 'com.blizzard.battlenet'
            out = sys.argv[4] if len(sys.argv) > 4 else '/tmp/eye.png'
            r = exchange(sock, 'capture_app', {'app_ref': {'bundle_id': bid}, 'include_screenshot': True}, timeout=40)
            res = r.get('result') or {}
            shot = res.get('screenshot') or {}
            data = None
            if isinstance(shot, dict):
                for k in ('png_base64', 'base64', 'data', 'png', 'image'):
                    v = shot.get(k)
                    if isinstance(v, str) and len(v) > 100:
                        data = base64.b64decode(v)
                        print('screenshot key used:', k)
                        break
            if data:
                open(out, 'wb').write(data)
                print('saved', out, len(data), 'bytes')
            slim = {k: v for k, v in r.items() if k != 'result'}
            slim['result_keys'] = sorted(res.keys())
            if 'screenshot' in res:
                sc = res['screenshot']
                slim['screenshot_keys'] = sorted(sc.keys()) if isinstance(sc, dict) else type(sc).__name__
                if isinstance(sc, dict):
                    slim['screenshot_meta'] = {k: v for k, v in sc.items() if not isinstance(v, str) or len(v) < 80}
            print(json.dumps(slim, ensure_ascii=False)[:2000])
            return
        else:
            r = exchange(sock, cmd, json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}, timeout=30)
        print(json.dumps(r, ensure_ascii=False)[:3000])
    except Exception as e:
        print('ERROR:', type(e).__name__, str(e)[:500])
        sys.exit(1)

if __name__ == '__main__':
    main()
