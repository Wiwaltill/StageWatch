// Native menu process. Only this process controls the bundled local server.
import AppKit
import CoreImage
import Network
import ServiceManagement

private struct Health: Decodable {
  let ok: Bool
  let incidents: Int
  let audible: [Audible]
  let show: Bool
  let lan: Bool
  let wake: Bool?
  let lightWake: [String]?
  let remoteURLs: [String]?
  let remoteError: String?
  let loginError: String?
}

private struct Settings: Codable {
  var host = "127.0.0.1"
  var port = 8765
  var cert = ""
  var key = ""
  var lan: Bool { host != "127.0.0.1" }
  var localURL: String { "\(lan ? "https" : "http")://127.0.0.1:\(port)" }
  var browserURL: String { lan ? "https://\(host):\(port)" : localURL }
}

private final class FileButton: NSButton {
  weak var field: NSTextField?
}

@MainActor final class StageWatch: NSObject, NSApplicationDelegate, NSMenuDelegate {
  #if LAUNCHER_TEST
    let windows = DesktopWindows(ephemeral: true)
    private let status = DesktopStatus(install: false)
    private let data = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
    var settled: Bool { fresh && health?.show == false }
  #else
    private let windows = DesktopWindows()
    private let status = DesktopStatus()
    private let data = FileManager.default.homeDirectoryForCurrentUser
      .appendingPathComponent("Library/Application Support/StageWatch")
  #endif
  private let showWake = ShowWake()
  private let preferencesModel = Preferences()
  private let menuBar = ApplicationMenu()
  private let alarm = LocalAlarm()
  private var lock: Int32 = -1
  private let menu = NSMenu()
  private var remoteFlag: URL { data.appendingPathComponent("remote.enabled") }
  private var settingsURL: URL { data.appendingPathComponent("launcher.json") }
  private var config = Settings()
  private var process: Process?
  private var quitting = false
  private var restart = false
  private var wanted = false
  private var sleeping = false
  private var attempts = 0
  private var waitForNetwork = false
  private var errorText: String?
  private var health: Health?
  private var lastHealth = Date.distantPast
  private var fresh: Bool { Date().timeIntervalSince(lastHealth) < 10 && health?.ok == true }
  private var accepting = false
  private var buffer = Data()
  private let path = NWPathMonitor()
  private var retry: Timer?

