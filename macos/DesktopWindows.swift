// Only the launcher owns the server. Each monitor owns one React document and
// all monitors share the same cookie store, including the first-run login.
import AppKit
import UniformTypeIdentifiers
import WebKit

struct DesktopOrigin: Equatable {
  let root: URL
  let base: String

  init?(_ value: String) {
    guard let url = URL(string: value), let scheme = url.scheme,
      scheme == "http" || scheme == "https",
      let port = url.port, (1024...65535).contains(port)
    else { return nil }
    let expected = "\(scheme)://127.0.0.1:\(port)"
    guard value == expected || value == expected + "/", let root = URL(string: expected + "/")
    else { return nil }
    base = expected
    self.root = root
  }

  func isDocument(_ url: URL?) -> Bool {
    url?.absoluteString == base + "/" || url?.absoluteString == base
  }

  func exportType(_ url: URL?) -> UTType? {
    guard let url else { return nil }
    let raw = url.absoluteString
    if raw == base + "/api/diagnostics.zip" { return .zip }
    let prefix = "blob:" + base + "/"
    if raw.hasPrefix(prefix), UUID(uuidString: String(raw.dropFirst(prefix.count))) != nil {
      return .json
    }
    let components = url.pathComponents
    if components.count == 5, let id = Int(components[3]), id > 0,
      raw == base + "/api/runs/\(id)/pdf"
    {
      return .pdf
    }
    return nil
  }
}

private struct MonitorState: Codable {
  var id = UUID()
  var page = 0
  var production = 0
  var layout = ""
  var frame: NSRect?
  var screen: String?
  var visibleFrame: NSRect?

  mutating func update(_ data: [String: Any]) {
    if let value = data["page"] as? Int, (0...23).contains(value) { page = value == 16 ? 15 : value }
    if let value = data["production"] as? Int, value > 0 { production = value }
    if let value = data["layout"] as? String, value.count <= 128 { layout = value }
  }
}

@MainActor
final class DesktopWindows: NSObject {
  var onLastClose: (() -> Void)?
  var onSelection: ((Int) -> Void)?
  var onCommand: ((String) -> Void)?
  var hasWindows: Bool { !monitors.isEmpty }
  private var monitors = [Monitor]()
  private weak var selected: Monitor?
  private var current: Monitor? { selected ?? monitors.first }
  fileprivate var primary: Monitor? { monitors.first }
  fileprivate let store: WKWebsiteDataStore
  fileprivate private(set) var origin: DesktopOrigin?
  fileprivate private(set) var preferences: [String: Any] = [:]
  private var status = "Lokalen Server starten und Datenbank prüfen …"
  private var retryAvailable = false
  private let ephemeral: Bool
  private let storageKey = "StageWatch.DesktopWindows"
  private var temporaryState: Data?
  private var saved: [MonitorState] {
    guard let data = ephemeral ? temporaryState : UserDefaults.standard.data(forKey: storageKey),
      let windows = try? JSONDecoder().decode([MonitorState].self, from: data)
    else { return [] }
    return windows
  }

  init(ephemeral: Bool = false) {
    self.ephemeral = ephemeral
    store = ephemeral ? .nonPersistent() : .default()
    super.init()
    NotificationCenter.default.addObserver(
      self, selector: #selector(screensChanged),
      name: NSApplication.didChangeScreenParametersNotification, object: nil)
  }

  // Called after the *owned* process has reported readiness on its private pipe.
  func connect(_ address: String) {
    guard let next = DesktopOrigin(address) else {
      offline("Lokale Serveradresse ungültig. Bitte die Netzwerkeinstellungen prüfen.")
      return
    }
    guard next != origin else { return }
    origin = next
    for monitor in monitors { monitor.load() }
  }

  func offline(_ message: String) {
    origin = nil
    status = message
    retryAvailable = true
    for monitor in monitors { monitor.wait(message, retry: true) }
  }

  func wake() {
    screensChanged()
    for monitor in monitors { monitor.send("wake") }
  }

  func setPreferences(_ prefs: [String: Any]) {
    guard JSONSerialization.isValidJSONObject(prefs) else { return }
    preferences = prefs
    for monitor in monitors { monitor.updatePreferences() }
  }

