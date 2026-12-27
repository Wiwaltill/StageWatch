# Last- und Dauertest

`python -m bench.load` startet nacheinander einen echten Uvicorn-Prozess pro Größe auf einem freien Port von 127.0.0.1. Die Datenbank liegt in einem neuen temporären Verzeichnis pro Lauf. Der Test erzeugt eine Demo-Produktion mit simulierten Geräten ohne Zieladressen und meldet die Clients mit einem zufällig erzeugten Testkonto an. Die Sitzung wird für mehrstündige Tests erneuert. Es werden keine Produktionsdaten eingelesen oder verändert.

Der Demo-Transport im Testprozess wartet je Prüfung 2 ms. Jedes zehnte Gerät meldet bei seiner zweiten und danach jeder dritten Prüfung nach 35 ms einen Netzwerkausfall. Die nächste Prüfung meldet Erholung. Scheduler, Alarme, Datenbank, HTTP, WebSocket, Authentifizierung und optionale Browserdarstellung verwenden die Implementierung des Projekts. Am halben Messzeitpunkt verbindet sich ein Client erneut. Ein ausgefallener Server, ein JavaScript-Fehler, fehlende Erstansichten, mehr als 12 Sekunden ohne Nachricht, mehr als 30 Sekunden ohne Geräteansicht oder fehlende Wiederverbindung lassen den Lauf scheitern.

### Lokale Ausführung

Im Projektverzeichnis mit aktivierter Python-Umgebung aus der README und den Projektabhängigkeiten ausführen. Für einen reinen Protokolltest mit drei Verbindungen reichen die normalen Python-Abhängigkeiten.

```sh
python -m bench.load --seconds 30 --clients 3
python -m bench.load --sizes 250 --seconds 43200 --clients 3
```

Der zweite Aufruf startet einen zwölfstündigen Lauf. Für einen Test mit echten Browserfenstern im Hintergrund das Frontend zuerst bauen. Playwright ist eine optionale Entwicklungsabhängigkeit, für das Mac-Paket entbehrlich. Bei installiertem Chrome auf macOS funktioniert folgender Aufruf.

```sh
npm run build --prefix frontend
python -m pip install playwright==1.56.0
python -m bench.load --chrome "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --seconds 24 --clients 3
```

Alternativ mit Playwright-Chromium nach `python -m playwright install chromium` den Schalter `--browser` verwenden. Jeder Browserclient nutzt einen eigenen flüchtigen Kontext mit 1440 × 960 Pixeln. Das Testprogramm gibt pro Größe eine JSON-Zeile aus. `--sizes 500 --seconds 43200` startet die zwölfstündige Stressvariante. Für Langzeittests den Test-Mac mit Netzteil betreiben und den automatischen Ruhezustand während der Messung vermeiden.

### Auswertung

- CPU und RSS erfassen nur den Serverprozess. 100 % CPU entsprechen einem voll belegten logischen Kern. `fd_delta` zählt den Unterschied offener Dateideskriptoren. `db_delta_kib` erfasst die Hauptdatei ab Einrichtung des Testkontos.
- `http_p95_ms` misst den Abruf der Sitzung. `animation_frame_p95_ms` ist die Zeit bis zur Antwort aller Browser nach Anforderung des nächsten Animationsframes über Playwright. Die P95-Werte entsprechen dem 95. Perzentil der jeweiligen Messungen.
- `ws_kib_s` zählt dekodierte JSON-Nutzdaten aller Clients einschließlich Erstansicht und erneuter Verbindung pro Messsekunde. Die tatsächliche Netzlast kann durch Kompression abweichen. `ws_gap_max_s` erfasst das größte Intervall zwischen empfangenen Nachrichten. `ws_age_p95_ms` enthält die Rundung des Serverzeitstempels auf ganze Sekunden und ist nur ein grober Altersindikator.
- `reconnect_ms` erfasst die Zeit bis zum erneuten Empfang der Geräteansicht durch den neu geladenen Client. Ein Seitenneuladen deckt keinen echten WLAN-Ausfall am iPad ab. Die Prüfung kontrolliert die Erreichbarkeit der Oberfläche, aber keine Bedienhandlungen am realen FOH.

