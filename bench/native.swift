// Invoked only by python -m bench.native. No launch, activation, screen capture
// or automation of the actual StageWatch app or any other application.
import AppKit
import UniformTypeIdentifiers
import WebKit

private struct Failure: Error, CustomStringConvertible {
  let description: String
  init(_ message: String) { description = message }
}

@main
@MainActor
private struct NativeProbe {
  static func main() {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    Task { @MainActor in
      do {
        try await run()
        exit(EXIT_SUCCESS)
      } catch {
        fputs("Desktop-Test fehlgeschlagen: \(error)\n", stderr)
        exit(EXIT_FAILURE)
      }
    }
    app.run()
  }

  private static func check(_ condition: Bool, _ message: String) throws {
    guard condition else { throw Failure(message) }
  }

  private static func wait(
    _ reason: String, timeout: Double = 12, until condition: () async throws -> Bool
  ) async throws {
    let deadline = Date().addingTimeInterval(timeout)
    while Date() < deadline {
      if try await condition() { return }
      try await Task.sleep(nanoseconds: 120_000_000)
    }
    throw Failure("Zeitlimit bei \(reason)")
  }

  private static func expect(_ web: WKWebView, _ condition: String) async throws {
    try await wait(condition) {
      guard !web.isHidden, web.url != nil else { return false }
      return try await web.evaluateJavaScript("Boolean(\(condition))") as? Bool == true
    }
  }

  private static var views: [WKWebView] {
    NSApp.windows.flatMap { $0.contentView?.subviews.compactMap { $0 as? WKWebView } ?? [] }
  }

  private static func view(except ignored: WKWebView? = nil) async throws -> WKWebView {
    try await wait("WKWebView") { views.contains { $0 !== ignored } }
    guard let web = views.first(where: { $0 !== ignored }) else { throw Failure("Kein Fenster") }
    return web
  }

  private static func login(_ web: WKWebView, _ password: String, setup: Bool) async throws {
    let heading = setup ? "Ersteinrichtung" : "Anmelden"
    try await expect(
      web,
      "document.querySelector('.credentials') && document.querySelector('h1')?.textContent === '\(heading)' && window.stagewatchDesktop"
    )
    if !setup { try await snapshot(web, 820, 720, "Anmeldung") }
    try await expect(
      web,
      """
        Array.from(document.querySelectorAll('.gate input:not([type=checkbox]), .gate button.primary')).every(el => {
          const card = el.closest('section').getBoundingClientRect()
          const box = el.getBoundingClientRect()
          const left = box.left - card.left
          const right = card.right - box.right
          return left >= 20 && Math.abs(left - right) < 1
        })
      """)
    _ = try await web.callAsyncJavaScript(
      """
      const form = document.querySelector('.credentials')
      form.elements.namedItem("name").value = 'probe'
      form.elements.namedItem("password").value = password
      form.elements.namedItem("remember")?.click()
      form.requestSubmit()
      """, arguments: ["password": password], in: nil, contentWorld: .page)
    try await expect(web, "document.body.textContent.includes('Verbunden')")
  }

  private static func snapshot(
    _ web: WKWebView, _ width: Int, _ height: Int, _ filename: String
  ) async throws {
    web.frame = NSRect(x: 0, y: 0, width: width, height: height)
    try await expect(web, "innerWidth === \(width) && innerHeight === \(height)")
    try await Task.sleep(nanoseconds: 350_000_000)
    try await expect(web, "document.documentElement.scrollWidth <= innerWidth + 2")
    let config = WKSnapshotConfiguration()
    config.rect = web.bounds
    // Keep an odd viewport height at native Retina resolution. Asking WebKit
    // for a half-point logical height would truncate the last row of pixels.
    let scale = Int(web.window?.backingScaleFactor ?? 1)
    let pixels = height.isMultiple(of: scale) ? 1 : scale
    config.snapshotWidth = NSNumber(value: Double(width * pixels) / Double(scale))
    let snapshot = try await web.takeSnapshot(configuration: config)
    guard let image = snapshot.cgImage(forProposedRect: nil, context: nil, hints: nil)
    else { throw Failure("Kein WKWebView-Bild \(filename)") }
    let bitmap = NSBitmapImageRep(cgImage: image)
    guard bitmap.pixelsWide == width * pixels, bitmap.pixelsHigh == height * pixels,
      let png = bitmap.representation(using: .png, properties: [:]), png.count > 16_000
    else { throw Failure("Ungültiges WKWebView-Bild \(filename) \(image.width)x\(image.height)") }
    let suffix = pixels == 1 ? "" : "@\(pixels)x"
    let file = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
      .appendingPathComponent("WKWebView-\(filename)-\(width)x\(height)\(suffix).png")
    try png.write(to: file)
    print(file.lastPathComponent, image.width, image.height)
  }

