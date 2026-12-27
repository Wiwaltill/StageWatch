# Fehlerszenarien · 0.14.0

Die Tests arbeiten mit temporären Datenbanken, kontrollierten Transporten und synthetischen Antworten. Sie erfordern keine Veranstaltungshardware und ändern keine Produktivdaten. Für die automatisierten Szenarien aus dem Projektverzeichnis ausführen.

```sh
.venv/bin/python -m pytest -q tests/test_resilience.py
.venv/bin/python -m pytest -q
```

Der [Last- und Dauertest](LASTTEST.md) verwendet zusätzlich echte lokale Serverprozesse mit separaten Datenbanken. Messdauer und Messgrenzen stehen im zugehörigen Protokoll. Für bestehende Hardware gelten die [Abnahmetabelle](HARDWARE_VALIDATION.md) und der [erste Praxistest](FIRST_REAL_WORLD_TEST.md).

## Fehlerbild und automatisierter Nachweis

Die Dateinamen beziehen sich auf das Verzeichnis [tests](../tests/). Die automatisierte Prüfung deckt das jeweils beschriebene Verhalten ab. Kabel, WLAN, Apple-Geräte und Herstellerfirmware müssen gesondert geprüft werden.

| Situation | Test und geprüfte Reaktion |
|---|---|
| Einzelnes Gerät fällt aus | `test_resilience.py` simuliert den Ausfall eines überwachten Ziels. Die Störung erscheint und endet beim Zielwechsel. Weitere Ziele bleiben unabhängig messbar. |
| Switch mit abhängigen Geräten fällt aus | `test_resilience.py` und `test_operations.py` prüfen die Demo-Szene. Der Core-Switch hat einen Fehler und drei Geräte zeigen Folgefehler. |
| Mehrere Geräte antworten gleichzeitig nicht | `test_resilience.py` simuliert zwölf Geräte mit derselben ausgefallenen Netzreferenz und einen unabhängigen Fehler im zweiten Netz. Die Zuordnung wird nach Rückkehr der Referenz aufgehoben. |
| Haupt-Mac verliert den Netzwerkzugriff | `test_resilience.py` simuliert Verbindungsfehler der gemeinsamen Companion-API für 16 gleichzeitige Abrufe. Jeder Durchlauf nutzt eine gemeinsame Anfrage. Ungültiges JSON nach Wiederkehr bleibt als Fehler sichtbar. Die nächste gültige Antwort wird verarbeitet. |
| WebSocket bleibt offen, Prüfdaten stehen | `test_diagnostics.py::test_watchdog_and_redaction` lässt den Zeitstempel der Prüfschleife ablaufen. Gesundheitsabfrage und fortlaufender WebSocket melden den Ausfall. Das Diagnose-ZIP wird auf vertrauliche Testdaten geprüft. |
| Datenbank kurzzeitig gesperrt | `test_diagnostics.py::test_database_busy_recovers` sperrt die temporäre SQLite-Datenbank über eine zweite Verbindung exklusiv. Die Gesundheitsabfrage meldet den Ausfall und bestätigt den Datenbankzugriff nach dem Freigeben. |
| Serverneustart | `test_operations.py` startet die Anwendung mit derselben temporären Datenbank erneut und prüft Phase und Übergänge. |
| Client trennt sich, WLAN oder Standby | `test_resilience.py` trennt den ersten WebSocket während eines Fehlers. Nach Quittierung und mehreren Phasenwechseln liefert ein neuer Socket wieder den vollständigen Zustand einschließlich Historie. Der Lasttest misst zusätzlich die Wiederverbindung. |
| Kameraaufnahme stoppt | `test_resilience.py` prüft die REC-Anforderung in der Show bei Wechsel zwischen laufender und gestoppter Aufnahme. `test_recording.py` prüft unvollständige und veraltete Daten. |
| ATEM meldet keine SSD mehr | `test_recording.py` prüft das Verschwinden des vorher gemeldeten Volumes und explizite Medienfehler. |
| Stillstand, Titelwechsel, fehlerhafter oder alter Timecode | `test_show.py` und `test_resilience.py` prüfen dieselben Frames über längere Zeit, aktivierten und deaktivierten Bedarf, Sprung in den 10-h-Bereich, Rücksprung, Datenlücke, ungültige Minuten und fehlende Vergleichbarkeit. Ein ungültiges Paket aktualisiert den Empfangszeitpunkt nicht. |
| NDI-Quelle verschwindet, Decoder erreichbar ohne Signal | `test_video.py` und `test_resilience.py` trennen den fortlaufenden Senderzähler von der leeren Quellenliste sowie die erfolgreiche Kommunikation des Decoders vom fehlenden Eingangssignal. |
| Handsender fehlt, Batterie kritisch | `test_audio.py` und `test_resilience.py` prüfen sechs simulierte Gegenstellen, einen nicht erkannten Sender, Wiederverbindung sowie Mindestbalken und optionale Reserve. Ein nicht erkannter Sender beweist weder einen Empfängerausfall noch eine leere Batterie. |
| CPU-Überlast und voller Datenträger | `test_system_metrics.py` und `test_resilience.py` prüfen Verzögerung, Hysterese, zwei unabhängige Störungen und Erholung anhand eingespeister Werte. Keine echte Datenträgerfüllung. |
| Ungültige Antworten und wiederholte Exceptions | `test_resilience.py` injiziert drei aufeinanderfolgende Adapterfehler und anschließend eine erfolgreiche Messung. Unabhängige Messungen laufen weiter. `test_show.py` und `test_audio.py` verwerfen ungültige Protokolldaten. |
| Langsame API und Wiederholungsabstand | `test_scheduler.py` prüft die getrennte Fertigstellung schneller und langsamer Prüfungen sowie die Erholung nach ausgefallenen Abfragen. |
| Änderung im laufenden Betrieb | `test_resilience.py` ändert die Zieladresse im aktiven Zustand. Der alte Wert verschwindet mitsamt der offenen Zuordnung. Nach erneutem Fehler und Pausieren sind keine offenen Störungen für das Gerät übrig. |
| Gleichzeitige Quittierung | `test_resilience.py` startet zwei authentifizierte Operator-Sitzungen über eine gemeinsame Startbarriere. Genau eine Quittierung wird gespeichert. Eine anschließende Sammelquittierung alter IDs erfasst keine weiteren Vorfälle. |
| Phasenwechsel während einer Störung, mehrfacher Wechsel Show und Pause | `test_resilience.py` prüft Abschlussgrund, Erhalt der Quittierung und Zurückweisung einer veralteten Revision. Der erneute WebSocket-Abruf bestätigt den abschließenden Stand ohne doppelte offene Einträge. |

## Für die Generalprobe offen

Auf einem getrennten Testsystem mit freigegebenen Zielen zuerst den fehlerfreien Referenzstand dokumentieren. Jede Störung einzeln auslösen, Zeitpunkt und Browserreaktion protokollieren und den Ausgangszustand wiederherstellen. Keine Produktionsleitung trennen. Für die Netzprobe ausschließlich einen isolierten Testanschluss verwenden. Auf einem zweiten Mac mit dauerhaft geöffneter Ansicht sowie auf dem iPad kontrollieren, ob Verlust des Servers oder eine stehende Prüfschleife sichtbar wird. iPad sperren, den WLAN-Zugang wechseln, anschließend entsperren. Nach Wiederverbindung müssen Geräte, Phase, offene Störungen und Quittierungen dem Server entsprechen. Die physische Netzwerk- und Standby-Prüfung sowie tatsächliche Geräteausfälle sind offen.
