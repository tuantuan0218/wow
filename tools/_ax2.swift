// _ax2.swift - AX dump/press helper; writes result to /tmp/ax2.out
import Foundation
import ApplicationServices
import AppKit

let outPath = "/tmp/ax2.out"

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

var buf = ""
func emit(_ line: String) { buf += line + "\n" }

func dump(_ el: AXUIElement, _ depth: Int, _ maxDepth: Int) {
    if depth > maxDepth { return }
    let pad = String(repeating: "  ", count: depth)
    let role = s(attr(el, kAXRoleAttribute))
    let sub = s(attr(el, kAXSubroleAttribute))
    let title = s(attr(el, kAXTitleAttribute))
    let val = s(attr(el, kAXValueAttribute))
    let desc = s(attr(el, kAXDescriptionAttribute))
    let help = s(attr(el, kAXHelpAttribute))
    let ident = s(attr(el, kAXIdentifierAttribute))
    var line = pad + "role=\(role) sub=\(sub)"
    if !title.isEmpty { line += " title=[\(title)]" }
    if !val.isEmpty { line += " value=[\(val.prefix(300))]" }
    if !desc.isEmpty { line += " desc=[\(desc.prefix(300))]" }
    if !help.isEmpty { line += " help=[\(help.prefix(200))]" }
    if !ident.isEmpty { line += " id=[\(ident)]" }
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
    let en = s(attr(el, kAXEnabledAttribute))
    line += " en=\(en)"
    emit(line)
    if let kids = attr(el, kAXChildrenAttribute) as? [AXUIElement] {
        for k in kids { dump(k, depth + 1, maxDepth) }
    }
}

func findAndPress(_ el: AXUIElement, _ match: String, _ depth: Int) -> Bool {
    if depth > 10 { return false }
    let role = s(attr(el, kAXRoleAttribute))
    let title = s(attr(el, kAXTitleAttribute))
    let desc = s(attr(el, kAXDescriptionAttribute))
    let val = s(attr(el, kAXValueAttribute))
    if role == "AXButton" || role == "AXStaticText" {
        let blob = title + "|" + desc + "|" + val
        if blob.contains(match) {
            if role == "AXButton" {
                let r = AXUIElementPerformAction(el, kAXPressAction as CFString)
                emit("PRESSED [\(title)] [\(desc)] rc=\(r.rawValue)")
                return true
            }
        }
    }
    if let kids = attr(el, kAXChildrenAttribute) as? [AXUIElement] {
        for k in kids { if findAndPress(k, match, depth + 1) { return true } }
    }
    return false
}

let args = CommandLine.arguments
let mode = args.count > 1 ? args[1] : "dump"
let filter = args.count > 2 ? args[2] : ""
let match = args.count > 3 ? args[3] : ""

emit("AXIsProcessTrusted=\(AXIsProcessTrusted())")

if mode == "press" {
    for app in NSWorkspace.shared.runningApplications {
        let nm = app.localizedName ?? ""
        if !filter.isEmpty && !nm.contains(filter) { continue }
        let ax = AXUIElementCreateApplication(app.processIdentifier)
        if let wins = attr(ax, kAXWindowsAttribute) as? [AXUIElement] {
            for w in wins {
                if findAndPress(w, match, 0) {
                    emit("DONE press [\(match)] in \(nm)")
                    try? buf.write(toFile: outPath, atomically: true, encoding: .utf8)
                    exit(0)
                }
            }
        }
    }
    emit("NOTFOUND [\(match)] in [\(filter)]")
} else {
    let apps = NSWorkspace.shared.runningApplications
    for app in apps {
        let nm = app.localizedName ?? ""
        if !filter.isEmpty && !nm.contains(filter) { continue }
        if filter.isEmpty && nm != "UserNotificationCenter" && nm != "World of Warcraft" { continue }
        emit("=== APP \(nm) pid=\(app.processIdentifier)")
        let ax = AXUIElementCreateApplication(app.processIdentifier)
        if let wins = attr(ax, kAXWindowsAttribute) as? [AXUIElement] {
            for (i, w) in wins.enumerated() {
                emit("--- window \(i)")
                dump(w, 0, 8)
            }
        } else {
            emit("no windows attr")
        }
    }
}
try? buf.write(toFile: outPath, atomically: true, encoding: .utf8)
