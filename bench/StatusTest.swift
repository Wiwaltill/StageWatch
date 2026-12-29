// Off-screen AppKit test. Does not launch a server, create a status item, send
// notifications or modify the user's Dock, preferences or production data.
import AppKit

@main
struct StatusTest {
  @MainActor
  static func main() throws {
    let wake = ShowWake()
    wake.update(mode: "Automatisch", demand: nil)
    precondition(wake.status == "unknown")
    wake.update(mode: "Automatisch", demand: true)
    precondition(wake.status == "on")
    wake.update(mode: "Automatisch", demand: nil)
    precondition(wake.status == "on")
    wake.update(mode: "Aus", demand: nil)
    precondition(wake.status == "off")
    wake.update(mode: "Automatisch", demand: nil)
    precondition(wake.status == "on")
    wake.update(mode: "Automatisch", demand: false)
    precondition(wake.status == "off")
    wake.update(mode: "Immer wach", demand: false)
    precondition(wake.status == "on")
    wake.stop()
    precondition(wake.status == "off")
    NSApplication.shared.setActivationPolicy(.prohibited)
    NSApp.appearance = NSAppearance(named: .darkAqua)
    let alarm = LocalAlarm()
    let failure = Audible(id: 1, level: "error")
    let escalated = Audible(id: 1, level: "critical")
    precondition(!alarm.due([failure], now: 0))
    alarm.preferences(["sound": true, "error": true, "critical": true, "repeat": 60])
    precondition(alarm.due([failure], now: 0))
    precondition(!alarm.due([failure], now: 1))
    precondition(alarm.due([escalated], now: 2))
    precondition(!alarm.due([escalated], now: 61))
    precondition(alarm.due([escalated], now: 62))
    precondition(!alarm.due([], now: 63))
    precondition(alarm.due([failure], now: 64))
    precondition(LocalAlarm.signal.prefix(4) == Data("RIFF".utf8))
    let status = DesktopStatus(install: false)
    let view = status.popover.contentViewController!.view
    var actions = [String]()
    status.action = { actions.append($0) }
    func descendants(_ view: NSView) -> [NSView] {
      [view] + view.subviews.flatMap(descendants)
    }
    let controls = descendants(view)
    let buttons = controls.compactMap { $0 as? NSButton }
    func values() -> Set<String> {
      Set(controls.compactMap { ($0 as? NSTextField)?.stringValue })
    }
    status.updateWake(local: "off", lights: [])
    precondition(values().isSuperset(of: ["Haupt-Mac", "Licht-Mac", "Wachschutz aus", "Wachschutz unbekannt"]))
    status.updateWake(local: "error", lights: ["on", "off"])
    precondition(values().isSuperset(of: ["Wachschutz fehlerhaft", "Wachschutz gemischt"]))
    status.updateWake(local: "on", lights: ["on"])
    precondition(controls.compactMap { ($0 as? NSTextField)?.stringValue }.filter { $0 == "Wachschutz aktiv" }.count == 2)
    status.updateWake(local: "on", lights: ["unknown"])
    precondition(values().contains("Wachschutz unbekannt"))
    status.updateWake(local: "on", lights: ["on"])
    func click(_ title: String) {
      guard let button = buttons.first(where: { $0.title.hasPrefix(title) }),
        button.isEnabled, let action = button.action
      else { fatalError("Fehlende Aktion \(title)") }
      precondition(NSApp.sendAction(action, to: button.target, from: button))
    }
    precondition(!status.popover.isShown && status.menuButton.image?.isTemplate == true)
    precondition(status.badge == nil && values().contains("Server startet …"))
    status.preferences(["menuRecording": true, "menuPhase": true, "menuWarnings": true])
    let live: [String: Any] = [
      "id": 2, "name": "Bühne", "phase": "Show", "mode": "active", "demo": false,
      "incomplete": true, "total": 46, "online": 44, "warnings": 2, "errors": 1, "required": 3, "recording": 2,
      "issues": [
        ["level": "critical", "name": "Kamera 1", "reason": "Signal", "acknowledged": false],
        ["level": "error", "name": "Decoder Regie", "reason": "Kommunikation", "acknowledged": false],
        ["level": "warning", "name": "Funkmikrofon 2", "reason": "Betrieb", "acknowledged": true],
        ["level": "warning", "name": "Switch Bühne", "reason": "Netzwerk", "acknowledged": false],
      ],
      "critical": 1, "firstCritical": 7, "alerts": [["id": 7, "level": "critical"]],
    ]
    var demo = live
    demo["id"] = 1
    demo["name"] = "Simulation"
    demo["demo"] = true
    demo["phase"] = "Probe"
    demo["critical"] = 3
    demo["alerts"] = []
    let payload: [String: Any] = ["ok": true, "lan": true, "productions": [demo, live]]
    let data = try JSONSerialization.data(withJSONObject: payload)
    status.update(data)
    status.update(data)
    precondition(actions.isEmpty && !status.popover.isShown && status.badge == "1")
    precondition(
      values().isSuperset(of: [
        "Bühne", "Show", "Kritische Störung", "44 von 46", "2/3 bestätigt", "Lokal und LAN",
      ]))
    for segment in ["46 Geräte", "2 Warn.", "1 Fehler", "1 krit.", "REC 2/3", "Show"] {
      precondition(status.menuButton.title.contains(segment))
    }
    let list = descendants(view).compactMap { $0 as? NSScrollView }.first!
    func issueLabels() -> [String] {
      descendants(list).compactMap { ($0 as? NSTextField)?.stringValue }
    }
    precondition(list.isHidden && issueLabels().isEmpty)
    status.prepareIssues()
    precondition(!list.isHidden && issueLabels().contains("Quittiert · Betrieb"))
    precondition(issueLabels().contains("Kamera 1"))
    view.layoutSubtreeIfNeeded()
    precondition(view.frame.width >= 300 && view.frame.height >= 300)
    for button in buttons {
      precondition(button.frame.width > 0 && button.frame.height > 0)
    }
    if CommandLine.arguments.count == 2 {
      view.appearance = NSAppearance(named: .darkAqua)
      view.wantsLayer = true
      view.layer?.backgroundColor =
        NSColor(srgbRed: 0.074, green: 0.094, blue: 0.125, alpha: 1).cgColor
      let bitmap = view.bitmapImageRepForCachingDisplay(in: view.bounds)!
      view.cacheDisplay(in: view.bounds, to: bitmap)
      try bitmap.representation(using: .png, properties: [:])!.write(
        to: URL(fileURLWithPath: CommandLine.arguments[1]))
    }
    click("1 kritisch")
    click("Dashboard öffnen")
    click("Monitoring-Fenster öffnen")
    click("Einstellungen")
    click("Diagnose")
    precondition(actions == ["incidents:2:7", "dashboard", "monitor", "settings", "diagnostics"])
    status.select(1)
    precondition(values().contains("Demo · Simulation") && status.badge == "1")
    status.select(2)
    status.preferences(["menuCritical": false, "menuErrors": false, "menuStatus": false])
    precondition(status.menuButton.title.isEmpty)
    var setup = live
    setup["phase"] = "Aufbau"
    setup["alerts"] = []
    setup["issues"] = []
    for key in ["critical", "warnings", "errors", "required", "recording"] { setup[key] = 0 }
    setup["incomplete"] = false
    func expectState(_ label: String) throws {
      status.update(try JSONSerialization.data(withJSONObject: ["ok": true, "lan": true, "productions": [setup]]))
      status.prepareIssues()
      precondition(values().contains(label))
    }
    status.preferences(["menuStatus": false, "menuWarnings": true])
    try expectState("Keine Alarme")
    precondition(list.isHidden && !issueLabels().contains("Kamera 1"))
    precondition(status.menuButton.title.isEmpty && status.menuButton.image != nil)
    setup["incomplete"] = true
    try expectState("Unvollständig")
    setup["warnings"] = 1
    try expectState("Warnung")
    precondition(status.menuButton.title == " 1 Warn.")
    setup["warnings"] = 0
    try expectState("Unvollständig")
    precondition(status.menuButton.title.isEmpty)
    setup["issues"] = (1...10).map { ["name": "Gerät "+String($0), "level": "error",
                                     "reason": "Netzwerk", "acknowledged": false] as [String: Any] }
    setup["errors"] = 1
    try expectState("Fehler")
    precondition(status.menuButton.title == " 1 Fehler")
    precondition(issueLabels().contains("Gerät 10") && list.documentView!.frame.height > list.frame.height)
    setup["issues"] = []
    setup["warnings"] = 2
    setup["errors"] = 3
    setup["critical"] = 1
    try expectState("Kritische Störung")
    precondition(status.menuButton.title == " 2 Warn. · 3 Fehler · 1 krit.")
    status.preferences(["menuStatus": false, "menuWarnings": true, "menuErrors": false])
    precondition(status.menuButton.title == " 2 Warn. · 1 krit.")
    status.preferences(["menuStatus": false, "menuErrors": true])
    setup["errors"] = 0
    setup["critical"] = 0
    try expectState("Warnung")
    precondition(status.menuButton.title.isEmpty)
    var unhealthy = payload
    unhealthy["ok"] = false
    status.update(try JSONSerialization.data(withJSONObject: unhealthy))
    precondition(status.badge == nil && !values().contains("2/3 bestätigt"))
    precondition(values().contains("Überwachung gestört"))
    status.update(data)
    precondition(status.badge == "1")
    status.offline("Server gestoppt")
    precondition(status.badge == nil && values().contains("Server gestoppt"))
    precondition(!values().contains("44 von 46") && !status.popover.isShown)
    print("Menüleiste und Popover geprüft · \(view.frame.size) · offline und ohne Mitteilungen")
  }
}
