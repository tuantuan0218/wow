echo "==LOCK_NOW=="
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
        if any(k in line for k in ('Lock','Asleep','LoginDone')):
            print(line.strip())
PY
echo "==PMSET_LOG_TAIL=="
pmset -g log 2>/dev/null | grep -iE "Display.*(Sleep|Wake)|Using (Batt|AC)" | tail -10
echo "==DISPLAY_ASLEEP=="
ioreg -n IODisplayWrangler -r -d 1 2>/dev/null | grep -iE "DevicePowerState|IOPowerManagement" -A3 | head -8
pmset -g assertions | grep -iE "display"
