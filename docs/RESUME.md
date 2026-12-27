# StageWatch fortsetzen · 27. Dezember 2026

**Entwicklungsbranch** `development/1.0-rc` in Wiwaltill/StageWatch, Ausgangspunkt `main` bei 4f14aa7. [Originaler Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Plan](DEVELOPMENT_PLAN.md) · [Paketprotokoll](IMPLEMENTATION_STATUS.md) · [Abschlussbericht](ABSCHLUSSBERICHT.md) · [Entwurf PR 1](https://github.com/Wiwaltill/StageWatch/pull/1).

## Aktueller Entwicklungsstand

**1.0.0-rc.1** auf dem Entwicklungsbranch. Laufzeitcode und Build des Kandidaten bei [01e931c](https://github.com/Wiwaltill/StageWatch/commit/01e931c). Der Branch enthält die Arbeitspakete 0.4 bis 0.14 in separaten Commits. Noch keine Zusammenführung, kein Release, keine Freigabe für eine Vorstellung. 112 Python-Tests, TypeScript, Vite und automatisierte Browserprüfung auf sieben Bildschirmgrößen bestanden. Zwei lokale Lastmessreihen über insgesamt 296 Sekunden Netto-Messzeit. Der mehrstündige Versuch bleibt offen.

## Zuletzt abgeschlossene Aufgabe

Apple-Silicon-Kandidat lokal und auf GitHub gebaut. [Mac-Workflow](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569346), [Push-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52168569290) und [PR-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52168604248) für den Kandidaten erfolgreich. Frühere Runner-Probleme und Korrekturen stehen im Abschlussbericht. Menüleisten-App, DMG und ZIP sind ad hoc signiert. SQLite-Migration und Import auf getrennten Kopien geprüft, kein Produktivbestand eingecheckt. Der Abschlussbericht dokumentiert Messwerte und Feldgrenzen.

## Aktuell bearbeitete Aufgabe

Die Softwarephase ist abgeschlossen. Aktuelle offene Phase ist die **Abnahme des Kandidaten**. Es läuft keine unbeaufsichtigte Geräteprüfung aus dem Entwicklungsauftrag. Die beiden lokalen Entwicklungsserver wurden kontrolliert beendet. Es wurde kein Testkonto in einem Benutzerbestand eingerichtet.

## Konkret nächste Schritte

1. AGENTS.md und die oben verlinkten Dokumente lesen. `git status -sb`, `git log -12 --oneline` und die Checks im PR prüfen. Keine ungesicherten Änderungen verwerfen. Ein neuer PC benötigt nur das Repository für die Entwicklungsarbeit. Den privaten Veranstaltungsbestand bei Tests durch Demo und Karneval-Vorlage ersetzen.
2. Nach [README](../README.md) mit Python 3.12 und Node 22 einrichten, `python -m pytest -q` und `npm run build --prefix frontend` ausführen. Für lokale Experimente immer eine temporäre STAGEWATCH_DB wählen. Für die [Browserprüfung](MONITOR.md) Playwright installieren. [Mac-Paket](INSTALLATION_MACOS.md) über macos/build.sh oder den GitHub-Workflow reproduzieren.
3. [Erste reale Probe](FIRST_REAL_WORLD_TEST.md) mit der technischen Leitung durchführen. Pro Gerät [Prüfblatt](HARDWARE_VALIDATION.md) ausfüllen. Produktion im Entwurf konfigurieren, Ziele einzeln prüfen und erst nach ausdrücklicher Freigabe aktivieren. Bei Portkonflikten zuerst feststellen, welcher Prozess den Port belegt. Keine fremden Dienste beenden.
4. [Dauertest](LASTTEST.md) separat im Wartungsfenster starten. Für zwölf Stunden und drei Protokollclients `python -m bench.load --sizes 250 --seconds 43200 --clients 3` verwenden. Bei einer Abweichung Transport und Firmware anonymisiert festhalten, einen Regressionstest hinzufügen und nur die betroffene Integration anpassen.
5. [Abnahme](ABNAHME.md) und offene Punkte nachführen. Pro Version oder Integration getrennt committen. Nach jeder Phase und vor Kontextwechsel diese Datei sowie IMPLEMENTATION_STATUS.md aktualisieren. Vor Push Backend, Typprüfung und Build prüfen. Keine Änderungen anderer Repositories und kein öffentliches Release.

## Offene Fehler und ausstehende Tests

Kein bekannter reproduzierbarer Ausfall der abschließenden automatisierten Suite. [Bekannte Grenzen](KNOWN_LIMITATIONS.md) beachten. Einzelne Bedienelemente für eingeschränkte Rollen bleiben sichtbar, Schreibrechte prüft der Server. Noch ausstehend sind ein echter iPad-Test über TLS mit WLAN-Wechsel, Start und Menübedienung auf einem weiteren Apple-Silicon-Mac, Gatekeeper, Ruhezustand und Energieversorgung, reale Geräte- und Firmwarevergleiche, Audio-Routing, parallele Bedienprogramme, mehrstündige Last und Generalprobe. Browser-Screenshots ersetzen keine physische Abnahme.

## Blockierte Funktionen

Eine stabile 1.0.0 setzt dokumentierte Hardwareabnahme und ausdrückliche Zustimmung des Benutzers voraus. Developer-ID-Signierung und Apple-Notarisierung benötigen eigene Zugangsdaten. Vollständige ISO-Dateibelege, einzelne private Switch-Werte, grandMA3-Session, Slot und DMX-Key, einige Funk- und Clockwerte sowie gesonderte Multiview-Leserechte bleiben abhängig von echten Datenquellen. [Externer Multiview-Auftrag](external-integrations/NDI-Multiview.md). Keine positiven Statusannahmen aus Ping, Prozesslauf oder Quellenauswahl ableiten.

## Lokaler Bestand beim bisherigen Auftraggeber

Der Entwicklungsbestand im ignorierten Verzeichnis data ist vom App-Ordner unter Application Support getrennt. Auf dem bisherigen Mac wurde aus einer nur lesend gewonnenen Kopie die private Datei `data/Karneval-2027-StageWatch.json` ohne Historie erzeugt. Import in einer temporären Installation als Entwurf mit 46 Objekten und neun Instanzzuordnungen bestätigt. Die Datei enthält Netzdetails und bleibt außerhalb von Git. Sie ist für den Quellstart und für automatisierte Tests entbehrlich. Bei Bedarf über die [Produktionsverwaltung](TRANSFER.md) in einen neuen App-Bestand einlesen. Bei Namenskonflikt erst vorhandenen Bestand prüfen.
