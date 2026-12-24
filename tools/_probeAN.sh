echo "=== ??????????: ? CoreGraphics ??????? ==="
cat > /tmp/shieldcheck.swift <<'EOF'
import CoreGraphics
import Foundation
let opts = CGWindowListOption([.optionOnScreenOnly])
if let list = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {
    let lw = list.filter { ($0["kCGWindowOwnerName"] as? String) == "loginwindow" }
    print("loginwindow onscreen windows: \(lw.count)")
    for w in lw.prefix(3) {
        print("  name=\(w["kCGWindowName"] as? String ?? "?") layer=\(w["kCGWindowLayer"] ?? -1)")
    }
}
EOF
swift /tmp/shieldcheck.swift 2>&1