  private static func signal(_ command: String, _ result: String) async throws {
    try Data().write(to: URL(fileURLWithPath: command + ".request"))
    try await wait(command, timeout: 40) { FileManager.default.fileExists(atPath: result) }
  }

  private static func run() async throws {
    guard CommandLine.arguments.count == 3, let origin = DesktopOrigin(CommandLine.arguments[1]),
      origin.root.port != 8765
    else { throw Failure("Nur via python -m bench.native starten") }
    let base = origin.base
    try check(origin.isDocument(origin.root), "Dokument nicht erkannt")
    try check(
      origin.exportType(URL(string: "blob:" + base + "/" + UUID().uuidString)) == .json, "JSON")
    try check(origin.exportType(URL(string: base + "/api/runs/19/pdf")) == .pdf, "PDF")
    try check(origin.exportType(URL(string: base + "/api/diagnostics.zip")) == .zip, "ZIP")
    for address in [
      "file:///etc", "https://192.0.2.1:8080/", "http://localhost:8765",
      base + "/api/health", base + "@example.org", base + "//", base + "?app",
    ] {
      try check(
        DesktopOrigin(address) == nil && !origin.isDocument(URL(string: address))
          && origin.exportType(URL(string: address)) == nil, "Unerlaubte Adresse")
    }

    let desktop = DesktopWindows(ephemeral: true)
    defer { desktop.shutdown() }
    var closed = 0
    var selected = 0
    var unexpectedCommand = false
    desktop.onSelection = { selected = $0 }
    desktop.onLastClose = { closed += 1 }
    desktop.onCommand = { _ in unexpectedCommand = true }
    desktop.openMain(restore: true)
    try check(desktop.hasWindows && views.isEmpty, "Oberfläche vor Startsignal")
    desktop.action("incidents")
    desktop.connect(base)
    let first = try await view()
    let password = UUID().uuidString
    try await login(first, password, setup: true)
    try await expect(first, "document.querySelector('h1')?.textContent === 'Störungen'")
    desktop.action("dashboard")
    try await expect(
      first,
      "document.querySelector('h1')?.textContent === 'Dashboard' && document.body.textContent.includes('Recording')"
    )
    try await expect(
      first,
      "stagewatchDesktop.primary === true && document.querySelector('[aria-label=\"In neuem Fenster öffnen\"]')"
    )
    desktop.setPreferences(["scale": 1.2, "density": "Kompakt"])
    try check(abs(first.pageZoom - 1.2) < 0.001, "Skalierung")
    try await expect(first, "document.documentElement.dataset.density === 'Kompakt'")
    desktop.setPreferences(["scale": 1.0, "density": "Normal"])
    try await expect(first, "document.documentElement.dataset.density === 'Normal'")
    _ = try await first.evaluateJavaScript(
      """
      window.webkit.messageHandlers.stagewatch.postMessage({action:'invalid'})
      location.href = '/api/health'
      """)
    try await Task.sleep(nanoseconds: 300_000_000)
    try check(origin.isDocument(first.url) && !unexpectedCommand, "Navigationssperre")
    // The test window is never ordered in. Simulate foreground visibility so
    // that the real demo's history requests run without taking over a display.
    _ = try await first.evaluateJavaScript(
      """
      if (document.hidden) {
        Object.defineProperty(document, 'hidden', { value: false, configurable: true })
        document.dispatchEvent(new Event('visibilitychange'))
      }
      """)
    try await expect(first, "document.querySelectorAll('.foh-trace').length === 2")
    for (width, height) in [
      (1512, 982), (1728, 1117), (1920, 1080), (2560, 1440), (3840, 2160), (1180, 820),
    ] {
      try await snapshot(first, width, height, "Dashboard")
    }

    desktop.openNew()
    let second = try await view(except: first)
    try await expect(
      second,
      "stagewatchDesktop.primary === false && document.body.textContent.includes('Verbunden')")
    try check(views.count == 2, "Anzahl Fenster")
    desktop.action("layouts")
    try await expect(second, "document.querySelector('.sw-widgets.editing')")
    _ = try await second.evaluateJavaScript(
      "[...document.querySelectorAll('.sw-controls button')].find(x => x.textContent.includes('Abbrechen')).click()"
    )
    desktop.action("incidents")
    try await expect(second, "document.querySelector('h1')?.textContent === 'Störungen'")
    try await expect(first, "document.querySelector('h1')?.textContent === 'Dashboard'")
    desktop.toggleFloat()
    try check(second.window?.level == .floating, "Vordergrund")
    desktop.toggleFloat()
    desktop.action("alarm")
    try await expect(
      second, "document.querySelector('.alarmSettings')?.textContent.includes('Alarme dieses Mac')")
    _ = try await second.evaluateJavaScript(
      "[...document.querySelectorAll('.alarmSettings button')].find(x => x.textContent === 'Kritischer Fehler').click()"
    )
    try await expect(
      second, "document.querySelector('[role=alertdialog]')?.textContent.includes('Testgerät')")
    try check(!unexpectedCommand, "Keine Tonausgabe aus einem verborgenen Fenster")
    try await snapshot(second, 1512, 982, "Testalarm")
    second.window?.close()
    try check(closed == 0 && views.count == 1, "Zweites Fenster schließen")

    // Exercise public delegate callbacks without moving a real Dock window,
    // interrupting a user's WebKit process or putting their Mac to sleep.
    guard let window = first.window else { throw Failure("Hauptfenster") }
    _ = try await first.evaluateJavaScript(
      """
      window.addEventListener('stagewatch-command', e => {
        if (e.detail.action === 'window') window.activeFlag = e.detail.active
        if (e.detail.action === 'wake') window.wakeFlag = true
      })
      """)
    window.delegate?.windowDidMiniaturize?(Notification(name: NSWindow.didMiniaturizeNotification))
    try await expect(first, "window.activeFlag === false")
    window.delegate?.windowDidDeminiaturize?(
      Notification(name: NSWindow.didDeminiaturizeNotification))
    desktop.wake()
    try await expect(first, "window.activeFlag === true && window.wakeFlag")
    first.navigationDelegate?.webViewWebContentProcessDidTerminate?(first)
    let recovered = try await view(except: first)
    try await expect(recovered, "document.body.textContent.includes('Verbunden')")
    desktop.action("incidents")
    try await expect(recovered, "document.querySelector('h1')?.textContent === 'Störungen'")
    try await wait("Fenstertitel") { window.title.contains("Störungen") }
    let previousFrame = window.frame
    window.close()
    try check(closed == 1 && !desktop.hasWindows && views.isEmpty, "Letztes Fenster schließen")
    desktop.openMain(restore: true)
    let reopened = try await view()
    try await expect(
      reopened,
      "stagewatchDesktop.page === 3 && stagewatchDesktop.production > 0 && document.querySelector('h1')?.textContent === 'Störungen'"
    )
    try check(reopened.window?.frame == previousFrame, "Fenstergeometrie")
    try check(selected > 0, "Ausgewählte Produktion")
    desktop.openNew()
    let another = try await view(except: reopened)
    desktop.action("dashboard")
    try await expect(another, "document.querySelector('h1')?.textContent === 'Dashboard'")
    try await wait("Zweite Ansicht gespeichert") {
      another.window?.title.contains("Dashboard") == true
    }

    try await signal("stop", "stopped")
    try await expect(reopened, "document.body.textContent.includes('Serververbindung verloren')")
    desktop.offline("Server gestoppt")
    try check(views.isEmpty, "Kein aktiver Webinhalt ohne Server")
    desktop.shutdown()
    desktop.openMain(restore: true)
    try await signal("start", "started")
    desktop.connect(base)
    let restarted = try await view()
    let companion = try await view(except: restarted)
    try await expect(companion, "document.querySelector('.credentials')")
    try await login(restarted, password, setup: false)
    try await expect(companion, "document.body.textContent.includes('Verbunden')")
    var restored = Set<String>()
    for web in [restarted, companion] {
      if let title = try await web.evaluateJavaScript("document.querySelector('h1')?.textContent")
        as? String
      {
        restored.insert(title)
      }
    }
    try check(restored == ["Störungen", "Dashboard"], "Ansichten nach Neustart")
    desktop.shutdown()
    try check(!desktop.hasWindows && views.isEmpty, "Fenster schließen")
    print(
      "WKWebView bestanden: Ersteinrichtung, Navigation, Skalierung, Alarmdialog, zwei Fenster, Wiederherstellung und Serverneustart. Minimierung, Wake und WebKit-Abbruch per Delegate simuliert."
    )
  }
}
