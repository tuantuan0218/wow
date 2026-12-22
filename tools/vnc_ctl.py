#!/usr/bin/env python3
# vnc_ctl.py — vncdotool 前端: 单连接顺序执行多个动作
# 用法: python vnc_ctl.py --do grab:D:\tdsh\m.png --do click:1200,900 --do key:return --do type:kl;'
import argparse, time
from vncdotool import api

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--do', action='append', default=[],
                    help='grab:PATH | click:X,Y | dclick:X,Y | key:NAME | type:TEXT | sleep:MS')
    ap.add_argument('--timeout', type=int, default=600)
    ap.add_argument('--zlib', action='store_true', help='切换 zlib 编码(小带宽抓帧)')
    a = ap.parse_args()
    c = api.connect('192.168.1.12::5900', password="kl;'", timeout=a.timeout)
    print('connected', flush=True)
    if a.zlib:
        c.setEncodings([6, -239])
        print('encodings -> zlib', flush=True)
    for act in a.do:
        kind, _, val = act.partition(':')
        if kind == 'grab':
            c.refreshScreen()
            c.captureScreen(val)
            print(f'grab -> {val}', flush=True)
        elif kind == 'click':
            x, y = (int(v) for v in val.split(','))
            c.mouseMove(x, y); time.sleep(0.2)
            c.mousePress(1)
            print(f'click {x},{y}', flush=True)
        elif kind == 'move':
            x, y = (int(v) for v in val.split(','))
            c.mouseMove(x, y)
            print(f'move {x},{y}', flush=True)
        elif kind == 'dclick':
            x, y = (int(v) for v in val.split(','))
            c.mouseMove(x, y); time.sleep(0.2)
            c.mousePress(1); time.sleep(0.12); c.mousePress(1)
            print(f'dclick {x},{y}', flush=True)
        elif kind == 'key':
            c.keyPress(val)
            print(f'key {val}', flush=True)
        elif kind == 'type':
            for ch in val:
                c.keyPress(ch); time.sleep(0.15)
            time.sleep(0.4)
            c.keyPress('return')
            print(f'typed {len(val)} chars + return', flush=True)
        elif kind == 'sleep':
            time.sleep(int(val) / 1000)
    c.disconnect()

if __name__ == '__main__':
    main()
