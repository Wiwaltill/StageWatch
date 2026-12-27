// Build the app's original vector mark at each macOS icon resolution.
import AppKit

let directory = URL(fileURLWithPath: CommandLine.arguments[1])
for size in [16, 32, 128, 256, 512] {
  for scale in [1, 2] {
    let side = size * scale
    let image = NSBitmapImageRep(
      bitmapDataPlanes: nil, pixelsWide: side, pixelsHigh: side,
      bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
      colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: image)!
    let factor = CGFloat(side) / 1024
    NSGraphicsContext.current!.cgContext.scaleBy(x: factor, y: factor)
    let frame = NSBezierPath(
      roundedRect: CGRect(x: 96, y: 96, width: 832, height: 832),
      xRadius: 185, yRadius: 185)
    NSColor(srgbRed: 0.062, green: 0.078, blue: 0.106, alpha: 1).setFill()
    frame.fill()
    NSColor(srgbRed: 0.17, green: 0.21, blue: 0.27, alpha: 1).setStroke()
    frame.lineWidth = 12
    frame.stroke()
    let signal = NSBezierPath()
    signal.move(to: NSPoint(x: 193, y: 484))
    for (x, y) in [
      (266, 484), (321, 558), (392, 385), (478, 760), (577, 262), (663, 612), (727, 484),
      (831, 484),
    ] {
      signal.line(to: NSPoint(x: x, y: y))
    }
    signal.lineCapStyle = .round
    signal.lineJoinStyle = .round
    signal.lineWidth = side < 48 ? 68 : 56
    NSColor(srgbRed: 0.337, green: 0.863, blue: 0.792, alpha: 1).setStroke()
    signal.stroke()
    NSGraphicsContext.current = nil
    let name = "icon_\(size)x\(size)" + (scale == 2 ? "@2x" : "") + ".png"
    try image.representation(using: .png, properties: [:])!.write(
      to: directory.appendingPathComponent(name))
  }
}
