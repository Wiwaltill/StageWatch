import AppKit
import ServiceManagement
import SwiftUI

@MainActor
final class Preferences: ObservableObject {
  @Published private(set) var options: [String: Any]
  @Published var wake = ""
  @Published var lights: [String] = []
  @Published var server = "Server startet …"
  @Published var network = ""
  @Published var remote = false
  @Published var remoteURLs: [String] = []
  @Published var remoteError: String?
  @Published var loginError: String?
  @Published var lan = false
  @Published var interfaces: [String] = []
  @Published var login = SMAppService.mainApp.status == .enabled
  var action: ((String) -> Void)?
  var changed: (() -> Void)?
  private var controller: NSWindowController?
  private static let key = "StageWatch.Preferences"
  static let defaultDashboardMinutes = 5
  private static let defaults: [String: Any] = [
    "wakeMode": "Automatisch", "open": true, "loadLastProduction": true, "restore": true, "background": true,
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
      window.styleMask = [.titled, .closable, .miniaturizable, .resizable]
      window.contentMinSize = PreferencesView.minimum
      window.setContentSize(NSSize(width: 1060, height: 540))
      window.setFrameAutosaveName("StageWatchPreferences")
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
  static let minimum = NSSize(width: 660, height: 440)
  @ObservedObject var model: Preferences

  private func columns<Content: View>(
    minimum: CGFloat, @ViewBuilder content: () -> Content
  ) -> some View {
    LazyVGrid(
      columns: [GridItem(.adaptive(minimum: minimum), spacing: 18, alignment: .leading)],
      alignment: .leading, spacing: 14, content: content
    )
    .frame(maxWidth: .infinity, alignment: .leading)
    .padding(.vertical, 6)
  }

  private func page<Content: View>(@ViewBuilder content: () -> Content) -> some View {
    ScrollView {
      LazyVGrid(
        columns: [GridItem(.adaptive(minimum: 440), spacing: 18, alignment: .topLeading)],
        spacing: 18, content: content
      ).padding(20)
    }.background(Color(nsColor: .windowBackgroundColor))
  }

  private func panel<Content: View>(_ title: String, @ViewBuilder content: () -> Content) -> some View {
    GroupBox {
      VStack(alignment: .leading, spacing: 16) {
        Text(title).font(.headline)
        Divider()
        content()
      }
      .frame(maxWidth: .infinity, alignment: .leading)
      .padding(12)
    }
  }

  private func option(_ title: String, _ name: String) -> some View {
    Toggle(title, isOn: model.bind(name, false))
  }
  private func command(_ title: String, _ name: String) -> some View {
    Button(title) { model.action?(name) }
  }
  private func percent(_ title: String, _ key: String, _ range: ClosedRange<Double>) -> some View {
    let v = model.bind(key, 1.0)
    return HStack(spacing: 16) {
      Text(title).frame(width: 88, alignment: .leading)
      Slider(value: v, in: range, step: 0.05).accessibilityLabel(Text(title))
      Text("\(Int((100*v.wrappedValue).rounded())) %").monospacedDigit().frame(width: 60)
    }
  }
  var body: some View {
    TabView {
      page {
        panel("Start") {
          Toggle(
            "Bei der Anmeldung starten",
            isOn: Binding(get: { model.login }, set: { _ in model.action?("login") }))
          option("Hauptfenster beim Start öffnen", "open")
          option("Letzte Produktion laden", "loadLastProduction")
        }
        panel("Show-Modus") {
          Picker("Haupt-Mac", selection: model.bind("wakeMode", "Automatisch")) {
            forEachText(ShowWake.modes)
          }
          Text("Haupt-Mac · " + model.wake)
          ForEach(model.lights.indices, id: \.self) { i in
            Text("Licht-Mac · " + model.lights[i])
          }
          Text("Automatisch ab Einlass bis einschließlich Showende. Bei Verbindungsverlust bleibt der letzte Zustand erhalten.")
            .foregroundStyle(.secondary)
        }
        panel("Fenster und Hintergrund") {
          option("Fenster und Ansichten wiederherstellen", "restore")
          option("Nach Schließen des letzten Fensters weiter überwachen", "background")
          Text(
            "Im Hintergrund bleiben Server, iPad-Zugriff und Alarme aktiv. Mit ⌘Q beenden Sie StageWatch vollständig."
          ).foregroundStyle(.secondary)
        }
      }.tabItem { Label("Allgemein", systemImage: "gearshape") }
      page {
        panel("Oberfläche") {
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
        }
        panel("Menüleiste") {
          columns(minimum: 180) {
            option("Gesamtstatus", "menuStatus")
            option("Warnungen", "menuWarnings")
            option("Fehler", "menuErrors")
            option("Kritisch", "menuCritical")
            option("Aufnahme", "menuRecording")
            option("Betriebsphase", "menuPhase")
          }
        }
      }.tabItem { Label("Darstellung", systemImage: "display") }
      page {
        panel("Hinweise") {
          option("macOS-Mitteilungen", "notifications")
          option("Einmalig über das Dock aufmerksam machen", "dockAttention")
          option("Dezenter Alarmrahmen", "subtle")
        }
        panel("Ein gemeinsamer Alarmton für diesen Mac") {
          option("Alarmton aktivieren", "sound")
          percent("Lautstärke", "volume", 0...1)
          columns(minimum: 145) {
            option("Kritisch", "critical")
            option("Fehler", "error")
            option("Warnung", "warning")
            option("Info", "info")
          }
          Picker("Kritische Alarme wiederholen", selection: model.bind("repeat", 60)) {
            Text("Nie").tag(0)
            ForEach([15, 30, 60, 120, 300], id: \.self) { Text("Nach \($0) Sekunden") }
          }
          command("Alarmtest auswählen …", "alarm")
        }
      }.tabItem { Label("Alarmierung", systemImage: "bell") }
      page {
        panel("Fernzugriff") {
          Text("Die QR-Anzeige ist unverschlüsselt. Alle erreichbaren Geräte können ohne Anmeldung Geräte- und Netzwerkdaten lesen. Zum Bearbeiten ist eine HTTPS-Anmeldung nötig.")
          Text("Gilt für alle Netzwerkschnittstellen, auch VPN und später verbundene Netze. Nur in vertrauenswürdigen Netzen aktivieren.")
            .foregroundStyle(.secondary)
          command(model.remote ? "Fernzugriff deaktivieren" : "Fernzugriff aktivieren", "remoteToggle")
          if model.remote {
            if let error = model.remoteError {
              Text(error).foregroundStyle(.orange)
            } else if model.remoteURLs.isEmpty {
              Text("Warte auf Server …")
            } else {
              if model.remoteURLs.first?.hasPrefix("http://") == true {
                Text("QR-Code im gemeinsamen Netz scannen. Die Anzeige öffnet sich ohne Zertifikat.")
              } else {
                Text("Nur HTTPS aktiv. Für die QR-Anzeige ohne Zertifikat Fernzugriff aus- und wieder einschalten.")
              }
              ForEach(model.remoteURLs, id: \.self) { url in
                HStack {
                  Text(url).textSelection(.enabled).monospacedDigit()
                  Spacer()
                  command("QR-Code", "remoteQR:" + url)
                }
              }
              if let error = model.loginError {
                Text(error).foregroundStyle(.orange)
              } else {
                DisclosureGroup("Anmeldung über HTTPS") {
                  Text("Zum Bearbeiten das Zertifikat auf dem iPad installieren und in den Zertifikatsvertrauenseinstellungen aktivieren.")
                  command("Zertifikat für iPad sichern …", "remoteExport")
                }
              }
            }
          }
        }
        panel("Server und TLS") {
          Text(model.server).bold()
          Text(model.network).textSelection(.enabled)
          VStack(alignment: .leading, spacing: 12) {
            command("Port, Netzwerk und TLS bearbeiten …", "network")
            command("QR-Code für iPad …", "qr").disabled(!model.lan)
          }
        }
        panel("Aktive IPv4-Schnittstellen") {
          if !model.interfaces.isEmpty {
            columns(minimum: 185) {
              ForEach(model.interfaces, id: \.self) {
                Text($0).monospacedDigit().textSelection(.enabled)
              }
            }
          }
          command("Aktualisieren", "refresh")
        }
      }.tabItem { Label("Netzwerk", systemImage: "network") }
      page {
        panel("SQLite-Datenbank") {
          Text("~/Library/Application Support/StageWatch/stagewatch.sqlite").textSelection(.enabled)
          HStack(spacing: 14) {
            command("Datenordner", "folder")
            command("Sicherungen und Rotation", "backups")
          }
        }
        panel("Systemmessungen im Arbeitsspeicher") {
          Picker("Historie aufbewahren", selection: model.bind("historyDays", 30)) {
            ForEach([1, 3, 7, 14, 30], id: \.self) { Text($0 == 1 ? "1 Tag" : "\($0) Tage") }
          }
          Text(
            "Ab dem nächsten Serverstart. Das Störungsprotokoll und Prüfberichte bleiben dauerhaft erhalten."
          ).foregroundStyle(.secondary)
          command("Diagnose exportieren …", "diagnosticExport")
        }
      }.tabItem { Label("Daten", systemImage: "externaldrive") }
      page {
        panel("Backend") {
          Text(model.server)
          HStack(spacing: 14) {
            command("Starten", "start")
            command("Stoppen", "stop")
            command("Neu starten", "restart")
          }
          HStack(spacing: 14) {
            command("Ressourcenverbrauch", "resources")
            command("Diagnose", "diagnostics")
          }
        }
        panel("Protokollierung") {
          option("Ausführliches Logging ab nächstem Serverstart", "debugLogging")
          command("Protokolle öffnen", "logs")
        }
        panel("Migration und Wiederherstellung") {
          Text(
            "StageWatch prüft die Datenbank beim Start und sichert sie vor einer Schemamigration.")
          command("Sicherung prüfen oder wiederherstellen …", "backups")
        }
      }.tabItem { Label("Erweitert", systemImage: "switch.2") }
    }
    .toggleStyle(.checkbox)
    .padding(.horizontal, 20)
    .padding(.vertical, 16)
    .frame(minWidth: Self.minimum.width, maxWidth: .infinity,
           minHeight: Self.minimum.height, maxHeight: .infinity)
    .preferredColorScheme(.dark)
  }
  private func forEachText(_ values: [String]) -> some View {
    ForEach(values, id: \.self) { Text($0) }
  }
}
