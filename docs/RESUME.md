# StageWatch fortsetzen · 1.1.0-rc.1

**Entwicklungsbranch** `development/1.1-desktop` ab `development/1.0-rc` bei 0c22b5d. [Originaler Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Desktopauftrag](DESKTOP_DEVELOPMENT_TASK.md) · [Paketprotokoll](IMPLEMENTATION_STATUS.md) · [Bericht 1.0](ABSCHLUSSBERICHT.md).

## Aktueller Entwicklungsstand

Die im Paketprotokoll unter 1.1 aufgeführten Schritte bauen auf dem vollständigen RC 1.0 mit Schema 4 auf. Keine Zusammenführung, Veröffentlichung oder Freigabe für eine Vorstellung. 

## Zuletzt abgeschlossene Aufgabe

AppKit-Beendigung nach Serverabsturz absichern und Updatetest aufnehmen – Die modale Beenden-Schleife erhielt die Rückmeldung des Servers zuvor zu spät. Testlauf vom 1.0-Paket auf 1.1 mit separatem Konto und 46 Vorlagenobjekten, echtem Testserverabsturz und sauberem Ende bestanden. Stummschaltung, Eskalation und Wiederholung ohne Tonausgabe geprüft.

## Aktuell bearbeitete Aufgabe

Handbuch und Installation aktualisieren, anschließend Paket und Actions erneut vollständig prüfen.

## Konkret nächste Schritte

1. AGENTS.md und die oben verlinkten Dokumente lesen, Arbeitsbaum und Verlauf prüfen. Die nächste Aufgabe anhand des Desktopauftrags fortsetzen.
2. Python 3.12 und Node 22 nach README einrichten. Für Versuche immer eine temporäre STAGEWATCH_DB oder das isolierte Paketprüfprogramm verwenden. Die installierte App und private Bestände unangetastet lassen. Kein automatischer Zugriff auf reale Geräte. Pro Arbeitspaket getrennt committen, beide Protokolle aktualisieren.
3. Vor Push `python -m pytest -q` und `npm run build --prefix frontend` ausführen. [Browserprüfung](MONITOR.md), [Mac-Paket](INSTALLATION_MACOS.md) und Actions kontrollieren. [Abnahme](ABNAHME.md) und [Dauerlast](LASTTEST.md) separat im Wartungsfenster.

## Offene Fehler

[Grenzen der Integrationen](KNOWN_LIMITATIONS.md) gelten weiter. Keine positiven Betriebsannahmen aus Ping, Prozesslauf oder Quellenauswahl ableiten. Einzelne Bedienfelder für eingeschränkte Rollen bleiben sichtbar, der Server prüft Schreibrechte.

## Ausstehende Tests

[Hardwareabnahme](HARDWARE_VALIDATION.md) einschließlich iPad über TLS mit WLAN-Wechsel, Monitorwechsel, Ruhezustand und Energieversorgung, Gatekeeper, reale Geräte, parallele Showprogramme, Audio-Routing und Generalprobe. Browsergrößen ersetzen keine physische Prüfung.

## Blockierte Funktionen

Developer-ID-Signierung und Apple-Notarisierung benötigen eigene Zugangsdaten. Einzelne Switch-, Funk-, Clock-, grandMA3- und ISO-Angaben benötigen echte Quellen. [Multiview-Auftrag](external-integrations/NDI-Multiview.md). Die Freigabe setzt Abnahme und ausdrückliche Zustimmung voraus.

## Privater Bestand

Die bisherige Installation speichert unter Application Support, getrennt vom ignorierten Verzeichnis data. Der frühere Karneval-Export mit 46 Objekten und neun Zuordnungen enthält Netzdetails und bleibt privat. Bei einem Update Datenordner beibehalten, keinen erneuten Import auslösen. Für Tests Demo und Karneval-Vorlage verwenden.
