// The launcher receives this data exclusively from its own server's output pipe.
// No window, login cookie, device connection or additional WebSocket is needed.
import AppKit
import UserNotifications

private enum Signal: Int {
  case ok, unknown, warning, error, critical

  var label: String {
    switch self {
    case .ok: return "Keine Alarme"
    case .unknown: return "Unvollständig"
    case .warning: return "Warnung"
    case .error: return "Fehler"
    case .critical: return "Kritische Störung"
    }
  }

  var color: NSColor {
    switch self {
    case .ok: return NSColor(srgbRed: 0.29, green: 0.85, blue: 0.61, alpha: 1)
    case .unknown: return NSColor(srgbRed: 0.59, green: 0.64, blue: 0.70, alpha: 1)
    case .warning: return NSColor(srgbRed: 1, green: 0.74, blue: 0.33, alpha: 1)
    case .error, .critical: return NSColor(srgbRed: 1, green: 0.41, blue: 0.43, alpha: 1)
    }
  }
}

private struct DesktopAlert: Decodable, Hashable {
  let id: Int
  let level: String
  var signal: Signal {
    switch level {
    case "critical": return .critical
    case "error": return .error
    default: return .warning
    }
  }
  var identifier: String { "StageWatch.\(id).\(level)" }
}

private struct MenuIssue: Decodable, Equatable {
  let name, level, reason: String
  let acknowledged: Bool
}

private final class IssueDocument: NSView {
  override var isFlipped: Bool { true }
}

private struct ProductionSummary: Decodable {
  let id, total, online, warnings, errors, critical, recording, required: Int
  let name, mode, phase: String
  let demo: Bool
  let incomplete: Bool
  let incidentLevel: String?
  let firstCritical: Int?
  let alerts: [DesktopAlert]
  let issues: [MenuIssue]?

  var active: Bool { mode == "active" }
  var signal: Signal {
    if !active { return .unknown }
    if critical > 0 { return .critical }
    if errors > 0 || incidentLevel == "error" { return .error }
    if warnings > 0 || incidentLevel == "warning" { return .warning }
    return total > 0 && !incomplete && recording == required ? .ok : .unknown
  }
  var state: String {
    switch mode {
    case "draft": return "Entwurf"
    case "paused": return "Pausiert"
    case "archived": return "Archiviert"
    default: return signal.label
    }
  }
  var rec: String {
    guard active else { return "–" }
    return required > 0 ? "\(recording)/\(required) bestätigt" : "Kein REC-Soll"
  }
}

private struct DesktopPulse: Decodable {
  let ok, lan: Bool
  let remoteURLs: [String]?
  let productions: [ProductionSummary]
  var monitored: [ProductionSummary] {
    let active = productions.filter(\.active)
    let real = active.filter { !$0.demo }
    return real.isEmpty ? active : real
  }
}

@MainActor
final class DesktopStatus: NSObject, UNUserNotificationCenterDelegate, NSPopoverDelegate {
  var action: ((String) -> Void)?
  var contextMenu: NSMenu?
  private let item: NSStatusItem?
  let menuButton: NSButton
  let popover = NSPopover()
  private(set) var badge: String?
  private var labels = [String: NSTextField]()
  private var selection = 0
  private var options: [String: Any] = [:]
  private var pulse: DesktopPulse?
  private var message = "Server startet …"
  private var center: UNUserNotificationCenter?
  private var authorized = false
  private var previous = Set<DesktopAlert>()
  private let turquoise = NSColor(srgbRed: 0.34, green: 0.86, blue: 0.79, alpha: 1)
  private let issueList = NSScrollView()
  private var listHeight: NSLayoutConstraint!
  private var pendingIssues: [MenuIssue] = []
  private var displayed: [MenuIssue] = []
  private let contentWidth: CGFloat = 324
  private let criticalButton = NSButton()
  private var criticalAction: String?

