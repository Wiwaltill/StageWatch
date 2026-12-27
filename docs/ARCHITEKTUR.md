# Architektur und Roadmap

Ausgangslage am 27.12.2026 war ein leeres Projekt mit MIT-Lizenz. Für den FOH-Rechner wählen wir einen einzelnen Uvicorn-Prozess. Er liefert die lokal gebaute React-Oberfläche und die API unter demselben Ursprung aus. Keine Cloud, externen Schriften oder CDN. SQLite speichert Konfiguration und Vorfälle lokal. Ein Prozess besitzt die Prüfschleife, damit Prüfungen und Vorfälle nicht doppelt laufen. Keine weiteren Worker starten.

Die API verwaltet Produktionen und Geräte. Adapter liefern unabhängig voneinander Netz, Kommunikation und Betrieb. Nur positive Werte aller drei Ebenen ergeben Grün. Wartung hat Vorrang, danach Fehler, Warnung und fehlende Messwerte. Abhängigkeiten erklären mögliche Ursachen, ohne Messwerte zu überschreiben. Der Browser erhält vollständige Zustände per WebSocket, sodass nach Wiederverbindung kein Ereignis nachgespielt werden muss. Für größere Installationen später Änderungen einzeln übertragen.

## Meilensteine

- Dezember 2026 – lokaler Kern, Demo, aktive Einzelprüfungen, Protokoll und CI.
- Anfang Januar 2027 – Inventar der Vorlage mit dem Aufbau abgleichen, Herstelleradapter anhand dokumentierter Protokolle mit Testgeräten abnehmen. Produktionsnetz, Zugriffsrechte und Alarmwege klären.
- Mitte Januar – Lasttest mit tatsächlicher Gerätezahl, Ausfallproben, Wiederanlauf, Backup-Restore und iPad-Test im Veranstaltungsnetz.
- Vor der Produktion Ende Januar – Version einfrieren, Generalprobe, Ersatzrechner und manuelle Rückfallebene bereitstellen. Freigabe erst nach Abnahme.
- Danach – signiertes und notarisiertes Apple-Silicon-DMG mit eingebettetem Python, lokalen Webassets und Daten unter Application Support.

## Version 0.2.0

SQLite-Schemaversion 2 erweitert Produktionen um Einstellungen und migriert den bisherigen Adapter sowie die optionale Abhängigkeit in Listen. Die Migration läuft transaktional. IDs und Vorfälle bleiben erhalten. Vorher wird die bestehende Datenbank per SQLite-Backup gesichert. Prüfergebnisse liegen im Arbeitsspeicher. Bei Neustart sind neue Messungen erforderlich.

Die Produktionsvorlage wird nur auf Anforderung in einer Transaktion instanziiert. Geräte referenzieren andere Objekte derselben Produktion über dependencies, switch und source. Alle drei Kantenarten werden gemeinsam auf Zyklen geprüft. Ein übergeordneter Fehler wird als möglicher Grund angezeigt. Bei ausgefallener Ping-Referenz und gleichzeitig fehlender eigener Erreichbarkeit stuft die Oberfläche einen potenziellen Folgefehler als unbekannt ein. Die Einzelmessungen bleiben sichtbar.

Pro Runde teilen sich die Adapter einen HTTP-Client und identische GET-Anfragen. Maximal vier Prüfzugriffe gleichzeitig, höchstens drei Sekunden je Einzelabruf, danach fünf Sekunden Pause zwischen Runden. Viele langsame Ziele können die Rundendauer erhöhen. Nach 30 Sekunden verlieren Messwerte ihre Gültigkeit. Ein fehlender Betriebsnachweis verhindert Grün. Für Streams und Timecode ist zusätzlich ein positiver Signalnachweis erforderlich. Das gilt auch bei funktionierender Softwarequelle. Es gibt keine automatische Multicast-Suche und keine zusätzliche NDI-Decodierung.

POST /api/productions?template=karneval erzeugt die Vorlage. POST /api/settings/{pid} ersetzt Integrations- und Netzkonfiguration einer realen Produktion. POST /api/devices und /api/productions legen Einträge an oder bearbeiten sie mit Query-Parameter id. DELETE mit angehängter ID entfernt Einträge. POST /api/ack/{id} quittiert Vorfälle. /ws?v=2 beginnt mit einem vollständigen Zustand. Anschließend werden geänderte Felder auf oberster Ebene ersetzt. Zwischen Änderungen genügt die Serverzeit. Ohne v=2 bleiben vollständige Nachrichten erhalten. Das Protokoll wächst weiter unbegrenzt.

