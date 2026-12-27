# Architektur und Roadmap

Ausgangslage am 27.12.2026 war ein leeres Projekt mit MIT-Lizenz. Für den FOH-Rechner wählen wir einen einzelnen Uvicorn-Prozess. Er liefert die lokal gebaute React-Oberfläche und die API unter demselben Ursprung aus. Keine Cloud, externen Schriften oder CDN. SQLite speichert Konfiguration und Vorfälle lokal. Ein Prozess besitzt die Prüfschleife, damit Prüfungen und Vorfälle nicht doppelt laufen. Keine weiteren Worker starten.

Die API verwaltet Produktionen und Geräte. Adapter liefern unabhängig voneinander Netz, Kommunikation und Betrieb. Nur positive Werte aller drei Ebenen ergeben Grün. Wartung hat Vorrang, danach Fehler, Warnung und fehlende Messwerte. Abhängigkeiten erklären mögliche Ursachen, ohne Messwerte zu überschreiben. Der Browser erhält vollständige Zustände per WebSocket, sodass nach Wiederverbindung kein Ereignis nachgespielt werden muss. Für größere Installationen später Änderungen einzeln übertragen.

## Meilensteine

- Dezember 2026 – lokaler Kern, Demo, aktive Einzelprüfungen, Protokoll und CI.
- Anfang Januar 2027 – Inventar aufnehmen, Herstelleradapter anhand dokumentierter Protokolle mit Testgeräten abnehmen. Produktionsnetz, Zugriffsrechte und Alarmwege klären.
- Mitte Januar – Lasttest mit tatsächlicher Gerätezahl, Ausfallproben, Wiederanlauf, Backup-Restore und iPad-Test im Veranstaltungsnetz.
- Vor der Produktion Ende Januar – Version einfrieren, Generalprobe, Ersatzrechner und manuelle Rückfallebene bereitstellen. Freigabe erst nach Abnahme.
- Danach – signiertes und notarisiertes Apple-Silicon-DMG mit eingebettetem Python, lokalen Webassets und Daten unter Application Support.

## Betrieb des ersten Standes

Die Prüfschleife wartet nach jeder Runde fünf Sekunden. Bis zu 32 Prüfungen laufen parallel mit je drei Sekunden Zeitlimit. Konfigurationsänderungen verwerfen noch ausstehende Resultate der alten Runde. SQLite hält Geräte als validierte JSON-Konfigurationen und Vorfälle als separate Zeilen mit Unix-Zeitstempeln. Live-Messwerte liegen im Speicher und werden nach Neustart neu erhoben.

POST /api/productions und /api/devices legen Einträge an, mit Query-Parameter id ändern sie diese. DELETE auf dem jeweiligen Pfad mit angehängter ID entfernt Einträge. POST /api/ack/{id} quittiert einen Vorfall. /ws liefert sekündlich alle Produktionen, Geräte, Vorfälle, Adapter und die Serverzeit. Das Protokoll wächst derzeit unbegrenzt. Vor längeren Einsätzen Archivierung, seitenweises Laden und Überwachung der Prüfschleife ergänzen.
