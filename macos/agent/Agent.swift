import SwiftUI
import ServiceManagement

final class Monitor: ObservableObject {
    @Published var apps = [String:String]()
    @Published var keys: [Key]?
    @Published var last = "Noch nicht gesendet"
    @AppStorage("application") var app = ""
    @AppStorage("key") var key = ""
    @AppStorage("target") var target = ""
    @AppStorage("sending") var sending = false
    @AppStorage("interval") var interval = 30
    @AppStorage("sysmon") var sysmon = true
    @Published var diagnostic = "Inaktiv"
    private let reader = SystemMonitor()
    private let sampler = MacSampler()
    @AppStorage("wakeMode") var wakeMode = "Automatisch"
    @Published var wakeLabel = ""
    private let wake = ShowWake()
    private let channel = WakeChannel()
    private let pairing = Pairing(file: FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Library/Application Support/StageWatch Agent/pairing"))
    @Published var pairStatus = ""
    private var confirmedLocal = ""
    var paired: Bool { !pairing.code.isEmpty }
    @Published var enrollment: Enrollment?
    @Published var comparison = ""
    @Published var enrollmentNote = ""
    func beginPair(_ ip: String) {
        guard !sending, !paired, enrollment == nil else { return }
        enrollmentNote = "Verbindung zum Haupt-Mac …"
        enrollment = Enrollment(ip: ip, compare: { [weak self] code in
            self?.comparison = code
            self?.enrollmentNote = "Code auf beiden Macs vergleichen."
        }, finish: { [weak self] key in
            guard let self else { return }
            self.enrollment = nil
            self.comparison = ""
            self.enrollmentNote = "Kein Vergleich abgeschlossen. Am Haupt-Mac neu starten."
            guard let key, !self.paired else { return }
            do {
                try self.configurePair(key)
                self.target = ip
                self.enrollmentNote = ""
            } catch { self.enrollmentNote = "Speichern fehlgeschlagen. Kopplung am Haupt-Mac lösen." }
        })
        enrollment?.start()
    }

    func configurePair(_ code: String) throws {
        try pairing.set(code)
        pairStatus = code.isEmpty ? "" : "IP-Automatik bereit"
        tick()
    }
    private var heartbeat = Heartbeat()
    var process: Presence { presence(app, Array(apps.keys)) }
    var usb: Presence { presence(key, keys?.map(\.identity)) }
    private var timer: Timer?
    private var activity: NSObjectProtocol?

    init() {
        NotificationCenter.default.addObserver(forName: NSApplication.willTerminateNotification,
            object: nil, queue: .main) { [weak self] _ in self?.reader.stop() }
        tick()
        let timer = Timer(timeInterval: 2, repeats: true) { [weak self] _ in self?.tick() }
        timer.tolerance = 0.2
        RunLoop.main.add(timer, forMode: .common)
        self.timer = timer
    }

    func tick() {
        var matches = [pid_t]()
        var found = [String:String]()
        for item in NSWorkspace.shared.runningApplications where !item.isTerminated && item.isFinishedLaunching {
            guard let name = item.localizedName, let url = item.bundleURL,
                  item.activationPolicy == .regular else { continue }
            let id = item.bundleIdentifier ?? url.path
            if id == app { matches.append(item.processIdentifier) }
            found[id] = name
        }
        apps = found
        keys = Key.scan()
        var events = ["monitor": "off"]
        if sending && sysmon && process == .yes {
            events = reader.snapshot("127.0.0.1")
        } else {
            reader.stop()
        }
        switch events["monitor"] {
        case "received": diagnostic = "Protokoll empfangen"
        case "missing": diagnostic = "MA Terminal 2.5.1.1 prüfen"
        case "waiting": diagnostic = "Warte auf Protokoll"
        default: diagnostic = "Inaktiv"
        }
        let before = wake.status
        let now = ProcessInfo.processInfo.systemUptime
        var ready = sending
        if !sending { pairing.reset(); confirmedLocal = "" }
        if sending && paired {
            if let (server, local) = pairing.poll() {
                if server != target || local != confirmedLocal {
                    channel.reset()
                    heartbeat = Heartbeat()
                    confirmedLocal = local
                    target = server
                }
                pairStatus = "Haupt-Mac bestätigt · " + server
            } else {
                ready = false
                pairStatus = pairing.error ? "UDP 9032 belegt" : "Warte auf gekoppelten Haupt-Mac"
                channel.reset()
                confirmedLocal = ""
            }
        }
        let demand = ready ? channel.poll() : nil
        if !sending { channel.reset(); wake.forgetPhase() }
        wake.update(mode: wakeMode, demand: demand)
        let missing = sending && now - (channel.received ?? -.infinity) > Double(interval + 7)
        wakeLabel = ShowWake.label(wake.status) + (missing ? " · Keine aktuelle Antwort" : "")
        if before != wake.status { heartbeat = Heartbeat() }
        if sending {
            if activity == nil {
                activity = ProcessInfo.processInfo.beginActivity(
                    options: .userInitiatedAllowingIdleSystemSleep,
                    reason: "Regelmäßige Statusmeldung an StageWatch")
            }
            guard ready else { last = "Versand wartet auf Bestätigung"; return }
            let ip = target
            if let sent = heartbeat.update(process, usb, interval: interval, history: events,
                                           now: ProcessInfo.processInfo.systemUptime,
                                           metrics: { self.sampler.sample(pid: matches.count == 1 ? matches.first : nil) },
                                           send: { self.channel.transmit($0, to: ip, status: self.wake.status) }) {
                last = sent ? "Gesendet · " + Date().formatted(date: .omitted, time: .standard)
                            : "Senden fehlgeschlagen · Netzwerk prüfen"
            }
        } else {
            heartbeat = Heartbeat()
            if let activity {
                ProcessInfo.processInfo.endActivity(activity)
                self.activity = nil
            }
            last = "Versand aus"
        }
    }
}

struct Panel: View {
    @ObservedObject var model: Monitor
    @State private var address = ""
    @State private var login = SMAppService.mainApp.status == .enabled
    @State private var error = ""

