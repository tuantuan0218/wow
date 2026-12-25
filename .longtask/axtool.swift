// axtool.swift — AXUIElement dump/press tool
import Foundation
import ApplicationServices
import AppKit

func attr(_ el: AXUIElement, _ name: String) -> AnyObject? {
    var v: AnyObject?
    let r = AXUIElementCopyAttributeValue(el, name as CFString, &v)
    return r == .success ? v : nil
}

func s(_ v: AnyObject?) -> String {
    guard let v = v else { return "" }
    if let str = v as? String { return str }
    if let n = v as? NSNumber { return n.stringValue }
    return "\(v)"
}

func dump(_ el: AXUIElement, _ depth: Int, _ maxDepth: Int) {
    if depth > maxDepth { return }
    let pad = String(repeating: "  ", count: depth)
    let role = s(attr(el, kAXRoleAttribute))
    let sub = s(attr(el, kAXSubroleAttribute))
    let title = s(attr(el, kAXTitleAttribute))
    let val = s(attr(el, kAXValueAttribute))
    let desc = s(attr(el, kAXDescriptionAttribute))
    var line = pad + "role=\(role) sub=\(sub)"
    if !title.isEmpty { line += " title=[\(title)]" }
    if !val.isEmpty { line += " value=[\(val.prefix(200))]" }
    if !desc.isEmpty { line += " desc=[\(desc.prefix(200))]" }
    if let pos = attr(el, kAXPositionAttribute) {
        var p = CGPoint.zero
        AXValueGetValue(pos as! AXValue, .cgPoint, &p)
        line += " pos=(\(Int(p.x)),\(Int(p.y)))"
    }
    if let sz = attr(el, kAXSizeAttribute) {
        var z = CGSize.zero
        AXValueGetValue(sz as! AXValue, .cgSize, &z)
        line += " size=(\(Int(z.width))x\(Int(z.height)))"
    }
    print(line)
    if let kids = attr(el, kAXChildrenAttribute) as? [AXUIElement] {
        for k in kids { dump(k, depth + 1, maxDepth) }
    }
}

let args = CommandLine.arguments
let mode = args.count > 1 ? args[1] : "dump"
let filter = args.count > 2 ? args[2] : ""

if mode == "trusted" {
    print("AXIsProcessTrusted=\(AXIsProcessTrusted())")
    exit(0)
}

for app in NSWorkspace.shared.runningApplications {
    let nm = app.localizedName ?? ""
    if !filter.isEmpty && !nm.contains(filter) { continue }
    if filter.isEmpty && nm != "UserNotificationCenter" && nm != "World of Warcraft" { continue }
    print("=== APP \(nm) pid=\(app.processIdentifier)")
    let ax = AXUIElementCreateApplication(app.processIdentifier)
    if let wins = attr(ax, kAXWindowsAttribute) as? [AXUIElement] {
        for (i, w) in wins.enumerated() {
            print("--- window \(i)")
            dump(w, 0, 8)
            if mode == "press" {
                // press all buttons (careful: only when asked)
            }
        }
    } else {
        print("no windows attr")
    }
}
