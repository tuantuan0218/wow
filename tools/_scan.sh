echo "=== 直跑 stderr 可见 ==="
osascript -l JavaScript /tmp/mac_wifi_scan2.js 2>&1 | head -8
echo "=== 有没有本地 swift 项目能力：swiftc 编译小工具 ==="
cat > /tmp/wscan.swift <<'EOF'
import CoreWLAN
let iface = CWWiFiClient.shared().interface!
print("iface=" + (iface.interfaceName ?? "?"), "power=", iface.powerOn)
do {
  let nets = try iface.scanForNetworks(withName: nil)
  let rows = nets.map { ($0.rssiValue, $0.ssid() ?? "<hidden>", $0.bssid ?? "") }
                    .sorted { $0.0 > $1.0 }
  for r in rows.prefix(30) { print("rssi=", r.0, "  ", r.1, "  ", r.2) }
  print("total=", rows.count)
} catch { print("err=", error) }
EOF
swiftc -O /tmp/wscan.swift -o /tmp/wscan 2>&1 | head -5
/tmp/wscan 2>&1 | head -40