  func openMain(restore: Bool) {
    if !hasWindows {
      let previous = saved
      var states = restore && !previous.isEmpty ? previous : [MonitorState()]
      let loadProduction = preferences["loadLastProduction"] as? Bool ?? true
      if !restore && loadProduction { states[0].production = previous.first?.production ?? 0 }
      for var state in states {
        if !loadProduction {
          state.production = 0
          state.layout = ""
        }
        add(state)
      }
    }
    if let target = current { present(target) }
  }

  func openNew() { duplicate(current, [:]) }

  fileprivate func duplicate(_ source: Monitor?, _ overrides: [String: Any]) {
    var state = MonitorState()
    if let source {
      state.page = source.state.page
      state.layout = source.state.layout
      state.production = source.state.production
      state.frame = source.window.frame.offsetBy(dx: 24, dy: -24)
      state.screen = source.window.screen?.monitorID
    }
    state.update(overrides)
    let monitor = add(state)
    present(monitor)
  }

  @discardableResult
  private func add(_ state: MonitorState) -> Monitor {
    let monitor = Monitor(self, state)
    monitors.append(monitor)
    monitor.place()
    // Neither automatic restoration nor reconnects activate the application.
    if !ephemeral { monitor.window.orderBack(nil) }
    if origin == nil {
      monitor.wait(status, retry: retryAvailable)
    } else {
      monitor.load()
    }
    save()
    return monitor
  }

  private func present(_ monitor: Monitor) {
    select(monitor)
    if ephemeral { return }
    if monitor.window.isMiniaturized { monitor.window.deminiaturize(nil) }
    if NSApp.isActive {
      monitor.window.makeKeyAndOrderFront(nil)
    } else {
      monitor.window.orderBack(nil)
    }
  }

  fileprivate func select(_ monitor: Monitor) {
    let changed = selected !== monitor
    selected = monitor
    if monitor.state.production > 0 { onSelection?(monitor.state.production) }
    if changed { save() }
  }

  fileprivate func updated(_ monitor: Monitor) {
    if current === monitor { select(monitor) }
    save()
  }

  fileprivate func authenticated(_ source: Monitor) {
    for monitor in monitors where monitor !== source && !monitor.ready {
      monitor.send("session")
    }
  }

  func action(_ name: String) {
    if !hasWindows { openMain(restore: false) }
    guard let monitor = current else { return }
    present(monitor)
    monitor.performCommand(name)
  }

  func toggleFloat() { current?.toggleFloat() }
  func toggleFullScreen() { current?.window.toggleFullScreen(nil) }

  @objc private func screensChanged() {
    for monitor in monitors { monitor.place() }
  }

  fileprivate func save() {
    guard let current else { return }
    let states = [current.state] + monitors.filter { $0 !== current }.map(\.state)
    guard let data = try? JSONEncoder().encode(states) else { return }
    if ephemeral {
      temporaryState = data
    } else {
      UserDefaults.standard.set(data, forKey: storageKey)
    }
  }

  fileprivate func closed(_ monitor: Monitor) {
    guard monitors.contains(monitor) else { return }
    // Preserve the last window for a Dock reopen even with no windows alive.
    if monitors.count == 1 { save() }
    monitors.removeAll { $0 === monitor }
    if selected === monitor { selected = nil }
    if !hasWindows {
      onLastClose?()
      return
    }
    if let current { select(current) }
    primary?.sendState()
    save()
  }

  func shutdown() {
    save()
    origin = nil
    let closing = monitors
    selected = nil
    monitors.removeAll()
    for monitor in closing { monitor.window.close() }
  }
}

extension NSScreen {
  fileprivate var monitorID: String? {
    guard let number = deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber,
      let uuid = CGDisplayCreateUUIDFromDisplayID(number.uint32Value)?.takeRetainedValue()
    else { return nil }
    return CFUUIDCreateString(nil, uuid) as String
  }
}

@MainActor
private final class Monitor: NSObject, NSWindowDelegate {
  private weak var owner: DesktopWindows?
  fileprivate var state: MonitorState
  let window = NSWindow(
    contentRect: NSRect(x: 0, y: 0, width: 1440, height: 900),
    styleMask: [.titled, .closable, .miniaturizable, .resizable],
    backing: .buffered, defer: true)
  private let message = NSTextField(wrappingLabelWithString: "")
  private let retryButton = NSButton(title: "Erneut versuchen", target: nil, action: nil)
  private let splash = NSStackView()
  private var web: WKWebView?
  fileprivate private(set) var ready = false
  private var initialRequest = false
  private var minimized = false
  private var pendingAction: String?
  private var inFullScreen = false
  private var crashes = [Date]()
  private var retry: DispatchWorkItem?

