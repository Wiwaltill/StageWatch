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
    NSColor(srgbRed: 0.06, green: 0.095, blue: 0.15, alpha: 1).setFill()
    frame.fill()
    NSColor(srgbRed: 0.23, green: 0.34, blue: 0.47, alpha: 1).setStroke()
    frame.lineWidth = 12
    frame.stroke()
    let signal = NSBezierPath()
    signal.move(to: NSPoint(x: 214, y: 500))
    for (x, y) in [(336, 500), (438, 744), (563, 280), (657, 500), (810, 500)] {
      signal.line(to: NSPoint(x: x, y: y))
    }
    signal.lineCapStyle = .round
    signal.lineJoinStyle = .round
    signal.lineWidth = 68
    NSColor(srgbRed: 0.30, green: 0.85, blue: 0.93, alpha: 1).setStroke()
    signal.stroke()
    NSColor(srgbRed: 0.4, green: 0.9, blue: 0.62, alpha: 1).setFill()
    NSBezierPath(ovalIn: NSRect(x: 710, y: 696, width: 100, height: 100)).fill()
    NSGraphicsContext.current = nil
    let name = "icon_\(size)x\(size)" + (scale == 2 ? "@2x" : "") + ".png"
    try image.representation(using: .png, properties: [:])!.write(
      to: directory.appendingPathComponent(name))
  }
}
