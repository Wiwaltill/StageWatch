# StageWatch

Lokales Monitoring für die technische Veranstaltungsleitung. Version 0.1.0 ist ein erster testbarer Stand für die Vorbereitung der Januar-Produktion 2027.

## Einrichtung

Für eine neue Installation empfehlen wir Python 3.12 und Node 22 ab 22.12 mit npm. Auf Apple Silicon nativ installieren. Einmalig mit Internetzugang im Projektverzeichnis ausführen.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
```

## Offline starten

```sh
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8765
```

[Dashboard öffnen](http://127.0.0.1:8765). Mit Ctrl+C beenden. Im Betrieb werden weder Node noch externe Webdienste benötigt. Für ein iPad im isolierten Techniknetz beim Start 127.0.0.1 durch die LAN-Adresse des Macs ersetzen und diese auch im Browser verwenden. Ein einzelner Worker ist erforderlich.

**Zugriff** – Version 0.1 hat weder Anmeldung noch TLS. Alle erreichbaren Clients können lesen, konfigurieren, quittieren und löschen. Nur in einem vertrauenswürdigen, abgeschotteten Netz betreiben. Keine Portweiterleitung ins Internet.

## Bedienung

1. Beim ersten Start erscheint „Winter Open Air 2027“ mit 16 simulierten Geräten. Die Demo erzeugt keine Netzwerkprüfungen. Statuskarten filtern die Tabelle. Ein zweiter Klick hebt den Filter auf.
2. Unter „Produktionen“ eine reale Produktion anlegen. Unter „Geräte“ Name, Gewerk, Standort, IPv4-Adresse und Prüfung einstellen. TCP benötigt einen Port. Nur eigene, freigegebene Ziele eintragen. Alle Produktionen werden gleichzeitig geprüft. Die Auswahl im Browser steuert die Anzeige.
3. Eine Gerätezeile öffnet die Bearbeitung. Pro Gerät ist eine direkte Abhängigkeit innerhalb derselben Produktion möglich. Ihr Zustand erscheint unter dem Gerätenamen. Wartung pausiert die Prüfung und beendet laufende Meldungen.
4. Über das Häkchen quittieren. Die Störung bleibt bis zum Zustandswechsel aktiv. Die Einstellung „Dashboard-Meldungen“ bestimmt, ob Warnungen und Fehler, nur Fehler oder keine Meldungen angezeigt werden. Das Protokoll erfasst alle Warnungen und Fehler. Die Dauer läuft vom ersten Befund bis zum nächsten abweichenden Befund, zur Umkonfiguration des Prüfzieles oder zur Entfernung. Überwachungslücken während Serverstillstand können darin enthalten sein.
5. Über die Schaltfläche rechts oben Vollbild aktivieren, sofern der Browser es unterstützt. Bei Verbindungsverlust bleibt der letzte Stand mit Warnhinweis sichtbar. „Verbunden“ bezeichnet die WebSocket-Verbindung zum Server.

| Farbe | Bedeutung |
| --- | --- |
| Grün | Netz, Kommunikation und Betrieb positiv bestätigt |
| Gelb | Warnung |
| Rot | Fehler oder unerreichbar |
| Grau | Unvollständige Messung |
| Blau | Wartung |

Ping bestätigt nur Netzwerkerreichbarkeit. TCP bestätigt maximal den Verbindungsaufbau zum Port. Der Betrieb bleibt bei beiden unbekannt. Blockierte ICMP-Pakete können einen Ping-Fehler verursachen.

## Daten und Entwicklung

SQLite liegt in `data/stagewatch.sqlite`. Alternativer Pfad über `STAGEWATCH_DB`. Für Sicherung oder Wiederherstellung den Server stoppen und die Datei kopieren bzw. aus der Sicherung ersetzen. Löschen einer leeren Produktion entfernt auch ihr Protokoll.

Backend mit `.venv/bin/python -m pytest -q` testen. Nach Frontend-Änderungen in `frontend` erneut `npm run build` ausführen und die Seite neu laden. FastAPI dokumentiert die HTTP-Endpunkte unter [/docs](http://127.0.0.1:8765/docs).

[Architektur und Roadmap](docs/ARCHITEKTUR.md) · [Entwicklungshinweise](AGENTS.md) · [Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)
