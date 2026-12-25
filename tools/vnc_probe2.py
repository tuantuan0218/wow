# vnc_probe2.py — 快速诊断：连接+全屏grab+存PNG（后台跑，写日志防超时吞输出）
import sys, time, traceback
sys.path.insert(0, r'D:\tdsh\wow\tools')
LOG = open(r'D:\tdsh\wow\.longtask\vnc_probe2.log', 'w', encoding='utf-8')
def P(*a):
    print(*a, file=LOG, flush=True)
try:
    from vnc_rfb2 import connect_raw, grab_rect, save_frames
    s, w, h = connect_raw(timeout=15)
    P('connected', w, h)
    t0 = time.time()
    frames, seen = grab_rect(s, 0, 0, w, h, max_rounds=2)
    P('grab ok', len(frames), 'rects', seen, f'{time.time()-t0:.1f}s')
    geom = save_frames(frames, r'D:\tdsh\wow\.longtask\vnc_probe2.png')
    P('saved', geom)
except Exception:
    P('EXC:\n' + traceback.format_exc())
finally:
    P('done')
    LOG.close()