  init(_ owner: DesktopWindows, _ state: MonitorState) {
    self.owner = owner
    self.state = state
    super.init()
    window.isReleasedWhenClosed = false
    window.isRestorable = false
    window.titleVisibility = .hidden
    window.title = "StageWatch"
    window.appearance = NSAppearance(named: .darkAqua)
    window.backgroundColor = NSColor(srgbRed: 11 / 255, green: 14 / 255, blue: 19 / 255, alpha: 1)
    window.tabbingMode = .disallowed
    window.collectionBehavior = [.managed, .fullScreenPrimary]
    window.contentMinSize = NSSize(width: 720, height: 480)
    window.delegate = self
    let icon = NSImageView(image: NSApp.applicationIconImage)
    icon.imageScaling = .scaleProportionallyUpOrDown
    let title = NSTextField(labelWithString: "StageWatch")
    title.font = .systemFont(ofSize: 26, weight: .bold)
    message.alignment = .center
    message.textColor = .secondaryLabelColor
    retryButton.target = self
    retryButton.action = #selector(retryTapped)
    splash.translatesAutoresizingMaskIntoConstraints = false
    splash.orientation = .vertical
    splash.alignment = .centerX
    splash.spacing = 12
    for component in [icon, title, message, retryButton] { splash.addArrangedSubview(component) }
    let content = window.contentView!
    content.addSubview(splash)
    NSLayoutConstraint.activate([
      splash.centerXAnchor.constraint(equalTo: content.centerXAnchor),
      splash.centerYAnchor.constraint(equalTo: content.centerYAnchor),
      icon.widthAnchor.constraint(equalToConstant: 92),
      icon.heightAnchor.constraint(equalToConstant: 92),
      message.widthAnchor.constraint(equalToConstant: 440),
    ])
  }

  // AppKit frame coordinates are points. Keep the saved offset relative to the
  // display, then constrain size and title bar to the new usable screen bounds.
  func place() {
    guard !inFullScreen,
      let display = NSScreen.screens.first(where: { $0.monitorID == state.screen })
        ?? NSScreen.main ?? NSScreen.screens.first
    else { return }
    let available = display.visibleFrame
    var frame = state.frame ?? window.frame
    frame.size.width = min(available.width, max(720, frame.width))
    frame.size.height = min(available.height, max(510, frame.height))
    if state.frame == nil || display.monitorID != state.screen {
      frame.origin = NSPoint(
        x: available.midX - frame.width / 2, y: available.midY - frame.height / 2)
    } else if let old = state.visibleFrame {
      frame = frame.offsetBy(dx: available.minX - old.minX, dy: available.maxY - old.maxY)
    }
    frame.origin.x = min(available.maxX - frame.width, max(available.minX, frame.minX))
    frame.origin.y = min(available.maxY - frame.height, max(available.minY, frame.minY))
    window.setFrame(frame.integral, display: false)
    rememberFrame()
  }

  private func rememberFrame() {
    guard !inFullScreen, !window.isMiniaturized, !window.inLiveResize,
      let screen = window.screen
    else { return }
    state.frame = window.frame
    state.screen = screen.monitorID
    state.visibleFrame = screen.visibleFrame
    owner?.save()
  }

  func windowDidMove(_ notification: Notification) { rememberFrame() }
  func windowDidEndLiveResize(_ notification: Notification) { rememberFrame() }
  func windowDidResize(_ notification: Notification) { rememberFrame() }
  func windowWillEnterFullScreen(_ notification: Notification) { inFullScreen = true }
  func windowDidExitFullScreen(_ notification: Notification) {
    inFullScreen = false
    place()
  }
  func windowDidFailToEnterFullScreen(_ window: NSWindow) { inFullScreen = false }
  func windowDidMiniaturize(_ notification: Notification) {
    minimized = true
    sendState()
  }
  func windowDidDeminiaturize(_ notification: Notification) {
    minimized = false
    sendState()
  }
  func windowDidBecomeKey(_ notification: Notification) { owner?.select(self) }

  func windowWillClose(_ notification: Notification) {
    detach()
    owner?.closed(self)
  }

