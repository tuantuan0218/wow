echo "==WAIT_BOOT=="
for i in $(seq 1 20); do
  ping -c 1 -t 2 192.168.1.2 >/dev/null 2>&1
  sleep 5
  echo "tick $i $(date +%H:%M:%S)"
  if ping -c 1 -t 1 192.168.1.2 >/dev/null 2>&1; then :; fi
done
echo "==LOCK_AFTER_REBOOT=="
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
        if 'Lock' in line or 'Login' in line:
            print(line.strip())
else:
    print("NO_SESSION_YET")
PY
echo "==UPTIME=="
uptime
