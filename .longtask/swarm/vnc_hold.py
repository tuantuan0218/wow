import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
import vnc_quick as v
s,w,h = v.connect(120)
print('connected', w, h, flush=True)
# hold connection open 40s, send F13 at t=10
time.sleep(8)
v.key(s, 0xFFCA, True); time.sleep(0.1); v.key(s, 0xFFCA, False)
v.key(s, 0xFFCA, True); time.sleep(0.1); v.key(s, 0xFFCA, False)
time.sleep(25)
s.close()
print('DONE', flush=True)