  func toggleFloat() {
    window.level = window.level == .floating ? .normal : .floating
    sendState()
  }

  private var flags: [String: Any] {
    [
      "active": !minimized, "primary": owner?.primary === self,
      "floating": window.level == .floating,
    ]
  }

  func sendState() { send("window", flags) }

  func updatePreferences() {
    guard let prefs = owner?.preferences else { return }
    web?.pageZoom = min(1.4, max(0.8, prefs["scale"] as? Double ?? 1))
    send("preferences", ["preferences": prefs])
  }

  func performCommand(_ name: String) {
    if ready { send(name) } else { pendingAction = name }
  }

  func send(_ name: String, _ extra: [String: Any] = [:]) {
    guard ready || name == "session", let web, owner?.origin?.isDocument(web.url) == true else {
      return
    }
    var detail = extra
    detail["action"] = name
    web.callAsyncJavaScript(
      "window.dispatchEvent(new CustomEvent('stagewatch-command', {detail}))",
      arguments: ["detail": detail], in: nil, in: .page, completionHandler: nil)
  }

  private func detach() {
    retry?.cancel()
    retry = nil
    ready = false
    web?.configuration.userContentController.removeScriptMessageHandler(forName: "stagewatch")
    web?.navigationDelegate = nil
    web?.uiDelegate = nil
    web?.stopLoading()
    web?.removeFromSuperview()
    web = nil
  }

  func wait(_ text: String, retry: Bool) {
    detach()
    splash.isHidden = false
    message.stringValue = text
    retryButton.isHidden = !retry
  }

  @objc private func retryTapped() {
    crashes.removeAll()
    if owner?.origin == nil { owner?.onCommand?("retry") } else { load() }
  }

  func load() {
    guard let owner, let origin = owner.origin else { return }
    wait("Oberfläche laden …", retry: false)
    var options = flags
    options["id"] = state.id.uuidString
    options["page"] = state.page
    options["production"] = state.production
    options["layout"] = state.layout
    options["preferences"] = owner.preferences
    guard let data = try? JSONSerialization.data(withJSONObject: options) else { return }
    let source = """
      if (location.origin === '\(origin.base)' && location.pathname === '/' && !location.search) {
        window.stagewatchDesktop = \(String(decoding: data, as: UTF8.self));
      }
      """
    let config = WKWebViewConfiguration()
    config.websiteDataStore = owner.store
    config.preferences.javaScriptCanOpenWindowsAutomatically = false
    config.userContentController.addUserScript(
      WKUserScript(source: source, injectionTime: .atDocumentStart, forMainFrameOnly: true))
    // detach() always unregisters this strong handler on close or replacement.
    config.userContentController.add(self, name: "stagewatch")
    let content = window.contentView!
    let view = WKWebView(frame: content.bounds, configuration: config)
    web = view
    view.autoresizingMask = [.width, .height]
    view.allowsBackForwardNavigationGestures = false
    view.allowsLinkPreview = false
    view.underPageBackgroundColor = window.backgroundColor
    view.navigationDelegate = self
    view.uiDelegate = self
    view.isHidden = true
    content.addSubview(view)
    initialRequest = true
    updatePreferences()
    view.load(
      URLRequest(url: origin.root, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 15))
  }

  private func trusted(_ frame: WKFrameInfo) -> Bool {
    guard let origin = owner?.origin, frame.isMainFrame,
      origin.isDocument(web?.url), origin.isDocument(frame.request.url)
    else { return false }
    let source = frame.securityOrigin
    return source.protocol == origin.root.scheme && source.host == "127.0.0.1"
      && source.port == origin.root.port
  }
}

extension Monitor: WKScriptMessageHandler {
  func userContentController(
    _ userContentController: WKUserContentController, didReceive message: WKScriptMessage
  ) {
    guard message.name == "stagewatch", message.webView === web, trusted(message.frameInfo),
      let body = message.body as? [String: Any], let action = body["action"] as? String,
      let owner
    else { return }
    switch action {
    case "ready":
      ready = true
      owner.authenticated(self)
      sendState()
      send("preferences", ["preferences": owner.preferences])
      if let pendingAction {
        self.pendingAction = nil
        send(pendingAction)
      }
    case "view":
      state.update(body)
      if let title = body["pageTitle"] as? String, !title.isEmpty, title.count <= 80,
        title.rangeOfCharacter(from: .controlCharacters) == nil
      {
        window.title = "StageWatch · " + title
      }
      owner.updated(self)
    default:
      // Window operations are explicit foreground actions only. No shell, file
      // paths, server controls, arbitrary URLs or native selectors cross here.
      guard window.isKeyWindow, NSApp.isActive else { return }
      switch action {
      case "new": owner.duplicate(self, body)
      case "float": toggleFloat()
      case "fullscreen": window.toggleFullScreen(nil)
      case "preferences", "about", "help", "diagnostics", "testSound": owner.onCommand?(action)
      default: break
      }
    }
  }
}

