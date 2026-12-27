# vnc_login2.py — 盲打登录：连接后直接发凭据击键（不grab，grab会挂）
import sys, time
sys.path.insert(0, r'D:\tdsh\wow\tools')
LOG = open(r'D:\tdsh\wow\.longtask\vnc_login2.log', 'w', encoding='utf-8')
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
    type_str(s, 'zhaozicheng')
    key(s, RETURN, True); key(s, RETURN, False); time.sleep(1.0)
    type_str(s, '（见 .longtask/_vnc_pw.txt）')
    time.sleep(0.5)
    key(s, RETURN, True); key(s, RETURN, False)
    P('credentials sent')
    time.sleep(2)
    # 再发一次回车防停留（若首字段直接是密码框也无害）
    key(s, RETURN, True); key(s, RETURN, False)
    P('done')
except Exception:
    import traceback
    P('EXC:\n' + traceback.format_exc())
finally:
    LOG.close()
