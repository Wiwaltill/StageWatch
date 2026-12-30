# Architekturentscheidungen

## Dynamischer Fernzugriff

Neu aktivierte Freigaben enthalten zusätzlich einen separaten HTTP-Anzeigeport. Nur der vom Listener gesetzte ASGI-Kontext erlaubt diesen Gastzugriff. Die leere Bestandsdatei bleibt auf HTTPS beschränkt. Der Marker display aktiviert die unverschlüsselte Anzeige beim nächsten bewussten Einschalten.

Der native Schalter steuert über remote.enabled einen zweiten HTTPS-Listener im bestehenden Serverprozess. Er nutzt dieselbe FastAPI-App und denselben SQLite- und Scheduler-Lebenszyklus. Eine eigene Verbindungsliste erlaubt das Abschalten ohne lokalen Neustart. Die Gastrolle wird anhand des ASGI-Kontexts zugewiesen. Der Server ignoriert Proxy-Header. Der bisherige lokale und manuell konfigurierte LAN-Zugang bleibt unabhängig. Die lokale CA signiert kurzlebige Serverzertifikate für aktuelle IP-Adressen. QR-Codes enthalten ausschließlich URLs.

| Entscheidung | Begründung und Folge |
|---|---|
| Prüfvorschläge im Editor | Die Modellregeln im Frontend schlagen nur registrierte Adapter vor. Keine Gerätezugriffe durch Texteingaben. Erst Speichern übernimmt die Auswahl, die aktive Produktion und gültige Verbindungsdaten bleiben Voraussetzung für die Überwachung. |
| Indirekte Betriebsprüfung | Sony und Hisense können über Companion bei aktueller, vollständiger Kommunikation und bestätigtem Betrieb grün werden. Die direkte Netzwerkerreichbarkeit bleibt ungeprüft. Dies gilt nur bei alleiniger Prüfung durch einen dieser Adapter. Ping, Prozess und Modulverbindung reichen einzeln nicht aus. |
| Nur ein Serverprozess pro Bestand | Eine Instanz besitzt die SQLite-Verbindung, Prüfplanung, Sitzungen und passiven Empfänger. Mehrere Worker würden Geräte doppelt abfragen. |
| Freigabe unabhängig von Browser und Phase | Nur aktive reale Produktionen erhalten Netzwerkzugriffe. Neue, migrierte, wiederhergestellte und importierte reale Bestände verlangen eine ausdrückliche Aktivierung. |
| Feste Adapterliste | Auf dem Show-Mac ist nur geprüfter, mitgelieferter Code ladbar. Freie Konfiguration kann keine Python-Module oder Steuerkommandos installieren. |
| Messung getrennt von Soll und Abnahme | Erreichbarkeit, Kommunikation, Betriebs- und Signalzustand bleiben unabhängig. Die Phasenlogik darf eine fehlende Messung nicht durch eine manuelle Sichtbestätigung ersetzen. |
| Lokaler Same-Origin-Betrieb | Keine externen UI-Ressourcen, keine Cloud-Anmeldung. Loopback für die Einrichtung, direkte TLS-Verbindung im LAN, serverseitige Rollen für HTTP und WebSocket. |
| Sicherung und Austausch getrennt | SQLite Backup liefert eine vollständige private Kopie. Ein versioniertes JSON-Dokument enthält nur eine Produktion und remappt Verweise. Zugangsdaten bleiben serverseitig. |
| Swift-Fenster und PyInstaller | Native Start- und Lebenszyklussteuerung auf dem Mac, dieselbe React-Oberfläche lokal und auf dem iPad. Signierung und Notarisierung bleiben getrennte, ausdrücklich auszulösende Schritte. |
| Kandidat vor stabiler Freigabe | Automatisierte Tests belegen das Verhalten bei kontrollierten Antworten. Firmware, Topologie, Last, Clock- und Audioverhalten am realen Aufbau benötigen die [Abnahme](HARDWARE_VALIDATION.md). |
| AppKit, SwiftUI und WKWebView | AppKit verwaltet Fokus, Fenster, Menü und Dock. SwiftUI bildet die Mac-Einstellungen ab. Der Webclient teilt Fachansichten, Freigaben und Datenmodell mit iPad und Browser. |
| Unabhängige Ansichten bei gemeinsamer Konfiguration | Die Auswahl des Layouts bleibt auf dem Mac pro Fenster lokal. Die Definitionen und ihre Sperre bleiben produktionsweit revisionsgesichert. |
| Eigener Kanal für den Desktopstatus | Der Server sendet Zustände an den kontrollierenden Prozess. Dadurch funktionieren Status und zentrale Tonplanung auch ohne angemeldetes Fenster und ohne zusätzliche Geräteabfrage. |
| Fokus und Unterbrechungen | Keine automatische Vordergrundaktivierung bei Alarm oder Wiederverbindung. Das Beenden wartet im modalen AppKit-Lauf auf die Rückmeldung des eigenen Serverprozesses. Erst nach 20 Sekunden greift eine Notabschaltung dieses Kindes. |
| Datenkontinuität | Die App behält Bundle-ID, Support-Verzeichnis, launcher.json und Schema 4 bei. Die konfigurierbare Aufbewahrung betrifft verdichtete Hostmessungen im RAM. Vorfallhistorie und Berichte bleiben erhalten. |

## Automatische Netzzuordnung

Die vorhandene Host-Telemetrie liefert die aktiven IPv4-Präfixe ohne zusätzlichen Scan. Die WebSocket-Ansicht nutzt das spezifischste passende Präfix als flüchtige Gruppierung. Die tatsächliche Schnittstelle bestimmt das Betriebssystem je Ziel. Das vermeidet veraltete Bindungen bei DHCP-Wechsel. Gleich adressierte Netze benötigen weiterhin eindeutige Systemrouten. Alte Segmentnamen, VLAN-Daten und Netzreferenzen bleiben für den Austausch erhalten. Die entfernte Seitennummer 19 bleibt reserviert. Serverbindung, TLS und explizite Listener für Signalschnittstellen bleiben eigenständig.

## ATEM direkt überwachen

Ein Ausfall von Companion darf die Bildmischeranzeige nicht unterbrechen. Dafür belegt StageWatch pro aktiver Ziel-IP einen eigenen ATEM-Clientplatz. Das bestehende Adapter-Reconcile beendet die Sitzung bei Wartung, Adresswechsel oder Deaktivierung. Nur die Einrichtung nutzt optional Companion für Namen und IP. Ein Rückfall auf alte Modulvariablen könnte veraltete REC-Werte bestätigen und ist ausgeschlossen. Die Zahl paralleler Clients und die gemeldeten Felder je Firmware sind an der Hardware zu prüfen.
