from vncdotool import api
import time, sys
out = sys.argv[1] if len(sys.argv) > 1 else r'D:\tdsh\mac_now4.png'
c = api.connect('192.168.1.12::5900', password="kl;'", timeout=600)
print('connected', flush=True)
c.captureScreen(out)
print('ok', out)