    func row(_ title: String, _ state: Presence, _ yes: String, _ no: String) -> some View {
        HStack {
            Text(title).font(.headline)
            Spacer()
            Text(state == .yes ? yes : state == .no ? no : "Unbekannt")
                .foregroundColor(state == .yes ? .mint : state == .no ? .red : .secondary)
        }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 11) {
            Label("StageWatch Agent", systemImage: "waveform.path.ecg")
                .font(.title.bold()).foregroundColor(.mint)
            Text("Heartbeat mit Mac-Auslastung und CPU/RAM der gewählten App").foregroundStyle(.secondary)
            Divider()
            row("grandMA3 onPC", model.process, "Läuft", "Nicht gestartet")
            Picker("App", selection: $model.app) {
                Text("Laufende App auswählen").tag("")
                if !model.app.isEmpty && model.apps[model.app] == nil {
                    Text("Gespeicherte App · inaktiv").tag(model.app)
                }
                ForEach(model.apps.keys.sorted(), id: \.self) { id in
                    Text(model.apps[id] ?? id).tag(id)
                }
            }.labelsHidden()
            row("DMX-Key", model.usb, "USB verbunden", "Getrennt")
            Picker("USB-Gerät", selection: $model.key) {
                Text("USB-Gerät auswählen").tag("")
                if !model.key.isEmpty && !(model.keys ?? []).contains(where: { $0.identity == model.key }) {
                    Text("Gespeicherter Key · nicht sichtbar").tag(model.key)
                }
                ForEach(Array(Set(model.keys ?? [])).sorted { $0.label < $1.label }, id: \.self) { key in
                    Text(key.label).tag(key.identity)
                }
            }.labelsHidden()
            Text(model.keys == nil ? "USB-Liste nicht lesbar." :
                 model.key.hasSuffix("/") ? "Ohne Seriennummer zählt das Modell. Mehrere Treffer bleiben unbekannt." :
                 "Nur USB-Verbindung. Die Parameterfreigabe wird nicht geprüft.")
                .font(.callout).foregroundStyle(.secondary)
            Divider()
            HStack {
                if model.paired {
                    Text(model.sending ? model.pairStatus : "IP-Automatik · gekoppelt")
                    Spacer()
                } else {
                    TextField("StageWatch-IP", text: $address, prompt: Text("Private IPv4"))
                        .textFieldStyle(.roundedBorder).disabled(model.sending)
                    Text("UDP 9031").foregroundStyle(.secondary)
                }
                Button(model.sending ? "Stoppen" : "Senden") {
                    if !model.paired && !model.sending { model.target = address }
                    model.sending.toggle()
                    model.tick()
                }.disabled(!model.sending && !model.paired && destination(address) == nil)
            }
            .disabled(model.enrollment != nil)
            if !model.sending {
                if model.paired {
                    Button("Kopplung lösen") {
                        do {
                            try model.configurePair("")
                            address = model.target
                        } catch { self.error = "Kopplung konnte nicht gelöscht werden." }
                    }
                } else {
                    HStack {
                        if let enrollment = model.enrollment {
                            if !model.comparison.isEmpty {
                                Text(model.comparison).font(.title2.monospaced().bold()).foregroundStyle(.mint)
                                Button("Code stimmt überein") {
                                    enrollment.approve()
                                    model.comparison = ""
                                    model.enrollmentNote = "Am Haupt-Mac bestätigen."
                                }
                            }
                            Button("Abbrechen") { enrollment.end(nil) }
                        } else {
                            Button("IP-Automatik koppeln") { model.beginPair(address) }
                                .disabled(destination(address) == nil)
                        }
                    }
                    Text(model.enrollmentNote.isEmpty ? "Zuerst am Haupt-Mac den Codevergleich starten." : model.enrollmentNote)
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
            HStack {
                Toggle("MA System Monitor", isOn: $model.sysmon)
                Spacer()
                Text(model.diagnostic).font(.callout).foregroundStyle(.secondary)
            }
            Text("Nur lesend · sendet auch Session-Name und letzte MA-Ereignisse.")
                .font(.caption).foregroundStyle(.secondary)
            Picker("Lebenszeichen", selection: $model.interval) {
                ForEach([2, 30, 60], id: \.self) { value in Text("\(value) s").tag(value) }
            }.pickerStyle(.segmented)
            Picker("Show-Modus", selection: $model.wakeMode) {
                ForEach(ShowWake.modes, id: \.self) { Text($0) }
            }.pickerStyle(.segmented)
            Text(model.wakeLabel).font(.callout)
            Text("Automatisch mit Versand ab Einlass bis einschließlich Showende. Bei Verbindungsverlust bleibt der letzte Zustand erhalten.")
                .font(.caption).foregroundStyle(.secondary)
            Text(model.last).font(.callout).foregroundStyle(.secondary)
            Text("Lokale Prüfung alle 2 s. StageWatch antwortet mit dem Wachbedarf. Nur im vertrauten Techniknetz verwenden.")
                .font(.callout).fixedSize(horizontal: false, vertical: true)
            Divider()
            Toggle("Bei der Anmeldung starten", isOn: Binding(get: { login }, set: { enabled in
                let service = SMAppService.mainApp
                do {
                    if enabled { try service.register() } else { try service.unregister() }
                    error = ""
                    if service.status == .requiresApproval {
                        error = "Anmeldeobjekt in den Systemeinstellungen erlauben."
                        SMAppService.openSystemSettingsLoginItems()
                    }
                } catch { self.error = "Anmeldeobjekt prüfen. App aus Programme starten." }
                login = service.status == .enabled
            }))
            if !error.isEmpty { Text(error).foregroundStyle(.orange) }
            Text("Beim Schließen bleibt der Agent in der Menüleiste.").font(.caption)
        }
        .padding(24).frame(width: 490).preferredColorScheme(.dark)
        .onAppear { address = model.target }
    }
}

@main
struct Agent: App {
    @StateObject private var model = Monitor()
    @Environment(\.openWindow) private var openWindow
    var body: some Scene {
        Window("StageWatch Agent", id: "agent") {
            Panel(model: model)
        }.windowResizability(.contentSize)
        MenuBarExtra("StageWatch Agent", systemImage: "waveform.path.ecg") {
            Text(model.wakeLabel)
            Button("StageWatch Agent öffnen") {
                openWindow(id: "agent")
                NSApp.activate(ignoringOtherApps: true)
            }
            Button("Agent beenden") { NSApp.terminate(nil) }
        }
    }
}