extension Monitor: WKNavigationDelegate {
  func webView(
    _ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
    decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
  ) {
    guard webView === web, let origin = owner?.origin,
      let url = navigationAction.request.url, navigationAction.request.httpMethod == "GET"
    else {
      decisionHandler(.cancel)
      return
    }

    if origin.isDocument(url), navigationAction.targetFrame?.isMainFrame == true {
      if navigationAction.navigationType == .other && initialRequest {
        initialRequest = false
        decisionHandler(.allow)
        return
      }
      if navigationAction.navigationType == .reload {
        // Login/logout may request a reload. Refresh the injected view state too.
        decisionHandler(.cancel)
        DispatchQueue.main.async { [weak self, weak webView] in
          if self?.web === webView { self?.load() }
        }
        return
      }
    }
    guard trusted(navigationAction.sourceFrame) else {
      decisionHandler(.cancel)
      return
    }
    if let type = origin.exportType(url), type != .json || navigationAction.shouldPerformDownload {
      decisionHandler(.download)
      return
    }
    decisionHandler(.cancel)
    if navigationAction.navigationType == .linkActivated, window.isKeyWindow, NSApp.isActive,
      url.scheme == "https", url.host == "github.com", url.port == nil,
      url.user == nil, url.password == nil, url.path.hasPrefix("/Wiwaltill/StageWatch/")
    {
      NSWorkspace.shared.open(url)
    }
  }

  func webView(
    _ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
    decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void
  ) {
    guard webView === web, navigationResponse.isForMainFrame,
      let response = navigationResponse.response as? HTTPURLResponse,
      owner?.origin?.isDocument(response.url) == true, response.statusCode == 200,
      response.mimeType == "text/html"
    else {
      decisionHandler(.cancel)
      if webView === web { wait("Ungültige Antwort vom lokalen Server.", retry: true) }
      return
    }
    decisionHandler(.allow)
  }

  func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
    guard webView === web, owner?.origin?.isDocument(webView.url) == true else { return }
    splash.isHidden = true
    webView.isHidden = false
    window.makeFirstResponder(webView)
  }

  func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
    guard webView === web else { return }
    recover()
  }

  func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
    guard webView === web, (error as NSError).code != NSURLErrorCancelled else { return }
    recover()
  }

  func webView(
    _ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!,
    withError error: Error
  ) {
    guard webView === web, (error as NSError).code != NSURLErrorCancelled else { return }
    if (NSURLErrorClientCertificateRequired...NSURLErrorSecureConnectionFailed).contains(
      (error as NSError).code)
    {
      wait(
        "TLS-Verbindung fehlgeschlagen. Vertrauen und lokale IP im Zertifikat prüfen.", retry: true)
    } else {
      recover()
    }
  }

  private func recover() {
    crashes.removeAll { Date().timeIntervalSince($0) > 60 }
    guard crashes.count < 3 else {
      wait("Oberfläche wiederholt unterbrochen. Bitte Serverstatus prüfen.", retry: true)
      return
    }
    crashes.append(Date())
    wait("Oberfläche unterbrochen. Verbindung wird wiederhergestellt …", retry: true)
    let task = DispatchWorkItem { [weak self] in self?.load() }
    retry = task
    DispatchQueue.main.asyncAfter(deadline: .now() + Double(crashes.count), execute: task)
  }
}