  func applicationDidFinishLaunching(_ notification: Notification) {
    umask(0o077)
    NSApp.appearance = NSAppearance(named: .darkAqua)
    NSWindow.allowsAutomaticWindowTabbing = false
    menuBar.command = { [weak self] cmd in self?.handle(cmd) }
    menuBar.install()
    status.contextMenu = menu
    status.action = { [weak self] cmd in
      if cmd == "monitor" { self?.windows.openNew() }
      self?.handle(cmd)
    }
    preferencesModel.action = { [weak self] cmd in
      guard let self else { return }
      if cmd == "remoteToggle" { self.toggleRemote() }
      else if cmd == "remoteExport" { self.exportCertificate() }
      else if let url = self.preferencesModel.remoteURLs.first(where: { cmd == "remoteQR:" + $0 }) {
        self.showQR(url)
      } else { self.handle(cmd) }
    }
    preferencesModel.changed = { [weak self] in self?.applyPreferences() }
    windows.onCommand = { [weak self] cmd in self?.handle(cmd) }
    windows.onSelection = { [weak self] id in self?.status.select(id) }
    windows.onLastClose = { [weak self] in
      guard let self, !self.preferencesModel.enabled("background"), !self.quitting else { return }
      DispatchQueue.main.async { if !self.windows.hasWindows { NSApp.terminate(nil) } }
    }
    applyPreferences()
    do {
      try FileManager.default.createDirectory(at: data, withIntermediateDirectories: true)
      lock = Darwin.open(data.appendingPathComponent("desktop.lock").path, O_CREAT | O_RDWR, 0o600)
      guard lock >= 0, flock(lock, LOCK_EX | LOCK_NB) == 0 else {
        failure("StageWatch ist bereits geöffnet oder der Datenordner ist gesperrt.")
        NSApp.terminate(nil)
        return
      }
      preferencesModel.remote = FileManager.default.fileExists(atPath: remoteFlag.path)
      if FileManager.default.fileExists(atPath: settingsURL.path) {
        config = try JSONDecoder().decode(Settings.self, from: Data(contentsOf: settingsURL))
      }
    } catch { failure("Einstellungen konnten nicht gelesen werden. Bitte prüfen.") }
    menu.delegate = self
    menu.autoenablesItems = false
    accepting = true
    if preferencesModel.enabled("open") {
      windows.openMain(restore: preferencesModel.enabled("restore"))
    }
    let notifications = NSWorkspace.shared.notificationCenter
    notifications.addObserver(
      self, selector: #selector(sleep), name: NSWorkspace.willSleepNotification, object: nil)
    notifications.addObserver(
      self, selector: #selector(wake), name: NSWorkspace.didWakeNotification, object: nil)
    path.pathUpdateHandler = { [weak self] network in
      if network.status == .satisfied {
        DispatchQueue.main.async { self?.resumeNetwork() }
      }
    }
    path.start(queue: DispatchQueue.main)
    Timer.scheduledTimer(withTimeInterval: 3, repeats: true) { [weak self] _ in
      DispatchQueue.main.async { self?.refresh() }
    }
    if errorText == nil { start() } else { refresh() }
  }

  private func applyPreferences() {
    let settings = preferencesModel.options
    updateWake()
    status.preferences(settings)
    alarm.preferences(settings)
    windows.setPreferences(settings)
  }
  func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool
  {
    guard accepting, !quitting else { return false }
    windows.openMain(restore: preferencesModel.enabled("restore"))
    return false
  }
  func applicationWillTerminate(_ notification: Notification) {
    showWake.stop()
    path.cancel()
    retry?.invalidate()
    windows.shutdown()
    if lock >= 0 { Darwin.close(lock) }
  }
  private func handle(_ action: String) {
    guard !quitting else { return }
    switch action {
    case "settings", "preferences", "refresh": preferences()
    case "network": settings()
    case "start", "retry": start()
    case "stop": stop()
    case "restart": relaunch()
    case "folder": folder()
    case "logs":
      NSWorkspace.shared.open(
        FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(
          "Library/Logs/StageWatch"))
    case "qr": if fresh && health?.lan == true { qr() }
    case "login":
      login()
      preferencesModel.login = SMAppService.mainApp.status == .enabled
    case "quit": quit()
    case "about": about()
    case "help":
      if let url = Bundle.main.url(forResource: "Benutzerhandbuch", withExtension: "txt") {
        NSWorkspace.shared.open(url)
      }
    case "new": windows.openNew()
    case "fullscreen": windows.toggleFullScreen()
    case "float": windows.toggleFloat()
    case "testSound": alarm.play()
    default:
      if !NSApp.isActive { NSApp.activate(ignoringOtherApps: true) }
      windows.action(action)
    }
  }

  private func dialog(_ title: String, _ detail: String = "") -> NSAlert {
    let alert = NSAlert()
    alert.messageText = title
    alert.informativeText = detail
    return alert
  }
  private func failure(_ text: String) {
    errorText = text
    refresh()
    windows.offline(text)
  }

  private func row(_ title: String, _ selector: Selector? = nil, enabled: Bool = true) {
    let line = menu.addItem(withTitle: title, action: selector, keyEquivalent: "")
    line.target = self
    line.isEnabled = selector != nil && enabled
  }

  private func updateWake() {
    let mode = preferencesModel.options["wakeMode"] as? String ?? "Automatisch"
    showWake.update(mode: mode, demand: fresh ? health?.wake : nil)
    preferencesModel.wake = ShowWake.label(showWake.status) + (fresh ? "" : " · Kein Serverkontakt")
    let lights = fresh ? (health?.lightWake ?? []) : []
    status.updateWake(local: showWake.status, lights: lights)
    preferencesModel.lights = lights.map(ShowWake.label)
  }

  private func refresh() {
    updateWake()
    let state =
      fresh
      ? (health?.show == true ? "Server aktiv · Show" : "Server aktiv")
      : (errorText ?? (process == nil ? "Server gestoppt" : "Warte auf Server …"))
    if !fresh { status.offline(state) }
    preferencesModel.server = state
    preferencesModel.remoteURLs = fresh && preferencesModel.remote ? health?.remoteURLs ?? [] : []
    preferencesModel.loginError = health?.loginError
    preferencesModel.remoteError = fresh ? health?.remoteError : "Kein Serverkontakt"
    preferencesModel.lan = fresh && health?.lan == true
    preferencesModel.network =
      config.lan
      ? "TLS · " + config.browserURL + (preferencesModel.lan ? "" : " · LAN nicht erreichbar")
      : "Nur lokal · Port " + String(config.port)
  }

  func menuNeedsUpdate(_ menu: NSMenu) {
    menu.removeAllItems()
    let live = process != nil
    let summary =
      fresh
      ? "\(health?.show == true ? "Show aktiv" : "Online") · Störungen \(health?.incidents ?? 0)"
      : errorText ?? (live ? "Warte auf Server …" : "Server gestoppt")
    row("StageWatch · " + summary)
    row("Im Browser öffnen", #selector(local), enabled: fresh)
    if config.lan {
      row("LAN im Browser öffnen", #selector(lanBrowser), enabled: fresh && health?.lan == true)
      row("QR-Code für iPad …", #selector(qr), enabled: fresh && health?.lan == true)
    } else {
      row("LAN deaktiviert")
    }
    menu.addItem(.separator())
    row("Dashboard öffnen", #selector(dashboard), enabled: fresh)
    row("Einstellungen öffnen", #selector(preferences), enabled: fresh)
    row("Diagnose exportieren", #selector(export), enabled: fresh)
    row("Datenordner öffnen", #selector(folder))
    row("Servereinstellungen …", #selector(settings))
    row("Bei Anmeldung starten", #selector(login))
    menu.items.last?.state = SMAppService.mainApp.status == .enabled ? .on : .off
    menu.addItem(.separator())
    row("Server starten", #selector(start), enabled: !live)
    row("Server stoppen", #selector(stop), enabled: live || wanted)
    row("Server neu starten", #selector(relaunch), enabled: live)
    menu.addItem(.separator())
    row("Über StageWatch", #selector(about))
    row("StageWatch beenden", #selector(quit))
  }

  @objc private func local() {
    if let url = URL(string: config.localURL) { NSWorkspace.shared.open(url) }
  }
  @objc private func lanBrowser() {
    if let url = URL(string: config.browserURL) { NSWorkspace.shared.open(url) }
  }
  @objc private func dashboard() { handle("dashboard") }
  @objc private func preferences() {
    NSApp.activate(ignoringOtherApps: true)
    preferencesModel.open()
  }
  @objc private func export() { handle("diagnosticExport") }
  @objc private func folder() { NSWorkspace.shared.open(data) }
  @objc private func quit() { NSApp.terminate(nil) }
  @objc private func about() {
    let version = Bundle.main.infoDictionary?["StageWatchVersion"] as? String ?? "–"
    dialog(
      "StageWatch \(version)",
      "Apple Silicon · Lokales FOH-Monitoring\nProtokolle unter ~/Library/Logs/StageWatch"
    ).runModal()
  }
  private func toggleRemote() {
    do {
      if preferencesModel.remote {
        try FileManager.default.removeItem(at: remoteFlag)
      } else {
        try Data("display".utf8).write(to: remoteFlag, options: .atomic)
      }
      preferencesModel.remote.toggle()
      preferencesModel.remoteURLs = []
      preferencesModel.remoteError = nil
    } catch { dialog("Fernzugriff konnte nicht geändert werden", error.localizedDescription).runModal() }
  }

  private func exportCertificate() {
    let panel = NSSavePanel()
    panel.nameFieldStringValue = "StageWatch.cer"
    guard panel.runModal() == .OK, let url = panel.url else { return }
    do {
      let certificate = try Data(contentsOf: data.appendingPathComponent("RemoteTLS/StageWatch.cer"))
      try certificate.write(to: url, options: .atomic)
    } catch { dialog("Zertifikat konnte nicht gesichert werden", error.localizedDescription).runModal() }
  }

  @objc private func qr() { showQR(config.browserURL) }

  private func showQR(_ url: String) {
    guard let filter = CIFilter(name: "CIQRCodeGenerator") else { return }
    filter.setValue(Data(url.utf8), forKey: "inputMessage")
    guard let image = filter.outputImage?.transformed(by: CGAffineTransform(scaleX: 8, y: 8)),
      let cg = CIContext().createCGImage(image, from: image.extent)
    else { return }
    let view = NSImageView(
      frame: CGRect(x: 0, y: 0, width: image.extent.width + 32, height: image.extent.height + 32))
    view.wantsLayer = true
    view.layer?.backgroundColor = NSColor.white.cgColor
    view.image = NSImage(cgImage: cg, size: image.extent.size)
    let alert = dialog("Auf dem iPad öffnen", url)
    alert.accessoryView = view
    alert.runModal()
  }
  @objc private func login() {
    do {
      let service = SMAppService.mainApp
      if service.status == .enabled {
        try service.unregister()
      } else if service.status == .requiresApproval {
        SMAppService.openSystemSettingsLoginItems()
      } else {
        try service.register()
      }
    } catch { dialog("Anmeldeobjekte prüfen", error.localizedDescription).runModal() }
  }

  @objc private func settings() {
    let alert = dialog(
      "Servereinstellungen",
      "Standard ist 127.0.0.1. Für LAN die feste IPv4 dieses Mac, Zertifikatskette und privaten PEM-Schlüssel wählen. Speichern startet den Server neu."
    )
    let host = NSTextField(string: config.host)
    let port = NSTextField(string: String(config.port))
    let cert = NSTextField(string: config.cert)
    let key = NSTextField(string: config.key)
    let chooseCert = FileButton(title: "Zertifikat …", target: self, action: #selector(choose(_:)))
    let chooseKey = FileButton(title: "Schlüssel …", target: self, action: #selector(choose(_:)))
    chooseCert.field = cert
    chooseKey.field = key
    let grid = NSGridView(views: [
      [NSTextField(labelWithString: "IPv4"), host],
      [NSTextField(labelWithString: "Port"), port],
      [chooseCert, cert],
      [chooseKey, key],
    ])
    for field in [host, port, cert, key] {
      field.cell?.isScrollable = true
      field.widthAnchor.constraint(equalToConstant: 260).isActive = true
    }
    grid.frame.size = grid.fittingSize
    alert.accessoryView = grid
    alert.addButton(withTitle: "Speichern und starten")
    alert.addButton(withTitle: "Abbrechen")
    guard alert.runModal() == .alertFirstButtonReturn else { return }
    var addr = in_addr()
    guard inet_pton(AF_INET, host.stringValue, &addr) == 1, host.stringValue != "0.0.0.0",
      let validPort = Int(port.stringValue), (1024...65535).contains(validPort),
      host.stringValue == "127.0.0.1" || (!key.stringValue.isEmpty && !cert.stringValue.isEmpty)
    else {
      dialog(
        "Ungültige Eingabe", "IPv4, Port (1024–65535) und gegebenenfalls beide PEM-Dateien angeben."
      ).runModal()
      return
    }
    guard confirm() else { return }
    let value = Settings(
      host: host.stringValue, port: validPort, cert: cert.stringValue, key: key.stringValue)
    do { try JSONEncoder().encode(value).write(to: settingsURL, options: .atomic) } catch {
      dialog("Speichern fehlgeschlagen", error.localizedDescription).runModal()
      return
    }
    config = value
    shutdown(again: true)
  }
  @objc private func choose(_ button: FileButton) {
    let panel = NSOpenPanel()
    panel.canChooseDirectories = false
    if panel.runModal() == .OK, let url = panel.url {
      button.field?.stringValue = url.path
    }
  }

  private func confirm() -> Bool {
    if process == nil || (fresh && health?.show == false) { return true }
    let alert = dialog(
      fresh ? "Aktive Show" : "Showstatus unbekannt", "Die Überwachung wird unterbrochen.")
    alert.addButton(withTitle: "Abbrechen")
    alert.addButton(withTitle: "Trotzdem fortfahren")
    return alert.runModal() == .alertSecondButtonReturn
  }

  func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
    guard confirm() else { return .terminateCancel }
    guard process != nil else { return .terminateNow }
    quitting = true
    shutdown(again: false)
    return .terminateLater
  }

  @objc private func start() {
    guard process == nil && !quitting else { return }
    wanted = true
    attempts = 0
    launch()
  }
  @objc private func stop() { if confirm() { shutdown(again: false) } }
  @objc private func relaunch() { if confirm() { shutdown(again: true) } }
  private func shutdown(again: Bool) {
    retry?.invalidate()
    wanted = again
    restart = again
    waitForNetwork = false
    if let child = process {
      child.terminate()
      DispatchQueue.global().asyncAfter(deadline: .now() + 20) { [weak child] in
        if let child, child.isRunning {
          kill(child.processIdentifier, SIGKILL)
        }
      }
    } else if again {
      start()
    }
  }
  @objc private func sleep() { sleeping = true }
  @objc private func wake() {
    sleeping = false
    windows.wake()
    lastHealth = .distantPast
    refresh()
    resumeNetwork()
  }
  private func resumeNetwork() {
    if wanted && process == nil && !sleeping && attempts < 3 && waitForNetwork { schedule() }
  }

  private func launch() {
    guard wanted, !sleeping, process == nil, !quitting else { return }
    retry?.invalidate()
    waitForNetwork = false
    restart = false
    errorText = nil
    let child = Process()
    let pipe = Pipe()
    buffer.removeAll()
    child.executableURL = Bundle.main.executableURL?.deletingLastPathComponent()
      .appendingPathComponent("StageWatchServer")
    var environment = ProcessInfo.processInfo.environment
    environment["STAGEWATCH_DEBUG"] = preferencesModel.enabled("debugLogging") ? "1" : "0"
    environment["STAGEWATCH_HISTORY_DAYS"] = String(
      preferencesModel.options["historyDays"] as? Int ?? 30)
    environment["STAGEWATCH_ADDRESS"] = config.host
    environment["STAGEWATCH_PORT"] = String(config.port)
    environment["STAGEWATCH_CERT"] = config.cert
    environment["STAGEWATCH_KEY"] = config.key
    environment["STAGEWATCH_PARENT"] = String(getpid())
    #if LAUNCHER_TEST
      precondition(!config.lan && config.port != 8765)
      child.executableURL = URL(fileURLWithPath: CommandLine.arguments[1])
      environment["STAGEWATCH_SUPPORT"] = data.path
      environment["STAGEWATCH_LOG_DIR"] = data.path
    #else
      environment.removeValue(forKey: "STAGEWATCH_SUPPORT")
      environment.removeValue(forKey: "STAGEWATCH_LOG_DIR")
    #endif
    child.environment = environment
    child.standardOutput = pipe
    pipe.fileHandleForReading.readabilityHandler = { [weak self, weak child] handle in
      let bytes = handle.availableData
      if bytes.isEmpty {
        handle.readabilityHandler = nil
        return
      }
      DispatchQueue.main.async {
        guard let owner = self, let active = child, active === owner.process else { return }
        owner.receive(bytes)
      }
    }
    child.terminationHandler = { [weak self] finished in
      pipe.fileHandleForReading.readabilityHandler = nil
      // AppKit runs a nested modal loop for .terminateLater. A callback on
      // the main dispatch queue alone can be blocked by the original Quit.
      self?.perform(
        #selector(StageWatch.finished(_:)), on: Thread.main, with: finished,
        waitUntilDone: false,
        modes: [RunLoop.Mode.default.rawValue, RunLoop.Mode.modalPanel.rawValue])
    }
    do {
      try child.run()
      process = child
      refresh()
    } catch {
      wanted = false
      failure("Serverstart fehlgeschlagen. " + error.localizedDescription)
    }
  }

  private func receive(_ bytes: Data) {
    buffer.append(bytes)
    while let end = buffer.firstIndex(of: 10) {
      let payload = Data(buffer.prefix(upTo: end))
      let status = try? JSONDecoder().decode(Health.self, from: payload)
      buffer.removeSubrange(...end)
      guard let status else { continue }
      health = status
      lastHealth = Date()
      refresh()
      if fresh && !quitting {
        self.status.update(payload)
        alarm.receive(status.audible)
        windows.connect(config.localURL)
      }
    }
    if buffer.count > 1_048_576 { buffer.removeAll() }
  }

  private func schedule() {
    retry?.invalidate()
    let delay = TimeInterval(2 << attempts)
    retry = Timer.scheduledTimer(withTimeInterval: delay, repeats: false) { [weak self] _ in
      DispatchQueue.main.async {
        guard let app = self, app.process == nil, app.wanted else { return }
        if app.sleeping {
          app.waitForNetwork = true
          return
        }
        app.attempts += 1
        app.launch()
      }
    }
  }

  @objc private func finished(_ child: Process) {
    guard child === process else { return }
    process = nil
    health = nil
    if !quitting {
      windows.offline(wanted ? "Verbindung unterbrochen · Warte auf Server …" : "Server gestoppt")
    }
    refresh()
    if quitting {
      NSApp.reply(toApplicationShouldTerminate: true)
      return
    }
    if restart {
      start()
      return
    }
    guard wanted else { return }
    let messages: [Int32: String] = [
      72: "IPv4 oder Port ungültig.",
      74: "Port \(config.port) nicht verfügbar. Bitte anderen Port wählen.",
      75: "Der Server für diesen Datenordner läuft bereits.",
      76: "TLS-Zertifikat und PEM-Schlüssel prüfen. LAN bleibt deaktiviert.",
      77: "LAN-Adresse nicht verfügbar. Netzwerk und Servereinstellungen prüfen.",
      78: "Serverstart fehlgeschlagen. Bitte Protokolle prüfen.",
      79: "Datenbankprüfung fehlgeschlagen. Server bleibt gestoppt. Sicherung prüfen.",
    ]
    if let text = messages[child.terminationStatus] {
      if child.terminationStatus == 77 && attempts < 3 {
        errorText = text
        waitForNetwork = true
        schedule()
      } else {
        wanted = false
        failure(text)
      }
    } else if attempts < 3 {
      errorText = "Neustart \(attempts+1) von 3"
      schedule()
    } else {
      wanted = false
      failure("Server mehrfach abgestürzt. Bitte Serverprotokoll prüfen.")
    }
  }
}

#if !LAUNCHER_TEST
  @main
  struct DesktopApplication {
    @MainActor static func main() {
      let app = NSApplication.shared
      if let id = Bundle.main.bundleIdentifier,
        let existing = NSRunningApplication.runningApplications(withBundleIdentifier: id)
          .first(where: { $0.processIdentifier != getpid() && !$0.isTerminated })
      {
        existing.activate(options: [])
        return
      }
      let delegate = StageWatch()
      app.delegate = delegate
      app.setActivationPolicy(.regular)
      withExtendedLifetime(delegate) { app.run() }
    }
  }

#endif
