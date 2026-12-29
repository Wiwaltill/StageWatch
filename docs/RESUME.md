# StageWatch fortsetzen · 1.1.0-rc.1

**Entwicklungsbranch** `development/1.1-desktop` ab `development/1.0-rc` bei 0c22b5d. [Originaler Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Desktopauftrag](DESKTOP_DEVELOPMENT_TASK.md) · [Paketprotokoll](IMPLEMENTATION_STATUS.md) · [Bericht 1.0](ABSCHLUSSBERICHT.md).

## Aktueller Entwicklungsstand

- M4250 akzeptiert dieselbe MAC in weiteren VLAN-Netzen, wenn die Management-IP eindeutig zur hinterlegten MAC gehört. Bei weiteren Treffern im Management-Subnetz bleibt der SNMP-Zugang gesperrt. Automatischer IP-Wechsel und Magewell bleiben unverändert.

- Dashboard zeigt standardmäßig die letzte Minute für CPU und Netzwerk. Eigene Mac-Auswahl unter Darstellung. Längere Systemverläufe unverändert.

- Technische M4250-Felder aus der Standardmaske entfernt. Bei Bedarf unter den weiteren Optionen aufklappen. Browser an neun Größen und WKWebView bestanden.

- macOS-Durchsatz aus vollständigen Link-Zählern. Die Zeitachse wächst nach dem Start, echte Ausfälle bleiben als Lücke sichtbar. 199 Tests bestanden.

- Der Netzwerkbaum zeigt Stream Decks unter den zugeordneten Network Docks mit eigenem Companion-Status. Zwei Zuordnungen lesend bestätigt. 198 Tests, Browser in neun Größen und WKWebView bestanden. Physischer Dockwechsel noch offen.

- Grafischer Netzwerkbaum mit getrennten Kabeln für beidseitige LLDP-Portpaare und Geräteästen mit PoE. 198 Tests bestanden. Live-Darstellung bei 390, 820, 1080 und 1440 Pixeln geprüft. Physisches Umstecken weiterhin offen.

- Netzwerk erstellt die Topologie automatisch aus Portdaten, MAC-Zuordnungen und LLDP. Beide parallelen Switch-Verbindungen im lokalen Live-Abgleich bestätigt. 198 Tests und WKWebView bestanden. Physisches Umstecken bleibt offen.

- Die aktive Netzsuche lernt fehlende Geräte-MACs aus aktuellen Prüfungen und eindeutigen lokalen Nachbareinträgen. Bestehende Bindungen bleiben erhalten. 198 Tests und Frontend-Build bestanden. Hardwaretest mit bislang ausgeschalteten Decodern ausstehend.

- SNMPv3 und Magewell verwenden bei hinterlegter MAC ein geräte- und produktionsgebundenes Profil mit passiver Zielprüfung. 197 Tests und Frontend bestanden. Echter DHCP-Wechsel noch offen.

- MAC-Bindungen folgen eindeutigen freien IPs und erkannten Switchports. 194 Tests, Frontend, Browser in neun Größen und WKWebView bestanden. Physischer Portwechsel und DHCP-Wechsel noch offen.

- Topologie nur noch unter Netzwerk. Alte Fenster-ID 16 führt zu Netzwerk.


Nach Änderungen an der Anwendung auf Tills Mac den [lokalen Update-Ablauf](../AGENTS.md#automatisches-lokales-update-auf-tills-mac) automatisch durchführen.

Die im Paketprotokoll unter 1.1 aufgeführten Schritte bauen auf dem vollständigen RC 1.0 mit Schema 4 auf. Keine Zusammenführung, Veröffentlichung oder Freigabe für eine Vorstellung. Der [Desktopbericht](DESKTOP_REPORT.md) enthält Aufnahmen, Ergebnisse, lokale Prüfsummen und die offenen Bereiche. Paketstand 7ac15ab als [Actions-Artefakt](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622/artifacts/18005407574) verfügbar. Dieses Paket liegt vor der Korrektur des Anmeldeformulars. Der [Entwurf PR 2](https://github.com/Wiwaltill/StageWatch/pull/2) bleibt offen.

## Zuletzt abgeschlossene Aufgabe

M4250-MAC-Prüfung bei VLANs korrigiert und installiert. Nach Neustart beide Switches über Ping und SNMPv3 geprüft. Je zwölf Ports und grüne Anzeige per Frontendlogik bestätigt, keine Sichtprüfung im angemeldeten Fenster.

## Aktuell bearbeitete Aufgabe

Lokaler Test abgeschlossen. GitHub-Prüfungen nach Push kontrollieren.

## Konkret nächste Schritte

- Beim nächsten realen Erstkontakt die Zuordnung und nach einem DHCP-Wechsel die weitere Nutzung der Geräteprofile prüfen.

1. AGENTS.md und die oben verlinkten Dokumente lesen, Arbeitsbaum und Verlauf prüfen. Die nächste Aufgabe anhand des Desktopauftrags fortsetzen.
2. Python 3.12 und Node 22 nach README einrichten. Für Versuche immer eine temporäre STAGEWATCH_DB oder das isolierte Paketprüfprogramm verwenden. Tests immer getrennt von der Installation durchführen. Lokale Updates nach AGENTS.md. Abfragen der Veranstaltungstechnik ausschließlich lesend im freigegebenen Umfang. Pro Arbeitspaket getrennt committen, beide Protokolle aktualisieren.
3. Vor Push `python -m pytest -q` und `npm run build --prefix frontend` ausführen. [Browserprüfung](MONITOR.md), [Mac-Paket](INSTALLATION_MACOS.md) und Actions kontrollieren. [Abnahme](ABNAHME.md) und [Dauerlast](LASTTEST.md) separat im Wartungsfenster.

## Offene Fehler

[Grenzen der Integrationen](KNOWN_LIMITATIONS.md) gelten weiter. Keine positiven Betriebsannahmen aus Ping, Prozesslauf oder Quellenauswahl ableiten. Einzelne Bedienfelder für eingeschränkte Rollen bleiben sichtbar, der Server prüft Schreibrechte.

## Ausstehende Tests

[Hardwareabnahme](HARDWARE_VALIDATION.md) einschließlich iPad über TLS mit WLAN-Wechsel, Monitorwechsel, Ruhezustand und Energieversorgung, Gatekeeper, reale Geräte, parallele Showprogramme, Audio-Routing und Generalprobe. Browsergrößen ersetzen keine physische Prüfung.

## Blockierte Funktionen

Developer-ID-Signierung und Apple-Notarisierung benötigen eigene Zugangsdaten. Einzelne Switch-, Funk-, Clock-, grandMA3- und ISO-Angaben benötigen echte Quellen. [Multiview-Auftrag](external-integrations/NDI-Multiview.md). Die Freigabe setzt Abnahme und ausdrückliche Zustimmung voraus.

## Privater Bestand

Die bisherige Installation speichert unter Application Support, getrennt vom ignorierten Verzeichnis data. Der frühere Karneval-Export mit 46 Objekten und neun Zuordnungen enthält Netzdetails und bleibt privat. Bei einem Update Datenordner beibehalten, keinen erneuten Import auslösen. Für Tests Demo und Karneval-Vorlage verwenden.
