#!/usr/bin/env python3
# zcode_drive.py — CDP 驱动 Edge 里的 ZCode 远程页面 (战网Mac安装线)
# 用法: python zcode_drive.py --do shot:PATH --do click:X,Y --do type:TEXT --do key:return --do eval:JS
import sys, json, time, base64, argparse
sys.path.insert(0, r'D:\tdsh\pymods')
import websocket

CDP_PORT = 9333

def get_ws_url():
    import urllib.request
    targets = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{CDP_PORT}/json', timeout=8).read())
    for t in targets:
        if t.get('type') == 'page' and 'zcode' in t.get('url', ''):
            return t['webSocketDebuggerUrl'], t['url']
    for t in targets:
        if t.get('type') == 'page':
            return t['webSocketDebuggerUrl'], t.get('url', '')
    raise IOError('no page target')

class CDP:
    def __init__(self):
        url, page = get_ws_url()
        self.ws = websocket.create_connection(url, timeout=90)
        self.mid = 0
        self.page = page

    def call(self, method, **params):
        self.mid += 1
        mid = self.mid
        self.ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise IOError(f'{method}: {msg["error"]}')
                return msg.get('result', {})

    def shot(self, path):
        r = self.call('Page.captureScreenshot', format='png')
        data = base64.b64decode(r['data'])
        open(path, 'wb').write(data)
        return len(data)

    def eval(self, js):
        r = self.call('Runtime.evaluate', expression=js, returnByValue=True)
        return r.get('result', {}).get('value')

    def nav(self, url):
        self.call('Page.navigate', url=url)

    def click(self, x, y):
        self.call('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y, button='none', pointerType='mouse')
        time.sleep(0.08)
        self.call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=1, pointerType='mouse')
        time.sleep(0.05)
        self.call('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', clickCount=1, pointerType='mouse')

    def key(self, name):
        special = {'return': ('Enter', 13), 'enter': ('Enter', 13), 'tab': ('Tab', 9),
                   'escape': ('Escape', 27), 'backspace': ('Backspace', 8), 'space': (' ', 32),
                   'up': ('ArrowUp', 38), 'down': ('ArrowDown', 40),
                   'left': ('ArrowLeft', 37), 'right': ('ArrowRight', 39), 'delete': ('Delete', 46)}
        if name in special:
            k, code = special[name]
            self.call('Input.dispatchKeyEvent', type='rawKeyDown', key=k, code=k,
                      windowsVirtualKeyCode=code, nativeVirtualKeyCode=code)
            self.call('Input.dispatchKeyEvent', type='keyUp', key=k, code=k,
                      windowsVirtualKeyCode=code, nativeVirtualKeyCode=code)
        else:
            for ch in name:
                self.call('Input.dispatchKeyEvent', type='keyDown', key=ch, text=ch,
                          code=ord(ch.upper()), windowsVirtualKeyCode=ord(ch.upper()))
                self.call('Input.dispatchKeyEvent', type='keyUp', key=ch,
                          code=ord(ch.upper()), windowsVirtualKeyCode=ord(ch.upper()))

    def type(self, text, enter=True):
        self.call('Input.insertText', text=text)
        time.sleep(0.3)
        if enter:
            self.key('return')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--do', action='append', default=[])
    a = ap.parse_args()
    c = CDP()
    print('page:', c.page, flush=True)
    for act in a.do:
        kind, _, val = act.partition(':')
        if kind == 'shot':
            n = c.shot(val); print(f'shot {val} {n}B', flush=True)
        elif kind == 'eval':
            print('eval:', c.eval(val), flush=True)
        elif kind == 'nav':
            c.nav(val); print(f'nav {val}', flush=True)
        elif kind == 'click':
            x, y = (int(v) for v in val.split(','))
            c.click(x, y); print(f'click {x},{y}', flush=True)
        elif kind == 'type':
            c.type(val); print(f'typed {len(val)}ch + enter', flush=True)
        elif kind == 'key':
            c.key(val); print(f'key {val}', flush=True)
        elif kind == 'sleep':
            time.sleep(int(val) / 1000)
        else:
            print(f'未知动作 {kind}', flush=True)
    c.ws.close()

if __name__ == '__main__':
    main()
