# Architekturentscheidungen

| Entscheidung | Begründung und Folge |
|---|---|
| Nur ein Serverprozess pro Bestand | Eine Instanz besitzt die SQLite-Verbindung, Prüfplanung, Sitzungen und passiven Empfänger. Mehrere Worker würden Geräte doppelt abfragen. |
| Freigabe unabhängig von Browser und Phase | Nur aktive reale Produktionen erhalten Netzwerkzugriffe. Neue, migrierte, wiederhergestellte und importierte reale Bestände verlangen eine ausdrückliche Aktivierung. |
| Feste Adapterliste | Auf dem Show-Mac ist nur geprüfter, mitgelieferter Code ladbar. Freie Konfiguration kann keine Python-Module oder Steuerkommandos installieren. |
| Messung getrennt von Soll und Abnahme | Erreichbarkeit, Kommunikation, Betriebs- und Signalzustand bleiben unabhängig. Die Phasenlogik darf eine fehlende Messung nicht durch eine manuelle Sichtbestätigung ersetzen. |
| Lokaler Same-Origin-Betrieb | Keine externen UI-Ressourcen, keine Cloud-Anmeldung. Loopback für die Einrichtung, direkte TLS-Verbindung im LAN, serverseitige Rollen für HTTP und WebSocket. |
| Sicherung und Austausch getrennt | SQLite Backup liefert eine vollständige private Kopie. Ein versioniertes JSON-Dokument enthält nur eine Produktion und remappt Verweise. Zugangsdaten bleiben serverseitig. |
| Swift-Menüleiste und PyInstaller | Native Start- und Lebenszyklussteuerung auf dem Mac, dieselbe React-Oberfläche lokal und auf dem iPad. Signierung und Notarisierung bleiben getrennte, ausdrücklich auszulösende Schritte. |
| Kandidat vor stabiler Freigabe | Automatisierte Tests belegen das Verhalten bei kontrollierten Antworten. Firmware, Topologie, Last, Clock- und Audioverhalten am realen Aufbau benötigen die [Abnahme](HARDWARE_VALIDATION.md). |
