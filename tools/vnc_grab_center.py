# vnc_grab_center.py — 解锁后抓屏验证（中央小块，避开全屏挂）
import sys, time, traceback
sys.path.insert(0, r'D:\tdsh\wow\tools')
LOG = open(r'D:\tdsh\wow\.longtask\vnc_grab_center.log', 'w', encoding='utf-8')
def P(*a):
    print(*a, file=LOG, flush=True)
try:
    from vnc_rfb2 import connect_raw, grab_rect, save_frames
    s, w, h = connect_raw(timeout=15)
    P('connected', w, h)
    frames, seen = grab_rect(s, w//3, h//3, 960, 600, max_rounds=2)
    P('grab ok', len(frames), seen)
    geom = save_frames(frames, r'D:\tdsh\wow\.longtask\vnc_center.png')
    P('saved', geom)
except Exception:
    P('EXC:\n' + traceback.format_exc())
finally:
    P('done')
    LOG.close()
