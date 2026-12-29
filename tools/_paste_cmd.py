#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_paste_cmd.py — 用 VNC 原始协议发组合键序列：Cmd+V 粘贴（剪贴板通道）。
用法: python _paste_cmd.py cmdv   # Cmd down, V down, V up, Cmd up
RFB KeyEvent 也可发修饰键：Cmd=0xFFEB (Super_L), Ctrl=0xFFE3, V=0x76, v=0x76
"""
import socket, struct, sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
from vnc_air import connect, KEYMAP

CMD = 0xFFEB   # Super_L (macOS Cmd)
CTRL = 0xFFE3
V = 0x76

def raw_key(sock, ks, down, delay=0.08):
    sock.sendall(struct.pack('>BBHI', 4, 1 if down else 0, 0, ks))
    time.sleep(delay)

mode = sys.argv[1] if len(sys.argv) > 1 else 'cmdv'
sock, sw, sh = connect()
try:
    if mode == 'cmdv':
        raw_key(sock, CMD, True)
        raw_key(sock, V, True)
        raw_key(sock, V, False)
        raw_key(sock, CMD, False)
        print('[paste] Cmd+V 已发送')
    elif mode == 'ctrlv':
        raw_key(sock, CTRL, True)
        raw_key(sock, V, True)
        raw_key(sock, V, False)
        raw_key(sock, CTRL, False)
        print('[paste] Ctrl+V 已发送')
finally:
    sock.close()