## Nächste Adapter

Für jede neue Prüfung einen eindeutigen Namen, Voraussetzungen in enabled, einen lesenden Adapter und simulierte Antworttests ergänzen. Ein Ergebnis enthält network, communication, operation, signal, stamp und typabhängige metrics. Nur explizit belegte Zustände setzen. Bei Push-Protokollen einen gemeinsamen lokalen Empfänger mit Ablaufzeit für alle Objekte verwenden. Keine Abfrage darf Steuerfunktionen, Discovery über VLAN-Grenzen oder Datenverkehr mit Sony-Kameras voraussetzen.

| Geplant | Messziel und Voraussetzung |
| --- | --- |
| Netgear M4250 SNMP | Read-only Portstatus, Fehlerzähler und PoE nach MIB-Prüfung |
| Shure QLXD4 TCP | Empfängerstatus, Funkpegel und Batterie nach Protokollprüfung |
| Midas M32R OSC, QLab OSC | Nur bestätigte Statusantworten, ohne Cue- oder Mischbefehle |
| Blackmagic ATEM, Magewell Pro Convert, BirdDog PLAY | Eingang, ausgewählte Quelle und Signal-Lock getrennt auswerten |
| grandMA3 Lua und OSC | Freigegebener lokaler Zustands- und Heartbeat-Export |
| Art-Net- und MIDI-Timecode | Fortschritt, Framerate, Pause und Verlust pro gerouteter Quelle |
| macOS-Agent und NDI-Multiview | Lokale Prozess-, Last- und Senderdaten ohne Videodecodierung |

Vor einer breiteren LAN-Freigabe Anmeldung, Rollen, Transportverschlüsselung, Archivierung und Laufzeitmessungen ergänzen. Siehe [externe Anforderungen](SCHNITTSTELLEN.md) und [Abnahmeliste](ABNAHME.md).

## Version 0.3.0

Schema 3 ergänzt operations für Phasenplan, aktive Phase, Startzeit, Revision, Timecode-Bedarf und Demo-Szenario. transitions speichert Wechsel mit damaligen Namen. runs enthält pro Lauf einen eigenen Snapshot mit Messwerten, Sollregeln, Prüfzeitpunkten, Meldungen und manuellen Ergebnissen. Historische Läufe bleiben bei einer Änderung der Produktion erhalten. Die reguläre WebSocket-Nachricht enthält nur Laufmetadaten. incidents erhält Phase, Unterdrückungsende und Abschlussvermerk. Vor der Migration sichert SQLite die Datenbank.

Die bestehende Prüfschleife beschafft Messwerte. Eine zusätzliche sekündliche Auswertung arbeitet ausschließlich mit lokalen Daten. Sie wertet Alter, Abhängigkeiten und Regeln aus und verwaltet pro Objekt einen ausstehenden Zustandswechsel. Offene Meldungen, Quittierungen und Unterdrückungen liegen in SQLite. Noch nicht abgelaufene Verzögerungen beginnen nach Serverneustart neu. Die technische Diagnose bleibt separat sichtbar. Akustische Ausgabe ist eine lokale Browseroption.

POST /api/ops/{pid} verwendet die Revision für Konfiguration, Szenario, Bedarf, Vorschau, bestätigten Wechsel und Checkstart. Eine veraltete Revision wird abgewiesen. Der Einzelprozess führt den Schreibabschnitt ohne asynchrone Unterbrechung in einer SQLite-Transaktion aus. GET und POST /api/runs/{id} lesen bzw. versionieren einen offenen Lauf. Ein abgeschlossener Lauf kann nicht mehr geändert werden. GET /api/runs/{id}/pdf erstellt das Protokoll außerhalb der Ereignisschleife. POST /api/mute/{id} setzt die Ablaufzeit einer offenen Meldung.

## Weitere Roadmap

Vor der Generalprobe die Mehrbrowser-Bedienung und den Ton auf getrennten Ausgängen testen. Rollen, Sicherungsrotation und Archivierung der wachsenden Prüfprotokolle vor einem breiteren LAN-Einsatz ergänzen. Die native Erfassung von Funk-, Timecode-, Recorder- und NDI-Messwerten bleibt von den jeweiligen bestätigten Schnittstellen abhängig.
