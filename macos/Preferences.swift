import AppKit
import ServiceManagement
import SwiftUI

@MainActor
final class Preferences: ObservableObject {
  @Published private(set) var options: [String: Any]
  @Published var server = "Server startet …"
  @Published var network = ""
  @Published var lan = false
  @Published var interfaces: [String] = []
  @Published var login = SMAppService.mainApp.status == .enabled
  var action: ((String) -> Void)?
  var changed: (() -> Void)?
  private var controller: NSWindowController?
  private static let key = "StageWatch.Preferences"
  static let defaultDashboardMinutes = 5
  private static let defaults: [String: Any] = [
    "open": true, "loadLastProduction": true, "restore": true, "background": true,
    "scale": 1.0, "font": 1.0, "density": "Normal", "dashboardMinutes": defaultDashboardMinutes, "animations": false,
    "menuStatus": true, "menuWarnings": false, "menuErrors": true, "menuCritical": true, "menuRecording": false,
    "menuPhase": false,
    "notifications": false, "sound": false, "volume": 0.12, "repeat": 60, "subtle": false,
    "critical": true, "error": true, "warning": false, "info": false, "dockAttention": false,
    "debugLogging": false, "historyDays": 30,
  ]
  init() {
    let stored = UserDefaults.standard.dictionary(forKey: Self.key) ?? [:]
    options = Self.defaults.merging(stored.filter { Self.defaults[$0.key] != nil }) { _, new in new
    }
  }
  func enabled(_ name: String) -> Bool { options[name] as? Bool ?? false }
  func bind<T>(_ key: String, _ fallback: T) -> Binding<T> {
    Binding(
      get: { self.options[key] as? T ?? fallback },
      set: { value in
        self.options[key] = value
        UserDefaults.standard.set(self.options, forKey: Self.key)
        self.changed?()
      })
  }
  func open() {
    login = SMAppService.mainApp.status == .enabled
    interfaces = Self.addresses()
    if controller == nil {
      let window = NSWindow(
        contentViewController: NSHostingController(rootView: PreferencesView(model: self)))
      window.styleMask = [.titled, .closable, .miniaturizable]
      window.title = "StageWatch – Einstellungen"
      window.isReleasedWhenClosed = false
      window.center()
      controller = NSWindowController(window: window)
    }
    controller?.showWindow(nil)
  }
  private static func addresses() -> [String] {
    var list: UnsafeMutablePointer<ifaddrs>?
    guard getifaddrs(&list) == 0, let first = list else { return [] }
    defer { freeifaddrs(first) }
    var results: [String] = []
    for interface in sequence(first: first, next: { $0.pointee.ifa_next }) {
      let row = interface.pointee
      guard let addr = row.ifa_addr, addr.pointee.sa_family == AF_INET,
        row.ifa_flags & UInt32(IFF_UP) != 0
      else { continue }
      var buffer = [CChar](repeating: 0, count: Int(NI_MAXHOST))
      if getnameinfo(
        addr, socklen_t(addr.pointee.sa_len), &buffer, socklen_t(buffer.count), nil, 0,
        NI_NUMERICHOST) == 0
      {
        results.append(String(cString: row.ifa_name) + "   " + String(cString: buffer))
      }
    }
    return results.sorted()
  }
}

