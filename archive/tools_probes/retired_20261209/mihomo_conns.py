# -*- coding: utf-8 -*-
# mihomo_conns.py — 经 verge-mihomo 命名管道 REST 拉当前连接表（观测 Wow 连接去向）
# 用法: python mihomo_conns.py [过滤进程名，默认 Wow] [轮询秒，默认 2]
import sys, time, json

PIPE = r'\\.\pipe\verge-mihomo'
AUTH = 'Bearer set-your-secret'   # clash-verge.yaml 的 secret


def dechunk(body):
    out = b''
    while True:
        i = body.find(b'\r\n')
        if i < 0:
            break
        try:
            n = int(body[:i], 16)
        except ValueError:
            return body  # 非 chunked，原样返回
        if n == 0:
            break
        out += body[i + 2:i + 2 + n]
        body = body[i + 2 + n + 2:]
    return out


def http_get(path):
    import ctypes, ctypes.wintypes as wt
    k32 = ctypes.windll.kernel32
    handle = k32.CreateFileW(PIPE, 0xC0000000, 0, None, 3, 0, None)
    if handle in (-1, 0xFFFFFFFFFFFFFFFF):
        raise OSError('cannot open pipe')
    req = (f'GET {path} HTTP/1.1\r\nHost: mihomo\r\n'
           f'Authorization: {AUTH}\r\nConnection: close\r\n\r\n').encode()
    written = wt.DWORD(0)
    k32.WriteFile(handle, req, len(req), ctypes.byref(written), None)
    chunks = []
    while True:
        buf = ctypes.create_string_buffer(65536)
        read = wt.DWORD(0)
        ok = k32.ReadFile(handle, buf, 65536, ctypes.byref(read), None)
        if not ok or read.value == 0:
            break
        chunks.append(buf.raw[:read.value])
    k32.CloseHandle(handle)
    raw = b''.join(chunks)
    head, _, body = raw.partition(b'\r\n\r\n')
    status = head.split(b'\r\n', 1)[0].decode('latin1', 'replace')
    if '200' not in status:
        raise RuntimeError(f'{status} body={body[:120]!r}')
    if b'\r\n' in head and b'chunked' in head.lower():
        body = dechunk(body)
    return json.loads(body.decode('utf-8', 'replace'))


def main():
    filt = sys.argv[1] if len(sys.argv) > 1 else 'Wow'
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
    seen = set()
    t0 = time.time()
    while time.time() - t0 < 180:
        try:
            data = http_get('/connections')
        except Exception as e:
            print(f'[!] {e}', flush=True)
            time.sleep(secs)
            continue
        for c in data.get('connections', []):
            m = c.get('metadata', {})
            proc = str(m.get('process') or m.get('processPath') or '')
            if filt.lower() not in proc.lower():
                continue
            key = (m.get('destinationIP'), m.get('destinationPort'), c.get('start'))
            if key in seen:
                continue
            seen.add(key)
            host = m.get('host') or m.get('sniffHost') or ''
            print(f"[{time.strftime('%H:%M:%S')}] {m.get('network')} "
                  f"{host} {m.get('destinationIP')}:{m.get('destinationPort')} "
                  f"rule={c.get('rule')}({c.get('rulePayload')}) chains={c.get('chains')} "
                  f"up/down={c.get('upload')}/{c.get('download')}", flush=True)
        time.sleep(secs)
    print(f'[=] 观测结束，共 {len(seen)} 条新连接')


if __name__ == '__main__':
    main()
