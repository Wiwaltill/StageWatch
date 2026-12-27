# StageWatch

Lokales Monitoring für die technische Veranstaltungsleitung. Version 0.3.0 ergänzt produktionsbezogene Betriebsphasen, Sollzustände und Systemchecks.

[Benutzeranleitung für den Showbetrieb](docs/BENUTZERANLEITUNG.md)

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

**Zugriff** – Version 0.3 hat weder Anmeldung noch TLS. Alle erreichbaren Clients können lesen, konfigurieren, quittieren und löschen. Nur in einem vertrauenswürdigen, abgeschotteten Netz betreiben. Keine Portweiterleitung ins Internet.

## Karneval 2027

Unter **Produktionen → Neue Produktion → Vorlage** die Vorlage „Karneval 2027“ auswählen, Namen prüfen, speichern und öffnen. Sie enthält 46 Objekte in acht Gruppen. Die Demo bleibt unabhängig. Für einen zweiten Aufbau einen eigenen Namen vergeben. Die Nummerierung der drei Network Docks folgt der Reihenfolge der drei entfernten Decks und kann in den Abhängigkeiten angepasst werden.

1. Unter **Netze & Schnittstellen** die reale IPv4-Adresse und den HTTP-Port von Companion sowie den lokalen Show-Timer-Port eintragen. Leere Felder deaktivieren die jeweilige Abfrage. Die Vorlage enthält keine IP-Adressen.
2. Netzwerke mit VLAN-ID, Interface-Bezeichnung, optionaler lokaler Quell-IPv4 und Routing-Vermerk erfassen. Die Quelladresse bindet Ping und TCP. Das Betriebssystem verwaltet die Routen. Es werden keine VLANs auf dem Mac angelegt. Eine bekannte, per Ping überwachte Gegenstelle im Zielnetz kann als Netzreferenz dienen. Fällt sie zusammen mit einem Ziel aus, zeigt StageWatch den Verdacht auf einen Netzfehler. Eine einzelne Referenz liefert keinen sicheren Nachweis für den Ausfall eines ganzen VLANs.
3. In der Gerätezeile Prüfungen, Adressen, Switch, Port und Abhängigkeiten zuordnen. Für jeden der fünf Decoder unter **Signalquelle** einen der drei NDI-Streams wählen. Mehrere Decoder dürfen dieselbe Quelle nutzen. Diese Zuordnung beschreibt die Planung. Das Signal bleibt bis zu einer Messung unbekannt.
4. Bei Sony und Hisense das exakte Companion-Instanzlabel eintragen. Standardvariablen sind hinterlegt. Abweichende Namen zeilenweise als `Schlüssel=Variable` eintragen. Für Hisense den erwarteten Eingang als Quellname oder ID angeben. Für generische Module „Modul“ auswählen. Nur bei einer tatsächlich vorhandenen booleschen Signalvariable kann `signal=Variablenname` deren true/false als Signalbefund auswerten.
5. Die Show-Timer-Zeile aufklappen und unter den Prüfergebnissen die registrierten Clients ansehen. Je Client die stabile ID im Feld „Instanzlabel / Surface-ID / Client-ID“ hinterlegen. Die vier Zuordnungen erfolgen manuell.
6. Für Stream Decks die Surface-ID eintragen. Am Server die Umgebungsvariablen `STAGEWATCH_COMPANION_ORIGIN` mit dem exakten Ursprung nach dem Muster `http://<IPv4>:<Port>` ohne abschließenden Schrägstrich und `STAGEWATCH_SURFACE_TOKEN` mit einem Companion-Lesetoken setzen. Server neu starten. Token weder im Browser noch im Repository speichern. HTTP möglichst ausschließlich lokal nutzen.

**Update von 0.1 oder 0.2** – Server stoppen, Python-Abhängigkeiten inklusive ReportLab aktualisieren, Frontend neu bauen und alle Browsertabs nach dem Start neu laden. Vor der Migration entsteht eine SQLite-Kopie mit Suffix `.before-v03-…`. Eine Rückkehr zur vorherigen Version erfordert deren Software und die Sicherung. Spätere Änderungen zuvor separat sichern.

[API-Nachweise und externe Anforderungen](docs/SCHNITTSTELLEN.md) · [Hardware-Abnahme](docs/ABNAHME.md)

## Bedienung

1. Beim ersten Start erscheint „Winter Open Air 2027“ mit 16 simulierten Geräten. Die Demo erzeugt keine Netzwerkprüfungen. Statuskarten filtern die Tabelle. Ein zweiter Klick hebt den Filter auf.
2. Unter „Produktionen“ eine reale Produktion anlegen. Unter „Geräte“ Name, Gewerk, Standort, IPv4-Adresse und Prüfung einstellen. TCP benötigt einen Port. Nur eigene, freigegebene Ziele eintragen. Alle Produktionen werden gleichzeitig geprüft. Die Auswahl im Browser steuert die Anzeige.
3. Eine Gerätezeile öffnet die Bearbeitung. Mehrere Abhängigkeiten, Switch und Signalquelle sind pro Objekt möglich. Ihr Zustand erscheint unter dem Gerätenamen. Wartung pausiert die Prüfung und beendet laufende Meldungen.
4. Über das Häkchen quittieren. Die Störung bleibt bis zum Zustandswechsel aktiv. Die Einstellung „Dashboard-Meldungen“ bestimmt, ob Warnungen und Fehler, nur Fehler oder keine Meldungen angezeigt werden. Das Protokoll erfasst alle Warnungen und Fehler. Die Dauer läuft vom ersten Befund bis zum nächsten abweichenden Befund, zur Umkonfiguration des Prüfzieles oder zur Entfernung. Überwachungslücken während Serverstillstand können darin enthalten sein.
5. Über die Schaltfläche rechts oben Vollbild aktivieren, sofern der Browser es unterstützt. Bei Verbindungsverlust bleibt der letzte Stand mit Warnhinweis sichtbar. „Verbunden“ bezeichnet die WebSocket-Verbindung zum Server.

| Farbe | Bedeutung |
| --- | --- |
| Grün | Netz, Kommunikation und Betrieb positiv bestätigt |
| Gelb | Warnung |
| Rot | Fehler oder unerreichbar |
| Grau | Unbekannt oder nicht konfiguriert |
| Gelb mit Uhr | Veraltete Messwerte nach 30 Sekunden oder ungültiger Quellzeit |
| Blau | Wartung |

Ping bestätigt nur Netzwerkerreichbarkeit. TCP bestätigt maximal den Verbindungsaufbau zum Port. Der Betrieb bleibt bei beiden unbekannt. Blockierte ICMP-Pakete können einen Ping-Fehler verursachen.

## Daten und Entwicklung

SQLite liegt in `data/stagewatch.sqlite`. Alternativer Pfad über `STAGEWATCH_DB`. Für Sicherung oder Wiederherstellung den Server stoppen und die Datei kopieren bzw. aus der Sicherung ersetzen. Löschen einer leeren Produktion entfernt auch ihr Protokoll.

Backend mit `.venv/bin/python -m pytest -q` testen. Nach Frontend-Änderungen in `frontend` erneut `npm run build` ausführen und die Seite neu laden. FastAPI dokumentiert die HTTP-Endpunkte unter [/docs](http://127.0.0.1:8765/docs).

[Architektur und Roadmap](docs/ARCHITEKTUR.md) · [Entwicklungshinweise](AGENTS.md) · [Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)