private struct PreferencesView: View {
  @ObservedObject var model: Preferences
  private func option(_ title: String, _ name: String) -> some View {
    Toggle(title, isOn: model.bind(name, false))
  }
  private func command(_ title: String, _ name: String) -> some View {
    Button(title) { model.action?(name) }
  }
  private func percent(_ title: String, _ key: String, _ range: ClosedRange<Double>) -> some View {
    let v = model.bind(key, 1.0)
    return HStack {
      Text(title)
      Slider(value: v, in: range, step: 0.05)
      Text("\(Int((100*v.wrappedValue).rounded())) %").monospacedDigit().frame(width: 60)
    }
  }
  var body: some View {
    TabView {
      Form {
        Toggle(
          "Bei der Anmeldung starten",
          isOn: Binding(get: { model.login }, set: { _ in model.action?("login") }))
        option("Hauptfenster beim Start öffnen", "open")
        option("Letzte Produktion laden", "loadLastProduction")
        option("Fenster und Ansichten wiederherstellen", "restore")
        option("Nach Schließen des letzten Fensters weiter überwachen", "background")
        Text(
          "Im Hintergrund bleiben Server, iPad-Zugriff und Alarme aktiv. Mit ⌘Q beenden Sie StageWatch vollständig."
        ).foregroundStyle(.secondary)
      }.tabItem { Label("Allgemein", systemImage: "gearshape") }
      Form {
        percent("Skalierung", "scale", 0.8...1.4)
        percent("Schrift", "font", 0.85...1.3)
        Picker("Informationsdichte", selection: model.bind("density", "Normal")) {
          forEachText(["Kompakt", "Normal", "Großzügig"])
        }
        option("Alarmanimationen zulassen", "animations")
        Picker("Dashboard-Diagramme", selection: model.bind("dashboardMinutes", Preferences.defaultDashboardMinutes)) {
          Text("1 Minute").tag(1)
          ForEach([5, 10, 30, 60, 180, 360], id: \.self) { Text("\($0) Minuten") }
        }
        Section("Menüleiste") {
          HStack(spacing: 24) {
            option("Gesamtstatus", "menuStatus")
            option("Warnungen", "menuWarnings")
            option("Fehler", "menuErrors")
            option("Kritisch", "menuCritical")
          }.toggleStyle(.checkbox).fixedSize()
          HStack(spacing: 24) {
            option("Aufnahme", "menuRecording")
            option("Betriebsphase", "menuPhase")
          }.toggleStyle(.checkbox).fixedSize()
        }
      }.tabItem { Label("Darstellung", systemImage: "display") }
      Form {
        option("macOS-Mitteilungen", "notifications")
        option("Einmalig über das Dock aufmerksam machen", "dockAttention")
        option("Dezenter Alarmrahmen", "subtle")
        Section("Ein gemeinsamer Alarmton für diesen Mac") {
          option("Alarmton aktivieren", "sound")
          percent("Lautstärke", "volume", 0...1)
          HStack(spacing: 24) {
            option("Kritisch", "critical")
            option("Fehler", "error")
            option("Warnung", "warning")
            option("Info", "info")
          }.toggleStyle(.checkbox).fixedSize()
          Picker("Kritische Alarme wiederholen", selection: model.bind("repeat", 60)) {
            Text("Nie").tag(0)
            ForEach([15, 30, 60, 120, 300], id: \.self) { Text("Nach \($0) Sekunden") }
          }
          command("Alarmtest auswählen …", "alarm")
        }
      }.tabItem { Label("Alarmierung", systemImage: "bell") }
      Form {
        Section("Server und TLS") {
          Text(model.server).bold()
          Text(model.network).textSelection(.enabled)
          command("Port, Netzwerk und TLS bearbeiten …", "network")
          command("QR-Code für iPad …", "qr").disabled(!model.lan)
        }
        Section("Aktive IPv4-Schnittstellen") {
          ForEach(model.interfaces, id: \.self) {
            Text($0).monospacedDigit().textSelection(.enabled)
          }
          command("Aktualisieren", "refresh")
        }
      }.tabItem { Label("Netzwerk", systemImage: "network") }
      Form {
        Section("SQLite-Datenbank") {
          Text("~/Library/Application Support/StageWatch/stagewatch.sqlite").textSelection(.enabled)
          HStack {
            command("Datenordner", "folder")
            command("Sicherungen und Rotation", "backups")
          }
        }
        Section("Systemmessungen im Arbeitsspeicher") {
          Picker("Historie aufbewahren", selection: model.bind("historyDays", 30)) {
            ForEach([1, 3, 7, 14, 30], id: \.self) { Text($0 == 1 ? "1 Tag" : "\($0) Tage") }
          }
          Text(
            "Ab dem nächsten Serverstart. Das Störungsprotokoll und Prüfberichte bleiben dauerhaft erhalten."
          ).foregroundStyle(.secondary)
        }
        command("Diagnose exportieren …", "diagnosticExport")
      }.tabItem { Label("Daten", systemImage: "externaldrive") }
      Form {
        Section("Backend") {
          Text(model.server)
          HStack {
            command("Starten", "start")
            command("Stoppen", "stop")
            command("Neu starten", "restart")
          }
          HStack {
            command("Ressourcenverbrauch", "resources")
            command("Diagnose", "diagnostics")
          }
        }
        option("Ausführliches Logging ab nächstem Serverstart", "debugLogging")
        command("Protokolle öffnen", "logs")
        Section("Migration und Wiederherstellung") {
          Text(
            "StageWatch prüft die Datenbank beim Start und sichert sie vor einer Schemamigration.")
          command("Sicherung prüfen oder wiederherstellen …", "backups")
        }
      }.tabItem { Label("Erweitert", systemImage: "switch.2") }
    }
    .formStyle(.grouped).frame(width: 700, height: 510).padding(16).preferredColorScheme(.dark)
  }
  private func forEachText(_ values: [String]) -> some View {
    ForEach(values, id: \.self) { Text($0) }
  }
}
