echo "==LOCK_STATE=="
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
        if any(k in line for k in ('Lock','OnConsole','LoginDone','SessionUserName')):
            print(line.strip())
PY
echo "==LOGINWINDOW=="
ps aux | grep -iE "loginwindow|ScreenSaver|SecurityAgent" | grep -v grep
echo "==HID_IDLE=="
ioreg -c IOHIDSystem | grep HIDIdleTime | head -1
echo =="AUDIT"==
log show --last 6m --predicate 'process == "loginwindow" OR process == "SecurityAgent"' --style compact 2>/dev/null | grep -iE "unlock|password|auth|screenIsLocked|session" | tail -8
