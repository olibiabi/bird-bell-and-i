// Remove the background of each image with macOS's built-in subject lifting (Vision).
// Usage: swift tools/cutout.swift assets/raw/girl.png assets/raw/bird.png ...
// Writes transparent PNGs (cropped to the subject) into assets/cut/.
import Foundation
import Vision
import CoreImage
import ImageIO
import UniformTypeIdentifiers

let ctx = CIContext()
// --nocrop keeps the full frame, so pieces generated in the same framing stay aligned
let noCrop = CommandLine.arguments.contains("--nocrop")
let args = CommandLine.arguments.dropFirst().filter { $0 != "--nocrop" }
for path in args {
    let url = URL(fileURLWithPath: path)
    guard let input = CIImage(contentsOf: url) else { print("\(path): cannot read"); continue }
    let handler = VNImageRequestHandler(ciImage: input)
    let req = VNGenerateForegroundInstanceMaskRequest()
    do {
        try handler.perform([req])
        var out: CIImage
        if let obs = req.results?.first {
            let buf = try obs.generateMaskedImage(ofInstances: obs.allInstances, from: handler, croppedToInstancesExtent: !noCrop)
            out = CIImage(cvPixelBuffer: buf)
        } else {
            // fallback for dark shapes on white: the darker the pixel, the more opaque
            let mask = input
                .applyingFilter("CIColorControls", parameters: [kCIInputSaturationKey: 0])
                .applyingFilter("CIColorInvert")
                .applyingFilter("CIColorMatrix", parameters: [
                    "inputRVector": CIVector(x: 4, y: 0, z: 0, w: 0), "inputGVector": CIVector(x: 0, y: 4, z: 0, w: 0),
                    "inputBVector": CIVector(x: 0, y: 0, z: 4, w: 0), "inputBiasVector": CIVector(x: -0.25, y: -0.25, z: -0.25, w: 0)])
                .applyingFilter("CIColorClamp")
            out = input.applyingFilter("CIBlendWithMask", parameters: [
                kCIInputBackgroundImageKey: CIImage.empty(), kCIInputMaskImageKey: mask])
            print("\(path): no subject found, used brightness key")
        }
        let dir = url.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("cut")
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let dest = dir.appendingPathComponent(url.deletingPathExtension().lastPathComponent + ".png")
        guard let cg = ctx.createCGImage(out, from: out.extent),
              let d = CGImageDestinationCreateWithURL(dest as CFURL, UTType.png.identifier as CFString, 1, nil) else { print("\(path): write failed"); continue }
        CGImageDestinationAddImage(d, cg, nil)
        CGImageDestinationFinalize(d)
        // report the bounding box of the visible pixels (in the full frame when --nocrop)
        var bbox = ""
        if noCrop, let data = cg.dataProvider?.data, let ptr = CFDataGetBytePtr(data) {
            let bpr = cg.bytesPerRow, bpp = cg.bitsPerPixel / 8
            var x0 = cg.width, y0 = cg.height, x1 = 0, y1 = 0
            for y in stride(from: 0, to: cg.height, by: 2) { for x in stride(from: 0, to: cg.width, by: 2) {
                if ptr[y * bpr + x * bpp + 3] > 128 { x0 = min(x0, x); y0 = min(y0, y); x1 = max(x1, x); y1 = max(y1, y) } } }
            bbox = " bbox x\(x0)-\(x1) y\(y0)-\(y1)"
        }
        print("\(path) -> cut/\(dest.lastPathComponent) \(cg.width)x\(cg.height)\(bbox)")
    } catch { print("\(path): \(error)") }
}
