// Test-only entry point. The shipping binary has no option to override its home.
import AppKit
import WebKit

@main @MainActor
private struct LauncherProbe {
  static func main() {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    let delegate = StageWatch()
    app.delegate = delegate
    Task { @MainActor in
      let timeout = Date().addingTimeInterval(80)
      func tick() async {
        precondition(Date() < timeout, "Kein gesunder Start oder Wiederanlauf")
        try? await Task.sleep(nanoseconds: 150_000_000)
      }
      @MainActor func loaded() -> Bool {
        NSApp.windows.contains {
          $0.contentView?.subviews.contains { ($0 as? WKWebView)?.isHidden == false } == true
        }
      }
      while !delegate.settled || !loaded() { await tick() }
      let top = NSApp.mainMenu!.items.compactMap { $0.submenu?.title }
      for name in ["Datei", "Ansicht", "Monitoring", "Fenster", "Hilfe"] {
        precondition(top.contains(name))
      }
      for window in NSApp.windows
      where window.contentView?.subviews.contains(where: { $0 is WKWebView }) == true {
        window.close()
      }
      precondition(!delegate.windows.hasWindows && delegate.settled)
      _ = delegate.applicationShouldHandleReopen(app, hasVisibleWindows: false)
      while !loaded() { await tick() }
      let directory = URL(fileURLWithPath: CommandLine.arguments[2])
      try! Data().write(to: directory.appendingPathComponent("ready"))
      while !FileManager.default.fileExists(
        atPath: directory.appendingPathComponent("shutdown").path) || !delegate.settled || !loaded()
      { await tick() }
      fputs("Testserver wieder verbunden. Beende App.\n", stderr)
      NSApp.terminate(nil)
    }
    withExtendedLifetime(delegate) { app.run() }
  }
}