### Erste Messung während der Entwicklung am 27. Dezember 2026

Auf dem Haupt-Mac mit M3 Max, macOS 15.7.7, Python 3.12.12 und drei gleichzeitigen Chrome-Kontexten 158.0.8127.110 wurden vier Größen je 24 Sekunden gemessen, insgesamt 96 Sekunden reine Messzeit. Die Werte stammen aus einem Zwischenstand vor dem abschließenden Umbau der Prüfplanung. Während dieses Laufs wurde parallel entwickelt. Die Stichproben dienen als Orientierung.

| Objekte | CPU Ø / Spitze | RSS Start / Spitze in MiB | HTTP P95 in ms | Browser P95 in ms | WS KiB/s | Längste Nachrichtenpause in s | Prüfungen / simulierte Ausfälle |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 2,50 / 10,10 % | 62,25 / 70,23 | 3,29 | 21,08 | 62,28 | 1,02 | 250 / 10 |
| 100 | 3,00 / 11,40 % | 65,98 / 75,83 | 5,33 | 20,20 | 121,70 | 1,03 | 500 / 20 |
| 250 | 4,80 / 15,50 % | 72,58 / 91,91 | 3,25 | 19,20 | 329,59 | 1,06 | 1250 / 50 |
| 500 | 8,40 / 27,80 % | 84,53 / 119,86 | 88,47 | 33,51 | 656,07 | 1,14 | 2500 / 100 |

Je Lauf maximal vier gleichzeitige Demo-Prüfungen. Alle drei Browser erhielten Daten, das erneute Laden funktionierte, keine gemeldeten JavaScript-Fehler. Die Größe der SQLite-Hauptdatei blieb in jedem 24-Sekunden-Fenster gleich. Die Zahl der offenen Dateideskriptoren sank jeweils um sechs. Der höhere RSS am Ende und die kurze Dauer erlauben keine Aussage über langfristige Speicherstabilität. Ein separater zehnsekündiger WebSocket-Lauf mit drei Clients und 50 Geräten verlief ebenfalls erfolgreich. Ein zwölfstündiger Lauf und die Generalprobe mit echten Steueranwendungen stehen aus.

### Messung mit neuer Prüfplanung und Dashboard am 27. Dezember 2026

Nach dem Scheduler-Umbau wurde derselbe Test mit dem aktualisierten Frontend und drei Chrome-Kontexten pro Größe wiederholt. Pro Gerätezahl wurden 50 Sekunden nach der ersten vollständig geladenen Ansicht gemessen. Die Messzeit betrug damit insgesamt 200 Sekunden. Die Anzahl der Prüfungen enthält den Anlauf des Servers. Der Browser lädt eine Ansicht zur Hälfte der Laufzeit neu.

| Objekte | CPU Ø / Spitze | RSS Start / Spitze in MiB | Δ DB KiB | Δ Deskriptoren | Parallel maximal | Prüfungen / Ausfälle |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 2,27 / 8,60 % | 63,17 / 77,06 | 0,00 | -5 | 8 | 540 / 15 |
| 100 | 2,90 / 9,10 % | 63,52 / 80,02 | 0,00 | -5 | 8 | 1059 / 32 |
| 250 | 4,68 / 13,00 % | 65,56 / 100,72 | 8,00 | -5 | 8 | 2500 / 75 |
| 500 | 7,62 / 22,20 % | 77,52 / 140,64 | 12,00 | -5 | 8 | 5000 / 150 |

