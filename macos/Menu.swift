import AppKit

@MainActor
final class ApplicationMenu: NSObject {
  var command: ((String) -> Void)?
  private func section(_ title: String) -> NSMenu {
    let item = NSMenuItem()
    let menu = NSMenu(title: title)
    NSApp.mainMenu?.addItem(item)
    item.submenu = menu
    return menu
  }
  private func add(
    _ menu: NSMenu, _ title: String, _ name: String, _ key: String = "",
    _ mods: NSEvent.ModifierFlags = [.command]
  ) {
    let item = menu.addItem(withTitle: title, action: #selector(route(_:)), keyEquivalent: key)
    item.target = self
    item.representedObject = name
    item.keyEquivalentModifierMask = mods
  }
  @objc private func route(_ sender: NSMenuItem) {
    if let name = sender.representedObject as? String { command?(name) }
  }
  func install() {
    NSApp.mainMenu = NSMenu()
    let app = section("StageWatch")
    add(app, "Über StageWatch", "about")
    app.addItem(.separator())
    add(app, "Einstellungen …", "preferences", ",")
    app.addItem(.separator())
    app.addItem(
      withTitle: "StageWatch ausblenden", action: #selector(NSApplication.hide(_:)),
      keyEquivalent: "h")
    app.addItem(
      withTitle: "Andere ausblenden", action: #selector(NSApplication.hideOtherApplications(_:)),
      keyEquivalent: "h"
    ).keyEquivalentModifierMask = [.command, .option]
    app.addItem(
      withTitle: "Alle einblenden", action: #selector(NSApplication.unhideAllApplications(_:)),
      keyEquivalent: "")
    app.addItem(.separator())
    add(app, "StageWatch beenden", "quit", "q")
    let file = section("Datei")
    add(file, "Neue Produktion …", "newProduction", "n", [.command, .shift])
    add(file, "Produktion öffnen …", "production", "o")
    file.addItem(.separator())
    add(file, "Importieren …", "import")
    add(file, "Exportieren …", "export")
    add(file, "Sicherung erstellen", "backup")
    file.addItem(.separator())
    file.addItem(
      withTitle: "Fenster schließen", action: #selector(NSWindow.performClose(_:)),
      keyEquivalent: "w")
    let edit = section("Bearbeiten")
    for (title, action, key) in [
      ("Widerrufen", "undo:", "z"), ("Wiederholen", "redo:", "Z"), ("Ausschneiden", "cut:", "x"),
      ("Kopieren", "copy:", "c"), ("Einsetzen", "paste:", "v"),
      ("Alles auswählen", "selectAll:", "a"),
    ] {
      edit.addItem(withTitle: title, action: Selector(action), keyEquivalent: key)
    }
    let view = section("Ansicht")
    add(view, "Dashboard", "dashboard", "1")
    add(view, "Monitoring", "monitoring", "2")
    add(view, "Produktion", "production", "3")
    add(view, "System", "account", "4")
    view.addItem(.separator())
    add(view, "Monitoring-Modus umschalten", "monitor", "m", [.command, .shift])
    add(view, "Vollbild umschalten", "fullscreen", "f", [.command, .control])
    add(view, "Neues Fenster", "new", "n")
    add(view, "Im Vordergrund halten umschalten", "float")
    view.addItem(.separator())
    add(view, "Layout bearbeiten …", "layouts")
    add(view, "Layout sperren", "lock")
    let monitoring = section("Monitoring")
    add(monitoring, "Systemcheck starten", "check")
    add(monitoring, "Störungen anzeigen", "incidents")
    add(monitoring, "Alarmtest …", "alarm")
    add(monitoring, "Betriebsphase auswählen …", "phase")
    let windows = section("Fenster")
    windows.addItem(
      withTitle: "Minimieren", action: #selector(NSWindow.performMiniaturize(_:)),
      keyEquivalent: "m")
    windows.addItem(
      withTitle: "Alle nach vorne bringen", action: #selector(NSApplication.arrangeInFront(_:)),
      keyEquivalent: "")
    NSApp.windowsMenu = windows
    let help = section("Hilfe")
    add(help, "Benutzerhandbuch", "help", "?")
    add(help, "Diagnoseexport …", "diagnosticExport")
    add(help, "Versionsinformationen", "about")
    NSApp.helpMenu = help
  }
}
