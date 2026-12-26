import CoreGraphics
import Foundation
let opts = CGWindowListOption(arrayLiteral: .optionAll)
if let list = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {
  for w in list {
    let owner = (w[kCGWindowOwnerName as String] as? String) ?? "?"
    let pid = (w[kCGWindowOwnerPID as String] as? Int) ?? -1
    let layer = (w[kCGWindowLayer as String] as? Int) ?? -999
    let name = (w[kCGWindowName as String] as? String) ?? ""
    if owner.contains("World") || owner.contains("Warcraft") || pid == 37511 {
      print("owner=\(owner) pid=\(pid) layer=\(layer) name=\(name)")
    }
  }
}
var count: UInt32 = 0
CGGetActiveDisplayList(0, nil, &count)
print("displays=\(count)")