| Objekte | HTTP P95 ms | Browser P95 ms | WS-Nachrichten | WS KiB/s | Pause max. s | Alter P95 ms | Neuaufbau ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 8,36 | 23,29 | 151 | 93,01 | 1,03 | 268,46 | 26,02 |
| 100 | 6,58 | 19,78 | 151 | 214,44 | 1,06 | 572,83 | 45,11 |
| 250 | 7,83 | 23,94 | 150 | 629,03 | 1,07 | 943,01 | 65,79 |
| 500 | 21,52 | 27,01 | 149 | 1295,62 | 1,14 | 941,87 | 85,95 |

Alle vier Größen erreichten die erwarteten Geräteanzahlen auf allen drei Clients. Der neu geladene Browser erhielt wieder Gerätedaten. Es wurden keine unbehandelten JavaScript-Fehler gemeldet. Die Ergebnisse beziehen sich auf die Demo-Transporte und lokale Browser. Für Funk-, SNMP-, Video- und Timecode-Protokolle mit unterschiedlichen Antwortzeiten, geteiltes WLAN und Langzeitstabilität sind gesonderte Versuche erforderlich. Messdauer und Zeitabstände der Geräteaktualisierungen unterscheiden sich vom ersten Durchlauf. Das schränkt direkte Vergleiche der Einzelwerte ein.

## Desktopentwicklung 1.1.0-rc.1

Lokaler Browserlasttest mit dem neuen Standarddashboard und temporärem Server. Jeweils drei Chrome-Kontexte (158.0.8127.110), 30 Sekunden nach dem Erstaufbau, insgesamt 120 Sekunden Messzeit. Die Probe im Entwicklungsverlauf lief zeitweise parallel zu Paketarbeiten. Alle Lastwerte betreffen den Testserver bzw. die angegebenen Browser, keine echten Geräte. Die absichtlich simulierten Ausfälle sind Teil des Szenarios.

| Objekte | CPU Ø / Spitze | RSS Start / Spitze in MiB | Prüfungen / simulierte Ausfälle | HTTP P95 ms | Browser P95 ms | WS-Pause max. s | Neuaufbau ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 2,33 / 9,60 % | 62,61 / 70,95 | 326 / 10 | 3,10 | 18,91 | 1,04 | 23,38 |
| 100 | 2,61 / 9,00 % | 63,66 / 75,44 | 683 / 20 | 3,91 | 20,29 | 1,02 | 26,20 |
| 250 | 3,94 / 13,30 % | 70,67 / 91,36 | 1554 / 50 | 7,00 | 21,21 | 1,05 | 36,24 |
| 500 | 7,45 / 25,40 % | 79,17 / 133,62 | 3000 / 100 | 10,94 | 38,81 | 1,10 | 128,09 |

Alle Clients erreichten den vollständigen Gerätestand. Pro Szenario waren maximal acht Prüfungen parallel aktiv. Keine gemeldeten JavaScript-Fehler. Die Datenbank wuchs bei 500 Objekten um 8 KiB, sonst blieb die Größe unverändert. Die Speicherwerte am Ende entsprechen in allen vier kurzen Läufen dem Maximum. Eine Beurteilung über mehrere Stunden im Veranstaltungsbetrieb steht aus.

Im anschließenden Kontrolllauf mit dem Paket-Frontend von 7ac15ab, drei Chrome-Fenstern und 250 Objekten wurden weitere 120 Sekunden gemessen. 6000 Prüfungen, darunter 200 simulierte Ausfälle, maximal acht parallel. Server-CPU im Mittel 4,97 %, Spitze 14,2 %. RSS 66,08 MiB am Anfang, 112,17 MiB maximal und 110,00 MiB am Ende. HTTP P95 6,94 ms, Browser P95 24,40 ms, längste WebSocket-Pause 1,11 s. Neuaufbau nach 39,93 ms, keine JavaScript-Fehler. Zusammen mit den vier kurzen Läufen ergeben sich 240 Sekunden Netto-Messzeit.
