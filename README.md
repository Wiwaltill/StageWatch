# StageWatch

**iPad und Gastzugriff** · [Fernzugriff einrichten](docs/INSTALLATION_MACOS.md#fernzugriff-auf-allen-schnittstellen). QR-Anzeige ohne Zertifikat über unverschlüsseltes HTTP, Bearbeitung über HTTPS. Standardmäßig ausgeschaltet. Auf allen erreichbaren Netzen sind nach Freigabe die Daten der Anzeigerolle ohne Passwort lesbar.

Lokales, deutschsprachiges Monitoring für die technische Veranstaltungsleitung auf Apple Silicon. **Entwicklungskandidat 1.1.0-rc.1** für die Hardwareabnahme. Keine Freigabe für den Showbetrieb und kein öffentliches Release.

**Mac-App installieren** · Im [macOS-Workflow](https://github.com/Wiwaltill/StageWatch/actions/workflows/macos.yml) den letzten erfolgreichen Build von `main` auswählen und das Artefakt StageWatch-macOS-arm64 herunterladen. DMG oder ZIP enthalten die App für Apple Silicon ab macOS 13 einschließlich des lokalen Servers. Die [Installations- und Updateanleitung](docs/INSTALLATION_MACOS.md) beschreibt Signatur, Prüfsummen und den Erhalt vorhandener Produktionen.

Auf persönlichen Geräten hält „Angemeldet bleiben“ die Sitzung bis zu 30 Tage über Neustarts hinweg offen. Auf gemeinsam genutzten FOH-Rechnern die Option ausgeschaltet lassen und nach dem Einsatz abmelden. [Zugriff und Rollen](docs/ZUGRIFF.md)

Beim Start erscheint ein eigenes Fenster. ⌘N öffnet eine weitere Ansicht, ⌘W schließt sie, ⌘, zeigt die Einstellungen und ⌘Q beendet auch den Server. Standardmäßig bleibt das Monitoring beim Schließen des letzten Fensters aktiv. Der autorisierte Browserzugriff auf dem iPad funktioniert weiterhin mit demselben Server.

[Desktopbericht und Testaufnahmen](docs/DESKTOP_REPORT.md) · [Desktopauftrag](docs/DESKTOP_DEVELOPMENT_TASK.md) · [Entwurf PR 2](https://github.com/Wiwaltill/StageWatch/pull/2)

| Einstieg | Inhalt |
|---|---|
| [Installation auf macOS](docs/INSTALLATION_MACOS.md) · [Schnellstart](docs/SCHNELLSTART.md) | Testpaket, Ersteinrichtung ohne Standardkennwort, Demo |
| [Handbuch](docs/BENUTZERANLEITUNG.md) · [Alarme](docs/ALARME.md) | Betriebsphasen, Sollzustände, Checklisten, Alarmierung und Quittierung |
| [Dashboard](docs/WIDGETS.md) · [Monitor](docs/MONITOR.md) | Eigene Layouts, permanente Anzeige und Browserprüfung |
| [Konten und iPad](docs/ZUGRIFF.md) · [Diagnose](docs/DIAGNOSE.md) | Rollen, TLS, Selbstüberwachung, ZIP |
| [Sichern und Wiederherstellen](docs/SICHERUNG.md) · [Produktionstransfer](docs/TRANSFER.md) | Private Datenbankkopien und Austausch von Vorlagen |
| [Erster Hardwaretest](docs/FIRST_REAL_WORLD_TEST.md) · [Gerätematrix](docs/HARDWARE_VALIDATION.md) | Prüfschritte, Voraussetzungen, Grenzen und Protokoll |
| [Bericht zu 1.0](docs/ABSCHLUSSBERICHT.md) · [Projekt übernehmen](docs/RESUME.md) · [Masterauftrag](docs/MASTER_DEVELOPMENT_TASK.md) | Branch, Paketstand und nächste Schritte |

## Integrationen

[Licht-Mac und DMX-Key](docs/LIGHT_AGENT.md) · [Haupt-Mac](docs/SYSTEM.md) · [Netgear und Topologie](docs/SWITCHES.md) · [Companion, Sony, Hisense, Show-Timer](docs/SCHNITTSTELLEN.md) · [ATEM und Recording](docs/RECORDING.md) · [Decoder und NDI](docs/VIDEO.md) · [QLab, grandMA3 und Timecode](docs/SHOW.md) · [Shure und Midas](docs/AUDIO.md)

Nur Leseprüfungen an freigegebenen Zielen. StageWatch sendet keine Showbefehle und öffnet keine weiteren NDI-Videoabonnements. Alle Ressourcen für das Dashboard werden mitgeliefert. Im Betrieb sind keine Cloud-Dienste erforderlich.

## Einrichtung für Entwicklung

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
.venv/bin/python -m uvicorn backend.main:app --no-proxy-headers --host 127.0.0.1 --port 8765
```

[Dashboard öffnen](http://127.0.0.1:8765). Mit Ctrl+C beenden. Im Betrieb werden weder Node noch externe Webdienste benötigt. Einen einzelnen Worker betreiben. Zuerst lokal ein Administratorkonto einrichten. Für ein iPad den [geschützten LAN-Zugang](docs/ZUGRIFF.md) verwenden. Ausschließlich in einem vertrauenswürdigen, abgeschotteten Netz betreiben. Keine Portweiterleitung ins Internet.

## Karneval 2027

Unter **Produktionen → Neue Produktion → Vorlage** die Vorlage „Karneval 2027“ auswählen, Namen prüfen, speichern und öffnen. Sie enthält 46 Objekte in acht Gruppen. Die Demo bleibt unabhängig. Für einen zweiten Aufbau einen eigenen Namen vergeben. Die Nummerierung der drei Network Docks folgt der Reihenfolge der drei entfernten Decks und kann in den Abhängigkeiten angepasst werden.

1. Unter **Produktion → Integrationen → Companion und Show-Timer konfigurieren** die reale IPv4-Adresse und den HTTP-Port von Companion sowie den lokalen Show-Timer-Port eintragen. Leere Felder deaktivieren die jeweilige Abfrage. Die Vorlage enthält keine IP-Adressen.
2. StageWatch erkennt die aktiven IPv4-Netze des Servers automatisch. macOS wählt die Route pro Ziel, auch bei mehreren Adaptern. Für bekannte Geräte reicht die Zieladresse mit der passenden Prüfung. Unter **Geräte → Technische Ansicht → Nach Netzwerk** erscheinen direkt zuordenbare Subnetze. Es gibt keinen Netzwerkscan. Die Freigabe des Webservers für iPads bleibt separat.
3. In der Gerätezeile Prüfungen, Adressen, Switch, Port und Abhängigkeiten zuordnen. Für jeden der fünf Decoder unter **Signalquelle** einen der drei NDI-Streams wählen. Mehrere Decoder dürfen dieselbe Quelle nutzen. Diese Zuordnung beschreibt die Planung. Das Signal bleibt bis zu einer Messung unbekannt.
4. Bei Sony und Hisense das exakte Companion-Instanzlabel eintragen. Standardvariablen sind hinterlegt. Abweichende Namen zeilenweise als `Schlüssel=Variable` eintragen. Für Hisense den erwarteten Eingang als Quellname oder ID angeben. Für generische Module „Modul“ auswählen. Nur bei einer tatsächlich vorhandenen booleschen Signalvariable kann `signal=Variablenname` deren true/false als Signalbefund auswerten.
5. Den lokalen Show-Timer-Port speichern. StageWatch übernimmt Displays und Namen automatisch anhand ihrer ID. Für die [Löschbestätigung](docs/SCHNITTSTELLEN.md#show-timer) benötigt die Mac-App den lokalen Standardbetrieb auf Port 8088.
6. Als lokaler Administrator unter **Produktion → Integrationen → Companion und Show-Timer konfigurieren → Companion-Surfaces** einen Token ausschließlich mit Leserecht testen. Die installierte Mac-App speichert den geprüften Token pro Adresse und Port in einer privaten Datei (Klartext, 0600). **Lokalen Key entfernen** löscht ihn für alle Produktionen dieser Adresse. Eindeutige Oberflächen werden zugeordnet. Alle Companion-Surfaces werden außerhalb der Show automatisch übernommen. Unveränderte automatische Einträge ohne Verweise verschwinden nach zwei erfolgreichen Abgleichen ohne ihre ID. Bei mehreren identischen Modellen im Geräteeditor **Surfaces laden** wählen. Nur in vertrauenswürdigen Netzen einsetzen, da Companion hier HTTP verwendet.

7. Erst nach Freigabe aller Ziele die Produktion in der Produktionsverwaltung auf **Aktiv** setzen. Die Aktivierung bleibt über Serverneustarts erhalten. Dazu ist keine offene Browserseite erforderlich.

**Update von 0.1 bis 0.3** – Server kontrolliert beenden, Paketabhängigkeiten und Frontend erneut einrichten. Vor der Migration entsteht eine konsistente Kopie mit Suffix `.before-v04-…`. Reale Bestände werden zu Entwürfen, bis die technische Leitung sie aktiviert. Konfigurationen und Historie bleiben erhalten. Nach dem Start alle Browser neu laden und das lokale Administratorkonto einrichten. Für einen Rückweg Software und dazugehörige Kopie gemeinsam verwenden.

[API-Nachweise und externe Anforderungen](docs/SCHNITTSTELLEN.md) · [Hardware-Abnahme](docs/ABNAHME.md)

## Bedienung

1. Beim ersten Start erscheint „Winter Open Air 2027“ mit 16 simulierten Geräten. Die Demo erzeugt keine Netzwerkprüfungen. Statuskarten filtern die Tabelle. Ein zweiter Klick hebt den Filter auf.
2. Unter „Produktionen“ eine reale Produktion anlegen. Unter „Geräte“ Name, Gewerk, Standort, IPv4-Adresse und Prüfung einstellen. TCP benötigt einen Port. Nur eigene, freigegebene Ziele eintragen. Nur ausdrücklich aktive reale Produktionen werden abgefragt. Die Auswahl im jeweiligen Fenster steuert die Anzeige.
3. Eine Gerätezeile öffnet die Bearbeitung. Mehrere Abhängigkeiten, Switch und Signalquelle sind pro Objekt möglich. Ihr Zustand erscheint unter dem Gerätenamen. Wartung pausiert die Prüfung und beendet laufende Meldungen.
4. Über das Häkchen quittieren. Die Störung bleibt bis zum Zustandswechsel aktiv. Die Einstellung „Dashboard-Meldungen“ bestimmt, ob Warnungen und Fehler, nur Fehler oder keine Meldungen angezeigt werden. Das Protokoll erfasst alle Warnungen und Fehler. Die Dauer läuft vom ersten Befund bis zum nächsten abweichenden Befund, zur Umkonfiguration des Prüfzieles oder zur Entfernung. Überwachungslücken während Serverstillstand können darin enthalten sein.
5. Über die Schaltfläche rechts oben Vollbild aktivieren, sofern der Browser es unterstützt. Bei Verbindungsverlust den Hinweis im Fenster beachten und frische Messungen abwarten. „Verbunden“ setzt eine aktuelle Verbindung und gesunde Prüf- und Alarmschleifen voraus.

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

Der Quellstart verwendet `data/stagewatch.sqlite`, überschreibbar über `STAGEWATCH_DB`. Die Mac-App verwendet `~/Library/Application Support/StageWatch/stagewatch.sqlite`. Für den Wechsel die Produktion unter dem bisherigen Server exportieren und im neuen Bestand als Entwurf importieren. App und Quellstart nie parallel auf denselben Datenbestand richten. Löschen einer leeren Produktion entfernt auch ihre Vorfälle.

Backend mit `.venv/bin/python -m pytest -q` testen. Nach Frontend-Änderungen in `frontend` erneut `npm run build` ausführen und die Seite neu laden. [Browserprüfung](docs/MONITOR.md), [Last- und Dauertest](docs/LASTTEST.md), [Fehlerszenarien](docs/FEHLERSZENARIEN.md) und [bekannte Grenzen](docs/KNOWN_LIMITATIONS.md) beachten.

[API](docs/API.md) · [Architektur](docs/ARCHITEKTUR.md) · [Entwicklungshinweise](AGENTS.md) · [Änderungen](CHANGELOG.md) · [MIT-Lizenz](LICENSE)

**Automatische Einrichtung** · Am Server-Mac unter Produktion → Geräte die [Zuordnungen prüfen und ergänzen](docs/BENUTZERANLEITUNG.md#automatisch-einrichten).

[Netzsuche und Teilbefunde](docs/BENUTZERANLEITUNG.md#netzsuche-und-teilbefunde) · Auf dem Mac optional je Produktion bekannte Geräte über Bonjour und lokale MAC-Zuordnungen ergänzen.

## Licht-Mac

Der automatische Show-Modus hält Haupt-Mac und Licht-Mac von Einlass bis einschließlich Showende wach. Licht-Agent 0.7.0 verwendet für neue Verbindungen einen fünfstelligen Vergleichscode. Bestehende Kopplungen bleiben gültig. Der Agent folgt nach einmaliger Kopplung dem Haupt-Mac bei lokalen IP-Wechseln. Er wertet den grandMA3 System Monitor ohne Lua aus und liefert System- und App-Messwerte für den Mac-Vergleich im bestehenden Heartbeat. Für ältere Agenten kann die Desktop-App am Haupt-Mac mitlesen. [Einrichtung und Grenzen](docs/LIGHT_AGENT.md)

MA-Net3 zeigt Showfile und Sessionverkehr am grandMA3-Agentengerät. Empfang über zwei Standardgruppen auf dem Haupt-Mac, ohne Lua. [Einrichtung](docs/LIGHT_AGENT.md#ma-net3-auf-dem-haupt-mac)
