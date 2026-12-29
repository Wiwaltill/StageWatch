# StageWatch · Fortsetzung

1. Zuerst docs/RESUME.md, docs/MASTER_DEVELOPMENT_TASK.md, docs/IMPLEMENTATION_STATUS.md und diese Datei lesen. Arbeitsbaum und Verlauf prüfen. Den aktuellen Desktopauftrag in docs/DESKTOP_DEVELOPMENT_TASK.md beachten. Direkt auf `main` arbeiten, committen und nach Tests auf `origin/main` pushen. Keine ungesicherten Änderungen verwerfen.
2. README.md, CHANGELOG.md, docs/ARCHITEKTUR.md, docs/ARCHITECTURE_DECISIONS.md, docs/API.md, docs/SCHNITTSTELLEN.md, docs/BENUTZERANLEITUNG.md, docs/ABNAHME.md und die zu betroffenen Adaptern gehörenden Anleitungen lesen.
3. Pro Version oder Integration getrennt committen. Nach jeder Phase und bei Kontextwechsel docs/RESUME.md und docs/IMPLEMENTATION_STATUS.md aktualisieren. Änderungen im CHANGELOG nachführen. Tests vor Push ausführen. Kein Force-Push, kein öffentliches Release. Erst nach dokumentierter Hardwareabnahme und ausdrücklicher Nutzerfreigabe eine stabile Version freigeben.

## Automatisches lokales Update auf Tills Mac

Nach jedem abgeschlossenen Änderungspaket mit Auswirkungen auf die App im lokalen Codex-Arbeitsablauf automatisch bauen, installieren und neu starten. Diese Nutzerpräferenz gilt für Tills Entwicklungs-Mac mit bestehender Installation, nicht für CI, fremde Rechner oder reine Dokumentationsänderungen. Mehrere zusammengehörige Commits nur einmal ausrollen. Kein Hintergrunddienst.

1. Frontend frisch bauen, Tests ausführen, mit der Build-Umgebung aus der [Mac-Anleitung](docs/INSTALLATION_MACOS.md) `macos/build.sh` vollständig durchlaufen lassen. Nur das gerade geprüfte Paket verwenden.
2. Aktive Phasen lokal lesend prüfen. Bei laufender Show oder unbekanntem Status Update vorbereiten und den Neustart zurückstellen. Niemals den Schutzdialog umgehen oder Prozesse erzwingen. Keine Betriebsmodi ändern.
3. Neue App separat bereitstellen und Signatur prüfen. Installierte App regulär beenden, auf Serverende warten. Bisherige App und vollständigen Datenordner privat außerhalb des Repositories sichern. Nur `/Applications/StageWatch.app` austauschen und genau diesen Pfad öffnen.
4. App- und Serverprozess, lokale Serverantwort, ausgelieferte Frontend-Dateien gegen den Build sowie Datenbankintegrität und Produktion prüfen. Ergebnis und etwaige Blockade melden. Bei Fehlern Sicherung erhalten, keine Datenbank ungefragt zurückspielen.

## Laufzeit und Sicherheit

- Deutsche FOH-Oberfläche, offline auf Apple Silicon. Keine externen Laufzeitressourcen oder Telemetrie. Andere Repositories, Referenzprogramme und Geräte ausschließlich lesen. Keine automatische Installation von Plugins in produktiven Programmen. Keine unaufgeforderten Prüfungen realer Technik. Keine direkten Sony- oder Hisense-Verbindungen, keine zusätzlichen NDI-Streams.
- Ein Serverprozess für SQLite, Scheduler, Sitzungen und WebSockets. Nur ausdrücklich aktive reale Produktionen abfragen. Keine Netzwerkabfragen über Demo-Geräte und keine Steuerbefehle. Erreichbarkeit, Kommunikation, Betrieb und Signal trennen. Fehlende Werte unbekannt lassen.
- Keine Passwörter, Token, Zertifikatsschlüssel, Datenbanken, Sicherungen, benutzerspezifischen Konfigurationen oder generierten Pakete in Git. Zugriffsrechte auf dem Server durchsetzen. Neue Exportfelder prüfen. Der Produktionsimport darf die Überwachung nicht freigeben.
- Schema 4 nur mit Sicherung und getesteter Migration erweitern. Prüfberichte sind historische Snapshots. Geräteverweise, Regeln, Netzreferenzen, Topologie und Widgets beim Import umschreiben. Änderungen an Phasen, Prüfläufen und Layouts revisionsgesichert speichern.

