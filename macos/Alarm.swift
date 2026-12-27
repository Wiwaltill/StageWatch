import AVFoundation

struct Audible: Decodable, Hashable {
  let id: Int
  let level: String
}

// One output for the whole application, independent of WebKit document lifetime.
@MainActor
final class LocalAlarm {
  private var player: AVAudioPlayer?
  private var last = [Audible: TimeInterval]()
  private var settings = [String: Any]()
  private var enabled: Bool { settings["sound"] as? Bool == true }
  func preferences(_ value: [String: Any]) {
    settings = value
    if !enabled { player?.stop() }
  }
  func receive(_ events: [Audible], now: TimeInterval = ProcessInfo.processInfo.systemUptime) {
    if due(events, now: now) { play() }
  }
  // Separate scheduling from the output device so tests cannot play sound.
  func due(_ events: [Audible], now: TimeInterval) -> Bool {
    let ids = Set(events)
    last = last.filter { ids.contains($0.key) }
    guard enabled else { return false }
    let interval = Double(settings["repeat"] as? Int ?? 60)
    let due = events.filter { event in
      guard settings[event.level] as? Bool == true else { return false }
      guard let stamp = last[event] else { return true }
      return event.level == "critical" && interval > 0 && now - stamp >= interval
    }
    guard !due.isEmpty else { return false }
    for event in due { last[event] = now }
    return true
  }
  func play() {
    guard enabled, player?.isPlaying != true else { return }
    do {
      player = try AVAudioPlayer(data: Self.signal)
      player?.volume = Float(min(1, max(0, settings["volume"] as? Double ?? 0.12)))
      player?.play()
    } catch { NSLog("Lokaler Alarmton nicht verfügbar") }
  }
  // Short, ramped technical warning pulses, 16-bit mono PCM.
  static let signal: Data = {
    let rate = 22050
    let count = rate / 4
    var wav = Data()
    func put<T: FixedWidthInteger>(_ x: T) {
      withUnsafeBytes(of: x.littleEndian) { wav.append(contentsOf: $0) }
    }
    func tag(_ x: String) { wav.append(contentsOf: x.utf8) }
    tag("RIFF")
    put(UInt32(36 + count * 4))
    tag("WAVEfmt ")
    put(UInt32(16))
    put(UInt16(1))
    put(UInt16(1))
    put(UInt32(rate))
    put(UInt32(rate * 2))
    put(UInt16(2))
    put(UInt16(16))
    tag("data")
    put(UInt32(count * 4))
    for _ in 0..<2 {
      for n in 0..<count {
        let t = Double(n) / Double(rate)
        let envelope = max(0, min(1, t / 0.01, (0.18 - t) / 0.03))
        put(Int16(10000 * envelope * sin(2 * Double.pi * 810 * t)))
      }
    }
    return wav
  }()
}
