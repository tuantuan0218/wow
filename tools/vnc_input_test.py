# vnc_input_test.py — 解锁后 VNC 输入可达性测试（键+点击打 WoW，看反应）
import sys, time, traceback
sys.path.insert(0, r'D:\tdsh\wow\tools')
LOG = open(r'D:\tdsh\wow\.longtask\vnc_input_test.log', 'w', encoding='utf-8')
def P(*a):
    print(*a, file=LOG, flush=True)
try:
    from vnc_rfb2 import connect_raw, key, click
    s, w, h = connect_raw(timeout=15)
    P('connected', w, h)
    click(s, w // 2, h // 2)
    time.sleep(0.5)
    key(s, 0xFF0D, True); key(s, 0xFF0D, False)   # return
    time.sleep(0.8)
    key(s, 0x20, True); key(s, 0x20, False)       # space
    time.sleep(0.8)
    key(s, 0xFF1B, True); key(s, 0xFF1B, False)   # escape
    P('input sent: click-center, return, space, escape')
except Exception:
    P('EXC:\n' + traceback.format_exc())
finally:
    P('done')
    LOG.close()