## Zuständigkeiten

- backend/main.py besitzt App-Lebenszyklus, Prüfplanung, HTTP-Schreibwege und WebSockets. inventory.py, schema.py und phases.py besitzen Modelle, Migration und Vorlagen. telemetry.py und extensions.py registrieren die lesenden Adapter. system_metrics.py erfasst den Host. reports.py erzeugt PDFs.
- access.py schützt API und WebSockets. backups.py, transfer.py, diagnostics.py und widgets.py decken Sicherung, Austausch, Diagnose und Layouts ab. Die Integrationsmodule und ihre Tests folgen den Themen des Handbuchs.
- frontend/src/main.tsx führt die Seiten zusammen. WebSocket v3 sendet partielle Zustände. Ausgelassene Felder beibehalten, bei fehlendem Puls oder unhealthy keine Live-Werte bestätigen. Navigation.tsx, Alarm.tsx, Widgets.tsx und Operations.tsx für die jeweiligen UI-Bereiche pflegen.
- macos/ enthält die native App, Serverstart, Smoke-Test und Paketierung. Launcher.swift besitzt den Serverprozess, DesktopWindows.swift die vertrauensgebundenen WKWebViews. Status.swift und Alarm.swift erhalten die Zusammenfassung aus backend/desktop_status.py über die private Pipe. Keine weiteren Prüfprozesse in Fenstern starten. FohDashboard.tsx rendert Standardansicht und Charts. Desktop.ts kapselt die optionale native Brücke. Der native Start hat einen eigenen Datenordner. Die Swift-CoreMIDI-Brücke liegt in backend/StageWatchMTC.swift.

## Prüfen

Python 3.12 und Node 22 verwenden. Befehle in README.md und docs/INSTALLATION_MACOS.md. Vor jedem Push mit temporären Datenbanken python -m pytest -q und im frontend npm run build ausführen. Für visuelle Änderungen Browser prüfen, python -m bench.browser laut docs/MONITOR.md. Lastmessung mit python -m bench.load laut docs/LASTTEST.md. Für Quellversuche STAGEWATCH_DB auf eine frische temporäre Datei setzen. Kein Test darf unbemerkt eine laufende Installation ansprechen. Nach Push beide Workflows prüfen. CI-Läufe, Fehlversuche, tatsächliche Messdauer, Einschränkungen und ausstehende Hardwaretests sachlich protokollieren.


## Desktop ab 1.1.0-rc.1

- [Desktopbericht](docs/DESKTOP_REPORT.md), [Entscheidungen](docs/ARCHITECTURE_DECISIONS.md) und [Installationsanleitung](docs/INSTALLATION_MACOS.md) lesen. Historischer Vergleich der Desktopentwicklung mit 1.0 RC über `git diff 0c22b5d..6c4e18c`.
- Bei neuen Seiten die IDs in main.tsx stabil halten, die Bereichszuordnung in Navigation.tsx, die erlaubten IDs in DesktopWindows.swift und die Prüfungen unter bench anpassen. Nur eng definierte Benutzeraktionen aus dem lokalen Hauptdokument annehmen. Keine Steuerfunktionen für externe Showprogramme.
- Auf dem Mac nach Frontend-Build den verdeckten Test `python -m bench.native` im Projektordner ausführen. `macos/build.sh` prüft zusätzlich die eingebettete Serverdatei, Statusanzeige, Signalplanung und den App-Lebenszyklus. Nur die Testkompilierung mit LAUNCHER_TEST erlaubt einen separaten Arbeitsordner. Die Produktiv-App nie für unbeaufsichtigte Tests verwenden. Screenshot-Belege nach Browser, WKWebView und AppKit unterscheiden. Keine personenbezogenen Daten einchecken.
