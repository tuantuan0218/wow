import ctypes, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

class DISPLAY_DEVICE(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_int),
                ("DeviceName", ctypes.c_char * 32),
                ("DeviceString", ctypes.c_char * 128),
                ("StateFlags", ctypes.c_int),
                ("DeviceID", ctypes.c_char * 128),
                ("DeviceKey", ctypes.c_char * 128)]

u32 = ctypes.WinDLL('user32')
i = 0
while True:
    dd = DISPLAY_DEVICE()
    dd.cb = ctypes.sizeof(dd)
    if not u32.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
        break
    name = dd.DeviceName.decode('utf-16-le', 'replace').strip('\x00')
    desc = dd.DeviceString.decode('utf-16-le', 'replace').strip('\x00')
    flags = dd.StateFlags
    print("[%d] %s '%s' flags=0x%X attached=%s primary=%s" % (
        i, name, desc, flags, bool(flags & 1), bool(flags & 4)))
    # 子设备（监视器）
    j = 0
    while True:
        mon = DISPLAY_DEVICE()
        mon.cb = ctypes.sizeof(mon)
        if not u32.EnumDisplayDevicesW(name, j, ctypes.byref(mon), 1):  # EDD_GET_DEVICE_INTERFACE_NAME
            break
        mdesc = mon.DeviceString.decode('utf-16-le', 'replace').strip('\x00')
        print("    monitor: '%s' flags=0x%X active=%s" % (mdesc, mon.StateFlags, bool(mon.StateFlags & 1)))
        j += 1
    i += 1
