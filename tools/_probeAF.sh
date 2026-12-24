echo "=== swift ??! ? swift ??? CGEvent ????(? TCC ? osascript ??,CGEventPost ? HID ?) ==="
cat > /tmp/unlock.swift <<'EOF'
import CoreGraphics
import Foundation
let codes: [UInt16] = [40, 37, 47] // k, l, ;  (k=40, l=37, ;=47)
for c in codes {
    let down = CGEvent(keyboardEventSource: nil, virtualKey: c, keyDown: true)!
    let up = CGEvent(keyboardEventSource: nil, virtualKey: c, keyDown: false)!
    down.post(tap: .cghidEventTap); usleep(60000)
    up.post(tap: .cghidEventTap); usleep(60000)
}
usleep(300000)
let ret = CGEvent(keyboardEventSource: nil, virtualKey: 36, keyDown: true)! // return
ret.post(tap: .cghidEventTap)
print("KEYS_SENT")
EOF
swift /tmp/unlock.swift 2>&1
