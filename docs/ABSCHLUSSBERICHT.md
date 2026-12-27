# StageWatch 1.0.0-rc.1 · Bericht zur technischen Abnahme

**Testkandidat vom 27. Dezember 2026.** [Entwurf PR 1](https://github.com/Wiwaltill/StageWatch/pull/1) · [Code des Kandidaten](https://github.com/Wiwaltill/StageWatch/commit/01e931c) · [Änderungen gegenüber dem Ausgangspunkt](https://github.com/Wiwaltill/StageWatch/compare/4f14aa7...01e931c) · [Unveränderter Auftrag](MASTER_DEVELOPMENT_TASK.md)

Der Entwicklungsbranch ist development/1.0-rc. Keine Zusammenführung in main, kein Tag und kein öffentliches Release. Der nächste Freigabeschritt ist die dokumentierte technische Probe am späteren Aufbau.

## Funktionsumfang und Bewertung

Die Bewertung gilt jeweils für die konkret beschriebene Funktion. Die vollständige [Gerätematrix](HARDWARE_VALIDATION.md) enthält die Konfiguration, Protokolle, Ports, automatische Prüfungen, ausstehenden Feldtests und möglichen Wechselwirkungen pro Ziel.

| Paket und Commit | Ergebnis | Bewertung |
|---|---|---|
| [Grundlage](https://github.com/Wiwaltill/StageWatch/commit/0bdf11e) | Schema 4, Migration mit Sicherung, explizite Aktivierung, Entwurf, Pause, Archiv und isolierte Demo | Vollständig implementiert und automatisch getestet |
| [0.4](https://github.com/Wiwaltill/StageWatch/commit/dfa1414) | Alarmstufen, Priorisierung, Stummschaltung, Eskalation, Quittierung, Geräteansicht, lokaler Test und Synthesetöne | Implementiert, Hardwareabnahme ausstehend |
| [0.5](https://github.com/Wiwaltill/StageWatch/commit/f3a2165) | Lokale Prozess-, CPU-, RAM-, Laufwerks-, Energie- und Netzdaten, Verläufe und Grenzwerte | Implementiert, Hardwareabnahme ausstehend |
| 0.5 | GPU, Sensorwerte, Anwendungsreaktion und Netzwerkauslastung abhängig von verfügbaren Zählern | Teilweise implementiert |
| [0.6](https://github.com/Wiwaltill/StageWatch/commit/f72eaec) | M4250 mit GET, Portansicht und Topologie. Private MIB-Werte und PoE je Port nur begrenzt belegbar | Teilweise implementiert |
| [0.7](https://github.com/Wiwaltill/StageWatch/commit/ea29113) | ATEM Constellation und SDI Pro ISO über Companion, Aufnahmeübersicht mit Sony, Phasenregeln und Restzeiten | Teilweise implementiert |
| 0.7 | Vollständiger ISO-Dateinachweis und nicht veröffentlichte SSD-Fehler ohne zusätzliche Quelle | Technisch blockiert |
| [0.8](https://github.com/Wiwaltill/StageWatch/commit/58957f6) | Magewell und BirdDog über Diagnose-GET oder vorhandene Companion-Verbindung, Sollquelle, manuelle Sichtprüfung | Implementiert, Hardwareabnahme ausstehend |
| 0.8 | Optionaler Multiview-Status. Zusätzliche Senderdaten und eigenständige Leseberechtigung erfordern externe Arbeit | Teilweise implementiert |
| [0.9](https://github.com/Wiwaltill/StageWatch/commit/d35da77) | ArtTimeCode, CoreMIDI und Zeitvergleich | Implementiert, Hardwareabnahme ausstehend |
| 0.9 | QLab 5 Workspace, Playhead und laufende Cues. Optionaler grandMA3-Heartbeat mit Sequenz und Cue | Teilweise implementiert |
| 0.9 | Verifizierte Session, Timecode-Slot und DMX-Key-Freigabe in grandMA3 | Nicht implementiert |
| [0.10](https://github.com/Wiwaltill/StageWatch/commit/106838c) | Shure QLXD4 mit Empfänger-, Sender- und Batteriestatus, Funkansicht, Midas M32R mit lesendem OSC | Teilweise implementiert |
| 0.10 | Verlässliche aktive Midas-Szene, Pegelabonnements und tatsächlicher Clock-Lock | Nicht implementiert |
| [0.11 Zugriff](https://github.com/Wiwaltill/StageWatch/commit/8c121b7) | Ersteinrichtung ohne Vorgaben, lokale Konten und serverseitige Rollen für HTTP und WebSocket | Vollständig implementiert und automatisch getestet |
| [0.11 Sicherung](https://github.com/Wiwaltill/StageWatch/commit/c6f449d) und [Transfer](https://github.com/Wiwaltill/StageWatch/commit/b1976dc) | Geprüfte SQLite-Kopien mit Zeitplan, Rotation und Sicherheitskopie vor Restore. Produktion kopieren und importieren, optional abgeschlossene Vorfälle | Vollständig implementiert und automatisch getestet |
| [0.11 Diagnose](https://github.com/Wiwaltill/StageWatch/commit/bfaa9d7) | Bereinigtes ZIP, Heartbeat, Erkennung stehender Schleifen und Datenbanksperren | Vollständig implementiert und automatisch getestet |
| [0.12](https://github.com/Wiwaltill/StageWatch/commit/bd4d126) | Native Menüleiste, arm64-App, DMG, ZIP, QR-Code, TLS-Option und Neustartschutz | Implementiert, Hardwareabnahme ausstehend |
| 0.12 | Developer-ID-Signierung und Apple-Notarisierung im Workflow vorbereitet, ohne entsprechende Freigabe und Zugang nicht ausgeführt | Technisch blockiert |
| [0.13 Widgets](https://github.com/Wiwaltill/StageWatch/commit/386fc91) und [Monitor](https://github.com/Wiwaltill/StageWatch/commit/d271a0a) | Vier Menügruppen, 18 Widget-Typen, Layoutrevision, Sperre, Monitoransicht mit Rotation und optionalem Wake Lock | Implementiert, Hardwareabnahme ausstehend |
| [0.14 Scheduler](https://github.com/Wiwaltill/StageWatch/commit/1d54731) und [Störungen](https://github.com/Wiwaltill/StageWatch/commit/e4f2969) | Zeitgrenzen, isolierte Gerätejobs, Backoff, getrennte Alarmbewertung, begrenzte Historie und WebSocket-Cache | Vollständig implementiert und automatisch getestet |
| [0.14 Messungen](https://github.com/Wiwaltill/StageWatch/commit/5f90e71) | Lastumgebung und dokumentierte Kurzmessungen mit drei Browsern. Der mehrstündige Lauf steht aus | Teilweise implementiert |
| Bestand 0.1 bis 0.3 | Demo, Inventar, 46er-Vorlage, Netze, Abhängigkeiten, Phasen, Erwartungen, Systemcheck und PDF | Vollständig implementiert und automatisch getestet |
| Bestand 0.2 | Companion, Sony und Hisense nur über bestehende Module, Stream-Deck-Surfaces und Show-Timer. USB, Dock und tatsächlich dargestelltes Bild separat prüfen | Implementiert, Hardwareabnahme ausstehend |
| Router und Network Docks | Generische Erreichbarkeit, TCP und manuelle Zuordnungen. Eigene herstellerspezifische Diagnose | Nicht implementiert |

## Tatsächlich ausgeführte Prüfungen

- 112 Python-Tests lokal bestanden, TypeScript und Vite erfolgreich. [Fehlerszenarien](FEHLERSZENARIEN.md) einschließlich paralleler Quittierung, Quellenverlust, Konfigurationswechsel und Serverstillstand. Ungültige numerische Messwerte werden am Adapter abgefangen.
- Chrome auf dem Mac mit 1920 × 1080, 2560 × 1440, 3840 × 2160, 1440 × 900, 1180 × 820, 820 × 1180 und 390 × 844. Automatisierte Navigation, Layoutspeicherung über Reload, Vorlagenerstellung und Warnung nach Serverstopp. Überdecktes Menü und bei Vollbildwechsel doppelte Phasenleisten gefunden, korrigiert und erneut geprüft. Screenshots sind eine Prüfhilfe. Safari und echtes iPad fehlen.
- Migration einer lesend gewonnenen Kopie von Schema 3 auf 4 mit unveränderten Geräte-Konfigurationen. Privater Produktionstransfer ohne Historie erfolgreich in eine frische temporäre Datenbank eingelesen. Reale Daten bleiben lokal und gelangen weder in Git noch in Build-Artefakte.
- Lokaler arm64-Build mit PyInstaller und Swift. DMG-Integrität, Prüfsummen, ZIP-Test und strikte Signaturprüfung bestanden. Ausgepackter Server mit temporärer Datenbank, Ersteinrichtung, Neustart, erneuter Anmeldung, WebSocket v3, Diagnose-ZIP, Frontend-Dateien und Fremdschlüsseln geprüft. Die signierten Komponenten verwenden lokale Ad-hoc-Signaturen. Eine Apple-Notarisierung wurde nicht durchgeführt.

### Belastung

Zwei Browsermessreihen mit drei Chrome-Kontexten auf dem M3 Max, vier Größen je 24 bzw. 50 Sekunden. Insgesamt 296 Sekunden Netto-Messzeit in getrennten Versuchen. Ergebnisse der zweiten Reihe laut [Messbericht und Dauertest](LASTTEST.md).

| Simulierte Objekte | Mittlere Server-CPU | RSS-Spitze | HTTP P95 | Browser P95 | Längste Nachrichtenpause |
|---:|---:|---:|---:|---:|---:|
| 50 | 2,27 % | 77,06 MiB | 8,36 ms | 23,29 ms | 1,03 s |
| 100 | 2,90 % | 80,02 MiB | 6,58 ms | 19,78 ms | 1,06 s |
| 250 | 4,68 % | 100,72 MiB | 7,83 ms | 23,94 ms | 1,07 s |
| 500 | 7,62 % | 140,64 MiB | 21,52 ms | 27,01 ms | 1,14 s |

Bei 500 Objekten 5000 Prüfungen, davon 150 simulierte Ausfälle, höchstens acht parallele Demo-Prüfungen. Neuaufbau des Clients in 85,95 ms, Wachstum der SQLite-Hauptdatei um 12 KiB, keine unbehandelten JavaScript-Fehler. Damit ist eine mehrstündige Speicherstabilität noch offen. Drei lokale Browser ersetzen weder reales WLAN noch die gleichzeitige Last der Steuerprogramme.

## Zu Hause prüfen und Abnahme vorbereiten

1. [Installation und Start](INSTALLATION_MACOS.md) auf dem Mac. Erstes Konto einrichten und [Demo](SCHNELLSTART.md) öffnen. Bei Bedarf vorhandene Produktion als JSON über **Konfiguration → Produktionen** einlesen. Zunächst im Entwurf lassen.
2. Ohne Veranstaltungstechnik die Phasenvorschau, manuelle Checkliste und PDF, Diagnose, Benutzerrollen, Layouts, Alarme am getrennten Ausgang und gesicherte Rückkehr in einer entbehrlichen Testinstallation ausprobieren. Systemmetriken spiegeln den tatsächlichen Mac wider.
3. [Testeinstieg mit Hardware](FIRST_REAL_WORLD_TEST.md) abarbeiten. Je Integration Gegenprobe und Firmware in der [Matrix](HARDWARE_VALIDATION.md) vermerken. Keine Geräte zu Testzwecken im laufenden Showbetrieb abschalten.
4. Eine komplette Generalprobe mit echten Steuerprogrammen und einen mehrstündigen Lauf protokollieren. [Offene Grenzen](KNOWN_LIMITATIONS.md) bewerten. Freigabeentscheidung der technischen Leitung gesondert dokumentieren.

## Externe Projekte

Keine anderen Repositories verändert. Für die verwendeten bestehenden Show-Timer-, Sony- und Hisense-Lesepfade ist keine Änderung vorausgesetzt. Für eine gesonderte Multiview-Diagnoseberechtigung und zusätzliche verlässliche Senderdaten liegt ein [separater Auftrag](external-integrations/NDI-Multiview.md) vor. Der [optionale grandMA3-Export](grandma3/README.md) liegt nur als Quellartefakt vor. Kein automatischer Einbau in eine Show. Ein eigenes Companion-Modul bleibt auftragsgemäß zurückgestellt.

## CI und Installationsartefakte

| Lauf | Ergebnis |
|---|---|
| [Mac-Build des Zwischenstands](https://github.com/Wiwaltill/StageWatch/actions/runs/52167452064) | Fehlgeschlagen. Für den gewählten arm64-Runner war Python 3.12.12 nicht verfügbar. Der Workflow wählt jetzt eine verfügbare 3.12-Patchversion. |
| [Erster Browser-CI-Lauf](https://github.com/Wiwaltill/StageWatch/actions/runs/52167950882) | Fehlgeschlagen. Das verwendete Playwright-Paket unterstützte Ubuntu 26.04 nicht. Nach Festlegung auf Ubuntu 24.04 bestand der [Folgelauf](https://github.com/Wiwaltill/StageWatch/actions/runs/52168121050). |
| [RC-Push](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569290) und [RC-Pull-Request](https://github.com/Wiwaltill/StageWatch/actions/runs/52168604248) | Erfolgreich. TypeScript, Vite, Python-Tests und Browserprüfung mit [Screenshots](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569290/artifacts/17999971072). |
| [Mac-Build des Kandidaten](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569346) | Erfolgreich auf Apple Silicon. [Testpaket laden](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569346/artifacts/17999866314) oder [Build-Log laden](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569346/artifacts/17998659664). |

Mehrere Mac-Läufe für frühere Zwischenstände wurden durch neuere Pushes ersetzt und abgebrochen. Die Artefakte des erfolgreichen Laufs gehören zum Commit 01e931c. Das Paket enthält die App in DMG und ZIP, Prüfsummen und Release Notes. Für den Download sind gegebenenfalls GitHub-Anmeldung und Repository-Zugriff nötig. Bei abgelaufenen Artefakten über den Workflow StageWatch macOS ohne Signier- oder Notarisierungsoption einen neuen Testbuild erstellen.

Die App zeigt über StageWatchVersion die Kennung 1.0.0-rc.1. Die rein numerische Bundle-Kurzversion ist 1.0.0. Daraus folgt keine Freigabe. Ein separat lokal gebautes Testpaket hat eigene Prüfsummen. Immer die zum jeweiligen Build mitgelieferte SHA256SUMS verwenden.
