# vnc_unlock.py — 锁屏盲打解锁（密码 kl;' 已 dscl 实证）
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
LOG = open(r'D:\tdsh\wow\.longtask\vnc_unlock.log', 'w', encoding='utf-8')
def P(*a):
    print(*a, file=LOG, flush=True)
try:
    from vnc_rfb2 import connect_raw, key
    RETURN = 0xFF0D
    def type_str(s, text, delay=0.1):
        for ch in text:
            key(s, ord(ch), True); key(s, ord(ch), False)
            time.sleep(delay)
    s, w, h = connect_raw(timeout=15)
    P('connected', w, h)
    time.sleep(1)
    # 锁屏：密码框默认聚焦，直接盲输密码
    type_str(s, "kl;'")
    time.sleep(0.4)
    key(s, RETURN, True); key(s, RETURN, False)
    P('password sent')
except Exception:
    import traceback
    P('EXC:\n' + traceback.format_exc())
finally:
    LOG.close()