  // An off-screen instance can exercise the same native controls in the build
  // without publishing an item, updating the Dock or asking for permission.
  init(install: Bool = true) {
    item = install ? NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength) : nil
    menuButton = item?.button ?? NSButton()
    super.init()
    if install, Bundle.main.bundleURL.pathExtension == "app", Bundle.main.bundleIdentifier != nil {
      center = UNUserNotificationCenter.current()
      center?.delegate = self
    }
    menuButton.image = Self.wave()
    menuButton.imagePosition = .imageLeading
    menuButton.target = self
    menuButton.action = #selector(toggle)
    menuButton.sendAction(on: [.leftMouseUp, .rightMouseUp])
    makePopover()
    render()
  }

  private static func wave() -> NSImage {
    let image = NSImage(size: NSSize(width: 23, height: 18), flipped: false) { _ in
      let path = NSBezierPath()
      path.lineCapStyle = .round
      path.lineJoinStyle = .round
      path.lineWidth = 1.9
      path.move(to: NSPoint(x: 1, y: 8))
      for point in [(3, 8), (5, 11), (7, 6), (10, 17), (13, 1), (16, 12), (18, 8), (22, 8)] {
        path.line(to: NSPoint(x: point.0, y: point.1))
      }
      NSColor.black.setStroke()
      path.stroke()
      return true
    }
    image.isTemplate = true
    return image
  }

  private func option(_ name: String, _ fallback: Bool = false) -> Bool {
    options[name] as? Bool ?? fallback
  }

  func preferences(_ prefs: [String: Any]) {
    let wasEnabled = option("notifications")
    options = prefs
    let enabled = option("notifications")
    if enabled && !wasEnabled {
      center?.requestAuthorization(options: [.alert]) { [weak self] allowed, _ in
        DispatchQueue.main.async {
          guard let self, self.option("notifications") else { return }
          self.authorized = allowed
          self.render()
        }
      }
    } else if !enabled && wasEnabled {
      authorized = false
      center?.removeAllDeliveredNotifications()
      center?.removeAllPendingNotificationRequests()
    }
    render()
  }

  func select(_ production: Int) {
    guard selection != production else { return }
    selection = production
    render()
  }

  func offline(_ reason: String) {
    guard pulse != nil || reason != message else { return }
    pulse = nil
    message = reason
    render()
  }

  func update(_ payload: Data) {
    guard let next = try? JSONDecoder().decode(DesktopPulse.self, from: payload), next.ok else {
      offline("Überwachung gestört")
      return
    }
    pulse = next
    render()
    notify(next.monitored)
  }

  private func render() {
    let monitored = pulse?.monitored ?? []
    let current = pulse?.productions.first { $0.id == selection } ?? monitored.first
      ?? pulse?.productions.first
    let totalCritical = monitored.reduce(0) { $0 + $1.critical }
    let worst = monitored.map(\.signal).max { $0.rawValue < $1.rawValue } ?? .unknown
    // A healthy simulation must not make an inactive selection look live.
    let overall: Signal = worst == .ok && current?.active != true ? .unknown : worst
    badge = totalCritical > 0 ? String(totalCritical) : nil
    if item != nil, NSApp.dockTile.badgeLabel != badge { NSApp.dockTile.badgeLabel = badge }
    let server = pulse.map {
      $0.remoteURLs?.isEmpty == false ? "Fernzugriff aktiv" : ($0.lan ? "Lokal und LAN" : "Lokal verbunden")
    } ?? message
    var segments = [String]()
    if let current {
      if current.demo { segments.append("Demo") }
      if option("menuStatus", true) {
        segments.append(current.active ? "\(current.total) Geräte" : current.state)
      }
      if current.active && current.warnings > 0 && option("menuWarnings") { segments.append("\(current.warnings) Warn.") }
      if current.active && current.errors > 0 && option("menuErrors", true) {
        segments.append("\(current.errors) Fehler")
      }
      if option("menuCritical", true) && totalCritical > 0 { segments.append("\(totalCritical) krit.") }
      if current.active && option("menuRecording") {
        segments.append(current.required > 0 ? "REC \(current.recording)/\(current.required)" : "REC –")
      }
      if option("menuPhase") { segments.append(String(current.phase.prefix(20))) }
    } else {
      segments = ["–"]
    }
    menuButton.title = segments.isEmpty ? "" : " " + segments.joined(separator: " · ")
    menuButton.contentTintColor = option("menuStatus", true) || pulse == nil ? overall.color : turquoise
    let summary = pulse == nil ? message : "\(overall.label) · \(totalCritical) kritisch"
    menuButton.toolTip = "StageWatch · \(summary)\nRechtsklick für Servermenü"
    menuButton.setAccessibilityLabel("StageWatch · \(summary)")
    show("Produktion", current.map { ($0.demo ? "Demo · " : "") + $0.name })
    show("Betriebsphase", current?.phase, turquoise)
    show("Gesamtstatus", current?.state, current?.signal.color ?? Signal.unknown.color)
    show("Geräte online", current.flatMap { $0.active ? "\($0.online) von \($0.total)" : nil })
    show("Aufnahme", current?.rec)
    show("Server", server, pulse == nil ? Signal.warning.color : Signal.ok.color)
    show("Mitteilungen", option("notifications") ? (authorized ? "Aktiv" : "Freigabe prüfen") : "Aus")
    pendingIssues = current?.active == true ? current?.issues ?? [] : []
    if popover.isShown { prepareIssues() }
    let target = monitored.first { $0.id == selection && $0.critical > 0 }
      ?? monitored.first { $0.critical > 0 }
    criticalAction = target.flatMap { p in p.firstCritical.map { "incidents:\(p.id):\($0)" } }
    criticalButton.isEnabled = criticalAction != nil
    let scope = monitored.first?.demo == true ? "Demo" : "aktive Produktionen"
    criticalButton.title = pulse == nil ? "Kritische Störungen unbekannt"
      : "\(totalCritical) kritisch · \(scope)"
    criticalButton.contentTintColor = totalCritical > 0 ? Signal.critical.color : nil
  }

  func updateWake(local: String, lights: [String]) {
    func display(_ key: String, _ state: String) {
      switch state {
      case "on": show(key, "Wachschutz aktiv", Signal.ok.color)
      case "off": show(key, "Wachschutz aus")
      case "error": show(key, "Wachschutz fehlerhaft", Signal.error.color)
      case "mixed": show(key, "Wachschutz gemischt", Signal.warning.color)
      default: show(key, "Wachschutz unbekannt", Signal.warning.color)
      }
    }
    display("Haupt-Mac", local)
    let states = Set(lights)
    if states.contains("error") {
      display("Licht-Mac", "error")
    } else if states == ["on", "off"] {
      display("Licht-Mac", "mixed")
    } else {
      display("Licht-Mac", states.count == 1 ? lights[0] : "unknown")
    }
  }

  private func show(_ key: String, _ value: String?, _ color: NSColor = .labelColor) {
    guard let label = labels[key] else { return }
    label.stringValue = value ?? "–"
    label.toolTip = value
    label.textColor = color
  }

  func prepareIssues() {
    let issues = pendingIssues
    guard displayed != issues, let stack = popover.contentViewController?.view else { return }
    displayed = issues
    let rowHeight: CGFloat = 43
    let height = CGFloat(issues.count) * rowHeight
    let document = IssueDocument(frame: NSRect(x: 0, y: 0, width: contentWidth - 16, height: height))
    for (index, issue) in issues.enumerated() {
      let top = CGFloat(index) * rowHeight
      let level: Signal = issue.level == "critical" ? .critical : issue.level == "error" ? .error : .warning
      func label(_ text: String, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ size: CGFloat,
                 _ color: NSColor, _ weight: NSFont.Weight) {
        let field = NSTextField(labelWithString: text)
        field.font = .systemFont(ofSize: size, weight: weight)
        field.textColor = color
        field.maximumNumberOfLines = 1
        field.lineBreakMode = .byTruncatingTail
        field.frame = NSRect(x: x, y: top + y, width: w, height: 17)
        field.toolTip = text
        document.addSubview(field)
      }
      label(level == .critical ? "Kritisch" : level.label, 0, 3, 68, 12, level.color, .semibold)
      label(issue.name, 71, 2, contentWidth - 87, 13, .labelColor, .semibold)
      let detail = (issue.acknowledged ? "Quittiert · " : "") + issue.reason
      label(detail, 71, 20, contentWidth - 87, 12, .secondaryLabelColor, .regular)
    }
    issueList.documentView = document
    listHeight.constant = min(height, 4 * rowHeight)
    issueList.isHidden = issues.isEmpty
    stack.layoutSubtreeIfNeeded()
    let size = stack.fittingSize
    stack.setFrameSize(size)
    popover.contentViewController?.preferredContentSize = size
    popover.contentSize = size
    issueList.contentView.scroll(to: .zero)
  }

  private func makePopover() {
    let width = contentWidth
    let stack = NSStackView()
    stack.orientation = .vertical
    stack.spacing = 10
    stack.edgeInsets = NSEdgeInsets(top: 16, left: 16, bottom: 14, right: 16)
    stack.wantsLayer = true
    stack.layer?.backgroundColor = NSColor(srgbRed: 0.075, green: 0.094, blue: 0.125, alpha: 1).cgColor
    func add(_ view: NSView) {
      stack.addArrangedSubview(view)
      view.widthAnchor.constraint(equalToConstant: width).isActive = true
    }
    let brand = NSTextField(labelWithString: "StageWatch")
    brand.font = .systemFont(ofSize: 17, weight: .bold)
    let mark = NSImageView(image: Self.wave())
    mark.contentTintColor = turquoise
    let header = NSStackView(views: [mark, brand, NSView()])
    add(header)
    let rows = ["Produktion", "Betriebsphase", "Gesamtstatus", "Geräte online", "Aufnahme",
                "Haupt-Mac", "Licht-Mac", "Server", "Mitteilungen"].map { key -> [NSView] in
      let name = NSTextField(labelWithString: key)
      name.textColor = .secondaryLabelColor
      let label = NSTextField(labelWithString: "–")
      label.font = .monospacedDigitSystemFont(ofSize: 13, weight: .medium)
      label.alignment = .right
      label.lineBreakMode = .byTruncatingTail
      label.maximumNumberOfLines = 1
      label.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
      labels[key] = label
      return [name, label]
    }
    let grid = NSGridView(views: rows)
    grid.column(at: 0).width = 104
    grid.xPlacement = .fill
    grid.rowSpacing = 7
    add(grid)
    issueList.drawsBackground = false
    issueList.hasVerticalScroller = true
    issueList.autohidesScrollers = true
    issueList.setAccessibilityLabel("Offene Störungen")
    listHeight = issueList.heightAnchor.constraint(equalToConstant: 0)
    listHeight.isActive = true
    add(issueList)
    issueList.isHidden = true
    criticalButton.target = self
    criticalButton.action = #selector(openCritical)
    criticalButton.bezelStyle = .rounded
    add(criticalButton)
    let separator = NSBox()
    separator.boxType = .separator
    add(separator)
    for (title, symbol, command) in [
      ("Dashboard öffnen", "rectangle.grid.2x2", "dashboard"),
      ("Monitoring-Fenster öffnen", "display", "monitor"),
      ("Einstellungen", "gearshape", "settings"),
      ("Diagnose", "stethoscope", "diagnostics"),
      ("Servermenü", "ellipsis.circle", "server"),
    ] {
      let button = NSButton(title: title, target: self, action: #selector(choose(_:)))
      button.identifier = NSUserInterfaceItemIdentifier(command)
      button.bezelStyle = .rounded
      button.image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil)
      button.imagePosition = .imageLeading
      button.imageHugsTitle = true
      add(button)
    }
    stack.frame.size = stack.fittingSize
    let controller = NSViewController()
    controller.view = stack
    controller.preferredContentSize = stack.frame.size
    popover.contentViewController = controller
    popover.appearance = NSAppearance(named: .darkAqua)
    popover.delegate = self
    popover.behavior = .applicationDefined
    popover.animates = false
  }

  private var dismissMonitors: [Any] = []

  func popoverDidShow(_ notification: Notification) {
    let clicks: NSEvent.EventTypeMask = [.leftMouseDown, .rightMouseDown, .otherMouseDown]
    if let local = NSEvent.addLocalMonitorForEvents(matching: [clicks, .keyDown], handler: { [weak self] event in
      guard let self else { return event }
      if event.type == .keyDown {
        guard event.keyCode == 53 else { return event }
        self.popover.performClose(nil)
        return nil
      }
      if event.window !== self.popover.contentViewController?.view.window &&
          event.window !== self.menuButton.window {
        self.popover.performClose(nil)
      }
      return event
    }) { dismissMonitors.append(local) }
    if let global = NSEvent.addGlobalMonitorForEvents(matching: clicks, handler: { [weak self] _ in
      self?.popover.performClose(nil)
    }) { dismissMonitors.append(global) }
  }

  func popoverDidClose(_ notification: Notification) {
    dismissMonitors.forEach { NSEvent.removeMonitor($0) }
    dismissMonitors.removeAll()
  }

  @objc private func toggle() {
    guard let button = item?.button else { return }
    let event = NSApp.currentEvent
    if event?.type == .rightMouseUp || event?.modifierFlags.contains(.control) == true {
      serverMenu()
    } else if popover.isShown {
      popover.performClose(nil)
    } else {
      prepareIssues()
      popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
    }
  }

  private func serverMenu() {
    popover.performClose(nil)
    guard let button = item?.button else { return }
    contextMenu?.popUp(positioning: nil, at: .zero, in: button)
  }

  @objc private func openCritical() {
    popover.performClose(nil)
    if let criticalAction { action?(criticalAction) }
  }

  @objc private func choose(_ sender: NSButton) {
    guard let command = sender.identifier?.rawValue else { return }
    popover.performClose(nil)
    if command == "server" { serverMenu() } else { action?(command) }
  }

  private func notify(_ productions: [ProductionSummary]) {
    let eligible = Set(productions.flatMap(\.alerts))
    let changed = eligible.subtracting(previous)
    let removed = previous.subtracting(eligible)
    previous = eligible
    if !removed.isEmpty && authorized {
      center?.removeDeliveredNotifications(withIdentifiers: removed.map(\.identifier))
    }
    // One banner for concurrent failures. An escalation of the same ID is new.
    guard let alert = changed.max(by: {
      ($0.signal.rawValue, $0.id) < ($1.signal.rawValue, $1.id)
    }), let production = productions.first(where: { $0.alerts.contains(alert) }) else { return }
    if item != nil && alert.level == "critical" && option("dockAttention") && !NSApp.isActive {
      NSApp.requestUserAttention(.informationalRequest)
    }
    guard option("notifications"), authorized else { return }
    let content = UNMutableNotificationContent()
    content.title = (production.demo ? "Demo · " : "") + alert.signal.label
    content.body = "Störung #\(alert.id) anzeigen"
      + (changed.count > 1 ? " · \(changed.count - 1) weitere Meldungen" : "")
    content.userInfo = ["production": production.id, "incident": alert.id]
    content.threadIdentifier = "stagewatch.incidents"
    content.sound = nil
    center?.add(UNNotificationRequest(identifier: alert.identifier, content: content, trigger: nil))
  }

  nonisolated func userNotificationCenter(
    _ center: UNUserNotificationCenter, willPresent notification: UNNotification,
    withCompletionHandler completion: @escaping (UNNotificationPresentationOptions) -> Void
  ) {
    completion([.banner, .list])
  }

  nonisolated func userNotificationCenter(
    _ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
    withCompletionHandler completion: @escaping () -> Void
  ) {
    defer { completion() }
    let data = response.notification.request.content.userInfo
    guard response.actionIdentifier == UNNotificationDefaultActionIdentifier,
      let pid = data["production"] as? Int, pid > 0,
      let iid = data["incident"] as? Int, iid > 0
    else { return }
    DispatchQueue.main.async { [weak self] in self?.action?("incidents:\(pid):\(iid)") }
  }
}
