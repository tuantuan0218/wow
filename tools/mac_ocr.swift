import Foundation
import Vision
import AppKit

// ocr.swift <image.png> — Vision OCR, prints "text<TAB>x=<px>,y=<px>"
let path = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "/tmp/screen.png"
guard let img = NSImage(contentsOfFile: path) else { print("NOIMG"); exit(1) }
var rect = CGRect(x: 0, y: 0, width: img.size.width, height: img.size.height)
guard let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { print("NOCG"); exit(1) }
let request = VNRecognizeTextRequest { req, _ in
    guard let results = req.results as? [VNRecognizedTextObservation] else { return }
    for obs in results {
        if let top = obs.topCandidates(1).first {
            let b = obs.boundingBox
            let x = Int(b.origin.x * Double(cg.width))
            let y = Int((1 - b.origin.y - b.height) * Double(cg.height))
            print("\(top.string)\tx=\(x)\ty=\(y)")
        }
    }
}
request.recognitionLevel = .accurate
request.recognitionLanguages = ["zh-Hans", "en-US"]
request.usesLanguageCorrection = false
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
do { try handler.perform([request]) } catch { print("ERR \(error)") }
