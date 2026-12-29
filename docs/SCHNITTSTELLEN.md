# Schnittstellen und Anforderungen an externe Projekte

Stand 27.12.2026. Die vier Wiwaltill-Referenzdateien wurden anhand ihrer Git-Blobs mit dem jeweiligen GitHub-Standardbranch abgeglichen. Die externen Projekte blieben unverändert. Alle HTTP-Adapter verwenden GET ohne Redirects oder Systemproxy.

## Erweiterungen ab 0.4

Die folgenden Referenzen beschreiben die ursprüngliche Analyse und Anforderungen. Neuere Nachweise haben Vorrang. [Recording](RECORDING.md), [Signalwege](VIDEO.md), [Multiview-Lesezugang](external-integrations/NDI-Multiview.md), [Netgear](SWITCHES.md), [Funk und Audio](AUDIO.md) sowie [Licht und Timecode](SHOW.md) dokumentieren die implementierten Adapter. Siehe auch [Eigene HTTP-API](API.md).

## Companion

Geprüft wurden der Tag v5.1.0 und die lokal installierte Version 5.1.5 (Build 10077, 16804076de, Source Maps). Die konkrete Live-Konfiguration ist noch abzunehmen.

| Zweck | Pfad und Vertrag |
| --- | --- |
| Server und Module | [HttpApi.ts](https://github.com/bitfocus/companion/blob/v5.1.0/companion/lib/Service/HttpApi.ts) registriert GET `/api/connections`. Die Antwort ist eine Liste mit label, enabled und nullable status. StageWatch liest category und level. HTTP API muss aktiv sein. |
| Variablen | GET `/api/variable/{label}/{name}/value` im selben Router. Einzelwerte werden als Text gelesen. 404 markiert eine fehlende Variable. Boolesche Werte werden nur bei explizitem true oder false ausgewertet. |
| Stream Deck | [SurfacesRestApi.ts](https://github.com/bitfocus/companion/blob/v5.1.0/companion/lib/Surface/SurfacesRestApi.ts) liefert über GET `/api/v2/surfaces/v1/{surfaceId}` das Feld data.isConnected. [RestApiAuth.ts](https://github.com/bitfocus/companion/blob/v5.1.0/companion/lib/Service/RestApi/RestApiAuth.ts) und [REST-Router](https://github.com/bitfocus/companion/blob/v5.1.0/companion/lib/Service/RestApi/RestApiRouter.ts) definieren die Bearer-Authentifizierung. Nur read vergeben. Ohne Token oder passende Serverfreigabe bleibt der Messwert unbekannt. |

Der Abgleich liest über die lokale Companion-HTTP-API zusätzlich `GET /api/variable/internal/surface_{id}_location/value` für verbundene Elgato-Surfaces. Doppelpunkte der ID werden zu Unterstrichen. Die Variable erhält keinen Bearer-Token. Nur `Local` oder ein eindeutiges IPv4-Paar ohne Widerspruch zur hinterlegten Dock-Adresse erlauben eine Anpassung. Zyklen werden ausgeschlossen. Die API-Variable beschreibt den von Companion erfassten Anschluss.

Die Oberfläche bestätigt die Verbindung zu Companion. USB-Zustand, Dock-Link und tatsächliche Tastenfunktion müssen getrennt verifiziert werden. Bei deaktivierter API können HTTP-Fehler auch fehlende Freigaben bedeuten.

**Optionale Bridge** – Falls die Legacy-HTTP-API im Showbetrieb deaktiviert bleibt oder die Einzelabfragen zu teuer sind, kann eine lokale Companion-Erweiterung freigegebene Änderungen abonnieren. Sie sollte per lokalem Unix-Socket atomare Snapshots mit Schema-Version, Sequenznummer, Erfassungszeit, Instanzlabel, Status, ausgewählten Variablen und Surface-ID mit Verbindungsstatus liefern. Keine Befehle, keine Secrets, keine Bilddaten. Ein Heartbeat muss unabhängig von Wertänderungen laufen. Bei fehlender Quelle oder abgelaufener Frist muss die Bridge unbekannt melden. Dies ist ein Entwurf, kein verfügbarer Companion-Endpunkt.

## Sony Alpha und Hisense

[Sony-Modul](https://github.com/Wiwaltill/companion-module-sony-alpha/blob/4ce7ab6/src/main.ts) und [Aufnahmetimer](https://github.com/Wiwaltill/companion-module-sony-alpha/blob/4ce7ab6/src/timer.ts) veröffentlichen die in backend/telemetry.py aufgeführten Variablen einschließlich remaining_time_seconds und remaining_slot. Beide Laufzeiten bleiben Schätzungen. last_update ist ein UTC-Zeitstempel. Ein expliziter aktueller Verbindungsabbruch bleibt sichtbar, auch wenn der letzte Kamerawert alt ist. Ein fehlender oder veralteter Zeitstempel erlaubt keine positive Betriebsanzeige. Das Kameraprofil akzeptiert keine direkte Geräte-IP. Keine zweite Steuerverbindung, keine Sony-Bibliothek, keine Aufnahmebefehle.

[Hisense-Modul](https://github.com/Wiwaltill/Hisense-Companion-Module/blob/4a4f9ee/src/main.js) trennt MQTT-Verbindung, power, source_id, source_name, volume und mute. Bei eingeschaltetem Gerät und bekannter abweichender Quelle wird gewarnt. Der gewählte Eingang bestätigt kein Bildsignal. last_message enthält eine Nutzlast ohne verlässliche Messzeit und wird nicht abgerufen. **Anforderung** an das Modul für eine spätere Version sind UTC-Zeitstempel je Wertgruppe, Invalidierung bei Disconnect und ein separater Signal-Lock nur bei nachweisbarer Geräteunterstützung. Bis dahin zeigt StageWatch das Abrufalter bei Companion. Alte Werte im Modul selbst sind damit nicht sicher erkennbar.

## Show-Timer

Alle 15 Sekunden liest StageWatch die Displayliste für aktive reale Produktionen außerhalb der Show. Der Abgleich verwendet stabile IDs. Auch gleichnamige Displays bleiben getrennt. Nur automatisch angelegte und lokal unveränderte Einträge folgen Umbenennungen. Die regelmäßige Statusprüfung läuft unabhängig davon.

Show-Timer kann vorübergehend getrennte Displays ohne gespeichertes Profil aus der Liste ausblenden. Die installierte Mac-App entfernt daher nur unveränderte automatische Einträge ohne Verweise, deren ID sowohl in der gültigen Liste fehlt als auch in `removed` unter `~/Library/Application Support/Show Timer/session.displays.json` steht. Nur dieser Löschvermerk wird aus der lokalen Datei ausgewertet. Das setzt den Standardpfad und Port 8088 voraus. Bei fehlender Bestätigung bleibt das Display erhalten. Keine Schreibzugriffe auf Show-Timer. Ein angepasster Dateipfad wird nicht automatisch erkannt.

[docs/API.md](https://github.com/Wiwaltill/Show-Timer/blob/016f33f/docs/API.md) erlaubt GET /api/state per Loopback. Die vollständige Antwort wird nur für die aktuelle Prüfrunde abgerufen. Weitergegeben werden waitSeconds sowie id, code, name, platform, online, requestIntervalMs, legacy und needsReload. Keine Showinhalte, Adressen oder Token im Dashboard. Der Server entscheidet über online anhand seines Zeitfensters. Fehlende Intervalle sind zulässig. Keine Registrierung, Identifikation oder automatische Neuladung. Optional wäre ein kleiner, ausschließlich lokaler Geräte-Snapshot für geringeren Overhead sinnvoll.

## NDI-Multiview

[NDIModel.swift](https://github.com/Wiwaltill/ndi-multiview/blob/c78d872/Sources/Multiview/NDIModel.swift), [MonitoringView.swift](https://github.com/Wiwaltill/ndi-multiview/blob/c78d872/Sources/Multiview/MonitoringView.swift) und [NDIBridge.h](https://github.com/Wiwaltill/ndi-multiview/blob/c78d872/Sources/NDIBridge/include/NDIBridge.h) enthalten interne Empfängerstatistiken und die Senderfunktion mv_sender_send. Der Diagnosepfad hängt von monitoringEnabled ab. Ein geschlossenes oder minimiertes Fenster kann Statistikupdates unterbrechen. Empfangsstatistiken belegen keinen erfolgreichen Ausgang.

**Anforderung** an NDI-Multiview ist ein optionaler lokaler, fensterunabhängiger Metadatenexport pro Sender mit Quellname, aktivem Sender, fortlaufendem Frame-Zähler, Zeitpunkt des letzten gesendeten Frames, Soll-FPS und Erfassungszeit. In der Sendeschleife nur Zähler aktualisieren, außerhalb der Schleife maximal einmal pro Sekunde atomar schreiben. StageWatch kann später Stillstand, fehlende Daten und absichtliche Pause unterscheiden. Keine zusätzlichen Receiver oder Videodecoder. Empfang am Ziel bleibt eine separate Messung.

## ATEM 2 M/E Constellation HD und SDI Pro ISO

Die automatische Einrichtung kann mit dem gespeicherten Companion-Lesetoken über GET `/api/v2/connections/v1?include_config=true` aus eindeutigen bmd-atem-Einträgen Label und IPv4-Adresse übernehmen. Keine Secrets anfordern. Manuelle IP-Eingabe funktioniert ohne Companion. Details unter [Recording](RECORDING.md).

Der Server empfängt pro aktiver IP eine direkte UDP-Sitzung auf Zielport 9910. `InCm` schließt den Initialzustand ab. `InPr`, `PrgI` und `PrvI` liefern Quellen und Busse. Beim ISO kommen `RTMS`, `RTMR`, `RMSu`, `RTMD` und `ISOi` hinzu. Der Adapter sendet ausschließlich Handshake und ACK. Eine Unterbrechung erfordert einen neuen vollständigen Zustand.
