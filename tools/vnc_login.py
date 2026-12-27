# vnc_login.py — 艾尔登录窗自动登录（（见 .longtask/_vnc_pw.txt） 已由 sudo dscl 设定）
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
from vnc_rfb2 import connect_raw, grab_rect, save_frames, click, key

RETURN, TAB = 0xFF0D, 0xFF09

def type_str(s, text, delay=0.08):
    for ch in text:
        key(s, ord(ch), True); key(s, ord(ch), False)
        time.sleep(delay)

def shot(s, name):
    frames, seen = grab_rect(s, 0, 0, 2880, 1800, max_rounds=4)
    geom = save_frames(frames, name)
    print('shot', name, geom, flush=True)

s, w, h = connect_raw(timeout=30)
print('connected', w, h, flush=True)
shot(s, r'D:\tdsh\wow\.longtask\vnc_login_before.png')
# username -> Enter -> password -> Enter
type_str(s, 'zhaozicheng')
key(s, RETURN, True); key(s, RETURN, False); time.sleep(0.6)
type_str(s, '（见 .longtask/_vnc_pw.txt）')
time.sleep(0.3)
key(s, RETURN, True); key(s, RETURN, False)
print('credentials sent', flush=True)
time.sleep(8)
shot(s, r'D:\tdsh\wow\.longtask\vnc_login_after.png')
s.close()
