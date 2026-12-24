echo "=== CGEvent ??????(k/l/; ? 40/37/39? ??) + ??????(??) ==="
echo "=== ??????: swift ??????(? shift ?????? kl; ??shift) ==="
cat > /tmp/unlock2.swift <<'EOF'
import CoreGraphics
import Foundation
// mac ??: k=40, l=37, ;=39
let seq: [(UInt16, Bool)] = [(40,true),(40,false),(37,true),(37,false),(39,true),(39,false)]
for (c, down) in seq {
    let e = CGEvent(keyboardEventSource: nil, virtualKey: c, keyDown: down)!
    e.post(tap: .cghidEventTap); usleep(90000)
}
usleep(500000)
let ret = CGEvent(keyboardEventSource: nil, virtualKey: 36, keyDown: true)!
ret.post(tap: .cghidEventTap)
let ret2 = CGEvent(keyboardEventSource: nil, virtualKey: 36, keyDown: false)!
ret2.post(tap: .cghidEventTap)
print("SENT2")
EOF
swift /tmp/unlock2.swift 2>&1
sleep 2
echo "=== ???? ==="
sudo -n log show --last 20s --style compact --predicate "process == \"loginwindow\"" 2>/dev/null | grep -E "handleUnlockResult|No shield|UA locked" | tail -3
