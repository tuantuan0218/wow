import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
import vnc_quick as v

s, w, h = v.connect(120)
print('connected', w, h, flush=True)
time.sleep(1)

text = "echo VNCINPUT-OK-1945>/tmp/vnctest.txt"
for ch in text:
    c = ord(ch)  # ASCII keysym
    v.key(s, c, True); time.sleep(0.05)
    v.key(s, c, False); time.sleep(0.05)
time.sleep(0.3)
v.key(s, 0xFF0D, True); time.sleep(0.08); v.key(s, 0xFF0D, False)
time.sleep(1.5)
s.close()
print('TYPED+ENTER', flush=True)