extension Monitor: WKUIDelegate {
  // Backdrop clicks cancel the sheet without activating the underlying control.
  private func presentDialog(_ alert: NSAlert, completion: @escaping (NSApplication.ModalResponse) -> Void = { _ in }) {
    let parent = window
    let monitor = NSEvent.addLocalMonitorForEvents(matching: [.leftMouseDown, .keyDown]) { event in
      guard parent.attachedSheet === alert.window else { return event }
      let escape = event.type == .keyDown && event.keyCode == 53 && event.window === alert.window
      if escape || (event.type == .leftMouseDown && event.window === parent) {
        parent.endSheet(alert.window, returnCode: .cancel)
        return nil
      }
      return event
    }
    alert.beginSheetModal(for: parent) { result in
      if let monitor { NSEvent.removeMonitor(monitor) }
      completion(result)
    }
  }

  private func dialog(_ text: String, confirm: Bool = false) -> NSAlert {
    let alert = NSAlert()
    alert.messageText = "StageWatch"
    alert.informativeText = text
    alert.addButton(withTitle: "OK")
    if confirm { alert.addButton(withTitle: "Abbrechen").keyEquivalent = "\u{1b}" }
    return alert
  }

  func webView(
    _ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void
  ) {
    guard webView === web, trusted(frame) else {
      completionHandler()
      return
    }
    presentDialog(dialog(message)) { _ in completionHandler() }
  }

  func webView(
    _ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void
  ) {
    guard webView === web, trusted(frame) else {
      completionHandler(false)
      return
    }
    presentDialog(dialog(message, confirm: true)) {
      completionHandler($0 == .alertFirstButtonReturn)
    }
  }

  func webView(
    _ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String,
    defaultText: String?, initiatedByFrame frame: WKFrameInfo,
    completionHandler: @escaping (String?) -> Void
  ) {
    guard webView === web, trusted(frame) else {
      completionHandler(nil)
      return
    }
    let field = NSTextField(frame: NSRect(x: 0, y: 0, width: 340, height: 24))
    field.stringValue = defaultText ?? ""
    let alert = dialog(prompt, confirm: true)
    alert.accessoryView = field
    alert.window.initialFirstResponder = field
    presentDialog(alert) {
      completionHandler($0 == .alertFirstButtonReturn ? field.stringValue : nil)
    }
  }

  func webView(
    _ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void
  ) {
    guard webView === web, trusted(frame) else {
      completionHandler(nil)
      return
    }
    let panel = NSOpenPanel()
    panel.allowedContentTypes = [.json]
    panel.canChooseDirectories = false
    panel.allowsMultipleSelection = false
    panel.beginSheetModal(for: window) {
      completionHandler($0 == .OK ? panel.urls : nil)
    }
  }
}

extension Monitor: WKDownloadDelegate {
  func webView(
    _ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload
  ) {
    if webView === web { download.delegate = self }
  }

  func download(
    _ download: WKDownload, willPerformHTTPRedirection response: HTTPURLResponse,
    newRequest request: URLRequest, decisionHandler: @escaping (WKDownload.RedirectPolicy) -> Void
  ) {
    decisionHandler(.cancel)
  }

  func download(
    _ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
    completionHandler: @escaping (URL?) -> Void
  ) {
    guard let origin = owner?.origin, download.webView === web,
      let type = origin.exportType(download.originalRequest?.url),
      (response as? HTTPURLResponse)?.statusCode ?? 200 == 200
    else {
      completionHandler(nil)
      presentDialog(dialog("Export nicht verfügbar. Anmeldung und Berechtigungen prüfen."))
      return
    }
    let panel = NSSavePanel()
    panel.allowedContentTypes = [type]
    panel.canCreateDirectories = true
    let name = (suggestedFilename as NSString).lastPathComponent
    panel.nameFieldStringValue =
      name.hasSuffix("." + (type.preferredFilenameExtension ?? ""))
      ? name : "StageWatch." + (type.preferredFilenameExtension ?? "json")
    panel.beginSheetModal(for: window) { [weak self] result in
      guard result == .OK, let url = panel.url, let self, self.web === download.webView,
        self.owner?.origin == origin
      else {
        completionHandler(nil)
        return
      }
      // WKDownload requires a new file. Never delete existing files on its behalf.
      guard !FileManager.default.fileExists(atPath: url.path) else {
        completionHandler(nil)
        self.presentDialog(self.dialog("Datei bereits vorhanden. Bitte mit neuem Namen exportieren."))
        return
      }
      completionHandler(url)
    }
  }

  func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
    guard download.webView === web, (error as NSError).code != NSURLErrorCancelled else { return }
    presentDialog(dialog("Export konnte nicht gespeichert werden. Bitte erneut versuchen."))
  }
}
