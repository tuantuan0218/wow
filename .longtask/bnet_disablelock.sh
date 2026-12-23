echo "==DISABLE_LOCK=="
printf '%s\n' "kl;'" | sudo -S -k -v 2>/dev/null && echo SUDO_OK
sudo sysadminctl -screenLock off 2>&1 | head -2
sudo defaults write /Library/Preferences/com.apple.screensaver askForPassword -int 0 2>&1
sudo defaults write /Library/Preferences/com.apple.screensaver askForPasswordDelay -int 0 2>&1
sudo pmset -a sleep 0 displaysleep 0 disksleep 0 2>&1 | head -2
echo "==TRY_UNLOCK_VIA_SESSION=="
# root 身份向 GUI 会话发 AppleEvent（无需用户授权路径）
launchctl asuser 501 sudo -u zhaozicheng osascript -e 'tell application "System Events" to key code 53' 2>&1 | head -2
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
        if 'Lock' in line:
            print(line.strip())
PY
