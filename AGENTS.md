# StageWatch · Fortsetzung

1. Zuerst docs/RESUME.md, docs/MASTER_DEVELOPMENT_TASK.md, docs/IMPLEMENTATION_STATUS.md und diese Datei lesen. Arbeitsbaum und Verlauf prüfen. Den aktuellen Desktopauftrag in docs/DESKTOP_DEVELOPMENT_TASK.md beachten. Der Entwicklungszweig ist development/1.1-desktop. Keine ungesicherten Änderungen verwerfen.
2. README.md, CHANGELOG.md, docs/ARCHITEKTUR.md, docs/ARCHITECTURE_DECISIONS.md, docs/API.md, docs/SCHNITTSTELLEN.md, docs/BENUTZERANLEITUNG.md, docs/ABNAHME.md und die zu betroffenen Adaptern gehörenden Anleitungen lesen.
3. Pro Version oder Integration getrennt committen. Nach jeder Phase und bei Kontextwechsel docs/RESUME.md und docs/IMPLEMENTATION_STATUS.md aktualisieren. Änderungen im CHANGELOG nachführen. Tests vor Push ausführen. Kein Force-Push, kein öffentliches Release. Erst nach dokumentierter Hardwareabnahme und ausdrücklicher Nutzerfreigabe auf 1.0.0 wechseln.

## Laufzeit und Sicherheit

- Deutsche FOH-Oberfläche, offline auf Apple Silicon. Keine externen Laufzeitressourcen oder Telemetrie. Andere Repositories, Referenzprogramme und Geräte ausschließlich lesen. Keine automatische Installation von Plugins in produktiven Programmen. Keine unaufgeforderten Prüfungen realer Technik. Keine direkten Sony- oder Hisense-Verbindungen, keine zusätzlichen NDI-Streams.
- Ein Serverprozess für SQLite, Scheduler, Sitzungen und WebSockets. Nur ausdrücklich aktive reale Produktionen abfragen. Keine Netzwerkabfragen über Demo-Geräte und keine Steuerbefehle. Erreichbarkeit, Kommunikation, Betrieb und Signal trennen. Fehlende Werte unbekannt lassen.
- Keine Passwörter, Token, Zertifikatsschlüssel, Datenbanken, Sicherungen, benutzerspezifischen Konfigurationen oder generierten Pakete in Git. Zugriffsrechte auf dem Server durchsetzen. Neue Exportfelder prüfen. Der Produktionsimport darf die Überwachung nicht freigeben.
- Schema 4 nur mit Sicherung und getesteter Migration erweitern. Prüfberichte sind historische Snapshots. Geräteverweise, Regeln, Netzreferenzen, Topologie und Widgets beim Import umschreiben. Änderungen an Phasen, Prüfläufen und Layouts revisionsgesichert speichern.

## Zuständigkeiten

- backend/main.py besitzt App-Lebenszyklus, Prüfplanung, HTTP-Schreibwege und WebSockets. inventory.py, schema.py und phases.py besitzen Modelle, Migration und Vorlagen. telemetry.py und extensions.py registrieren die lesenden Adapter. system_metrics.py erfasst den Host. reports.py erzeugt PDFs.
- access.py schützt API und WebSockets. backups.py, transfer.py, diagnostics.py und widgets.py decken Sicherung, Austausch, Diagnose und Layouts ab. Die Integrationsmodule und ihre Tests folgen den Themen des Handbuchs.
- frontend/src/main.tsx führt die Seiten zusammen. WebSocket v3 sendet partielle Zustände. Ausgelassene Felder beibehalten, bei fehlendem Puls oder unhealthy keine Live-Werte bestätigen. Navigation.tsx, Alarm.tsx, Widgets.tsx und Operations.tsx für die jeweiligen UI-Bereiche pflegen.
- macos/ enthält Menüleisten-App, Serverstart, Smoke-Test und Paketierung. Der native Start hat einen eigenen Datenordner. Die Swift-CoreMIDI-Brücke liegt in backend/StageWatchMTC.swift.

## Prüfen

Python 3.12 und Node 22 verwenden. Befehle in README.md und docs/INSTALLATION_MACOS.md. Vor jedem Push mit temporären Datenbanken python -m pytest -q und im frontend npm run build ausführen. Für visuelle Änderungen Browser prüfen, python -m bench.browser laut docs/MONITOR.md. Lastmessung mit python -m bench.load laut docs/LASTTEST.md. Für Quellversuche STAGEWATCH_DB auf eine frische temporäre Datei setzen. Kein Test darf unbemerkt eine laufende Installation ansprechen. Nach Push beide Workflows prüfen. CI-Läufe, Fehlversuche, tatsächliche Messdauer, Einschränkungen und ausstehende Hardwaretests sachlich protokollieren.
