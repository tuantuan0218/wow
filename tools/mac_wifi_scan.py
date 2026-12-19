#!/usr/bin/env python3
# 用 CoreWLAN 扫描附近 Wi-Fi（需要 Wi-Fi 已开、位置权限可能有影响）
import sys, time
try:
    import objc
    from CoreWLAN import CWWiFiClient
except Exception as e:
    print(f"import_fail: {e}")
    sys.exit(1)

try:
    c = CWWiFiClient.sharedWiFiClient()
    iface = c.interface()
    if iface is None:
        print("no_iface")
        sys.exit(2)
    print(f"iface={iface.interfaceName()} power={iface.powerOn()} ssid={iface.ssid()}")
    nets, err = iface.scanForNetworksWithName_error_(None, None)
    if err is not None:
        print(f"scan_err={err}")
    if not nets:
        print("scan_empty")
        sys.exit(3)
    rows = []
    for n in nets:
        rows.append((n.rssiValue(), n.ssid() or '<hidden>', n.bssid()))
    rows.sort(reverse=True)
    for r in rows[:25]:
        print(f"rssi={r[0]:>4}  {r[1]}  {r[2]}")
except Exception as e:
    print(f"exc: {e}")
    sys.exit(4)
