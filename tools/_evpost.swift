// _evpost.swift — CGEventPost keyboard/mouse injector (PostEvent TCC=2 for sshd)
// usage: evpost move:X,Y | click:X,Y | dclick:X,Y | key:RETURN|ESC|TAB|SPACE|type:TEXT | locate
import CoreGraphics
import Foundation

func postMove(_ x: Double, _ y: Double) {
    let pt = CGPoint(x: x, y: y)
    CGWarpMouseCursorPosition(pt)
    if let e = CGEvent(mouseEventSource: nil, mouseType: .mouseMoved, mouseCursorPosition: pt, mouseButton: .left) {
        e.post(tap: .cghidEventTap)
    }
}

func postClick(_ x: Double, _ y: Double, _ type: CGEventType) {
    let pt = CGPoint(x: x, y: y)
    CGWarpMouseCursorPosition(pt)
    usleep(60000)
    if let d = CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: pt, mouseButton: .left) {
        d.post(tap: .cghidEventTap)
    }
}

let KEYS: [String: (CGKeyCode, Bool)] = [
    "return": (36, false), "esc": (53, false), "tab": (48, false), "space": (49, false),
    "cmdw": (13, true), "cmdd": (2, true), "down": (125, false), "up": (126, false),
    "left": (123, false), "right": (124, false), "enter_num": (76, false)
]

let args = CommandLine.arguments
for a in args.dropFirst() {
    let parts = a.split(separator: ":", maxSplits: 1).map(String.init)
    let cmd = parts[0]
    let val = parts.count > 1 ? parts[1] : ""
    switch cmd {
    case "locate":
        if let e = CGEvent(source: nil) { print("cursor", e.location) }
    case "move":
        let xy = val.split(separator: ",").map { Double($0) ?? 0 }
        postMove(xy[0], xy.count > 1 ? xy[1] : 0)
        usleep(120000)
        if let e = CGEvent(source: nil) { print("cursor_after_move", e.location) }
    case "click", "dclick":
        let xy = val.split(separator: ",").map { Double($0) ?? 0 }
        let t: CGEventType = cmd == "dclick" ? .leftMouseDown : .leftMouseDown
        postClick(xy[0], xy.count > 1 ? xy[1] : 0, t)
        usleep(60000)
        if let u = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: CGPoint(x: xy[0], y: xy.count > 1 ? xy[1] : 0), mouseButton: .left) {
            u.post(tap: .cghidEventTap)
        }
        if cmd == "dclick" {
            usleep(90000)
            if let d = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: CGPoint(x: xy[0], y: xy.count > 1 ? xy[1] : 0), mouseButton: .left) { d.post(tap: .cghidEventTap) }
            usleep(60000)
            if let u = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: CGPoint(x: xy[0], y: xy.count > 1 ? xy[1] : 0), mouseButton: .left) { u.post(tap: .cghidEventTap) }
        }
        print("clicked \(val)")
    case "key":
        if let (code, cmdDown) = KEYS[val.lowercased()] {
            if cmdDown {
                if let d = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: true) { d.flags = .maskCommand; d.post(tap: .cghidEventTap) }
                usleep(50000)
                if let u = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: false) { u.flags = .maskCommand; u.post(tap: .cghidEventTap) }
            } else {
                if let d = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: true) { d.post(tap: .cghidEventTap) }
                usleep(50000)
                if let u = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: false) { u.post(tap: .cghidEventTap) }
            }
            print("key \(val)")
        }
    case "type":
        for ch in val.utf16 {
            if let d = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true) {
                d.keyboardSetUnicodeString(stringLength: 1, unicodeString: [ch])
                d.post(tap: .cghidEventTap)
            }
            usleep(30000)
            if let u = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false) {
                u.keyboardSetUnicodeString(stringLength: 1, unicodeString: [ch])
                u.post(tap: .cghidEventTap)
            }
            usleep(30000)
        }
        print("typed \(val)")
    default:
        print("unknown \(cmd)")
    }
}
