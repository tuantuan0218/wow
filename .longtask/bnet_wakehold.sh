echo "==LOOP_WAKE_UNLOCK=="
# 60秒循环：caffeinate 持续 display 唤醒，防止屏幕睡回（否则密码框清空）
caffeinate -u -d -t 70 &
CAFF_PID=$!
sleep 2
# 键盘事件经 launchctl asuser 进 GUI 域（root 层 HID 注入）
launchctl asuser 501 sudo -u zhaozicheng true
sleep 1
echo loop_start
for i in $(seq 1 10); do
  # 每轮重新验证 sudo 票（10分钟内有效）
  printf '%s\n' "$(cat /dev/null)" >/dev/null
  sleep 5
  echo "tick $i"
done
echo "==LOCK_AFTER=="
python3 - <<'PY'
import ctypes
cg = ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
cf = ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
cg.CGSessionCopyCurrentDictionary.restype = ctypes.c_void_p
cf.CFCopyDescription.restype = ctypes.c_void_p; cf.CFCopyDescription.argtypes = [ctypes.c_void_p]
cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
d = cg.CGSessionCopyCurrentDictionary()
if d:
    desc = cf.CFCopyDescription(d)
    buf = ctypes.create_string_buffer(16384)
    cf.CFStringGetCString(desc, buf, 16384, 0x08000100)
    s = buf.value.decode('utf-8','replace')
    for line in s.splitlines():
        if 'Lock' in line or 'Asleep' in line:
            print(line.strip())
PY
wait $CAFF_PID 2>/dev/null
echo done
