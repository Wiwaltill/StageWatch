# HTTP- und WebSocket-API

Die Geräteansicht eines M4250 kann unter `lastPorts` die letzten erkannten Gerätenamen je Port enthalten. Die Portmesswerte enthalten optional `lag` und `vlans` mit `id`, `name` und optionalem `tagged`. Fehlende Angaben sind unbekannt.

Der QR-Listener erlaubt HTTP GET und HEAD sowie den lesenden WebSocket. Er ignoriert Sitzungscookies. /api/session liefert loginPort für die separate HTTPS-Anmeldung. Alle schreibenden HTTP-Methoden sind hier auch für Administratoren gesperrt.

Der optionale HTTPS-Fernzugriff verwendet dieselben Pfade. Nur der zusätzliche Listener setzt intern die Gastfreigabe. GET /api/session liefert remote und guest. Ohne gültige Sitzung ist die Rolle dort view, der WebSocket empfängt den Anzeigestand. Anmeldung und Abmeldung bleiben möglich. Ohne Freigabe gilt weiterhin die Anmeldepflicht. Die lokale Ersteinrichtung und lokale Integrationsaktionen sind über den Fernzugriff gesperrt.

Gleicher Ursprung wie das Dashboard, nur ein Serverprozess. Lokal standardmäßig http://127.0.0.1:8765, im LAN HTTPS mit der eingerichteten IPv4. JSON in UTF-8, Unix-Sekunden als Zeitbasis, Kalenderanzeige im Browser. Der angemeldete Administrator kann das vollständige maschinenlesbare Schema lokal unter `/api/openapi.json` abrufen. Keine interaktive Dokumentation mit CDN-Abhängigkeiten. In den folgenden Pfaden ist `pid` die numerische Produktions-ID, `id` die ID der jeweiligen Ressource. Sämtliche Spalten gelten relativ zu `/api/`.

| Methode und Pfad | Wirkung | Berechtigung |
|---|---|---|
| GET session | Ersteinrichtung, lokaler Zugriff, aktuelles Konto und Rolle | öffentlich |
| POST setup, login, logout | Ersteinrichtung mit name und password nur bei leerer Kontentabelle auf Loopback. Anmeldung setzt HttpOnly-Cookie. Abmelden widerruft die Sitzung | öffentlich |
| GET und POST users, DELETE users/{name} | Konten und Rollen admin, operator, view. Eigenes Konto kann nicht entfernt werden | Admin |
| POST productions, devices | Anlegen, mit Query-Parameter id bearbeiten. Vorlage über template=karneval | Admin |
| DELETE productions/{id}, devices/{id} | Löschen, sofern keine blockierenden Zuordnungen bestehen | Admin |
| POST mode/{pid}?value=draft | Produktionszustand draft, active, paused oder archived | Admin |
| POST settings/{pid}, layout/{pid} | Geräteschnittstellen und Netze bzw. frühere Kartenpositionen (Kompatibilität, die automatische Topologie verwendet sie nicht) | Admin |
| GET widgets/{pid}, POST widgets/{pid} | Layouts und Revision. POST prüft Revision und Sperre | Lesen alle, Schreiben Admin |
| GET system/apps, GET system/{pid}?minutes=5, POST system/{pid} | Prozessauswahl nur auf dem Host, Mac-Verlauf und Grenzwerte | Lesen angemeldet, Schreiben Admin |
| GET show/timecode/{pid}, show/midi | Zeitquellen und MIDI-Auswahl | angemeldet |
| GET health | Serverstatus und Arbeitsvorrat | angemeldet |
| POST ack/{id}, ack-all/{pid}, mute/{id}?minutes=5 | Quittieren, mehrere mit Liste ids quittieren oder stummschalten | ab Operator |
| GET history/{pid}?before=123 | Bis zu 100 abgeschlossene Vorfälle mit kleinerer ID, absteigend | angemeldet |
| POST ops/{pid} | rev und action, z. B. preview, switch mit target und confirm, start, demand. plan und scene nur Admin | ab Operator |
| GET runs/{id}, runs/{id}/pdf, POST runs/{id} | Prüflauf abrufen, PDF erzeugen, offenen Lauf versioniert ändern | Lesen angemeldet, Schreiben ab Operator |
| GET transfer/{pid}?history=true, POST transfer/import?name=…, POST transfer/{pid}/copy?name=… | Einzelproduktion herunterladen, validiert neu anlegen oder duplizieren | Admin |
| GET backups, POST backups, POST backups/policy | Kopien anzeigen, manuell sichern, hours und keep einstellen | Admin |
| POST backups/{filename}/check, backups/{filename}/restore | Nur gespeicherte lokale Kopien. Restore verlangt confirm gleich Dateiname und replace gleich true | Admin |
| GET diagnostics.zip | Bereinigte Zustandsdaten als ZIP | Admin |

Anfragen ohne gültige Sitzung erhalten 401. Rollengrenzen und fremde Origins führen zu 403. Konflikte und ungültige Daten können 400, 409 oder 422 auslösen. In einer laufenden Ansicht nach einem Konflikt den neuen Stand laden und Änderungen erneut prüfen. Kein automatisches Wiederholen schreibender Anfragen. Ein API-Schreibzugriff verändert ausschließlich den lokalen StageWatch-Bestand.

## Live-Verbindung

`/ws?v=3` verwendet dieselbe Sitzung und denselben Ursprung. Erster Zustand mit productions, devices, incidents, system, adapters, kinds, variables, labels, scenes, now und healthy. Danach höchstens einmal pro Sekunde oberste Felder einzeln ersetzen, ausgelassene Felder beibehalten. Auch ohne Änderungen kommen now und healthy. Daten bei falschem healthy oder ausbleibendem Puls als unsicher behandeln. Nach Abmeldung oder Ablauf wird der Kanal beendet. Nach Wiederverbindung erneut mit einem vollständigen Zustand beginnen. v2 liefert einen einfachen Zeitpuls, der ältere Kanal ohne Versionsparameter vollständige Zustände. Auch Altclients benötigen eine gültige Anmeldung.

Für die Live-Historie liefert der Server aktive und unquittierte kritische Einträge sowie die neuesten 1000 abgeschlossenen Ereignisse über alle Produktionen. Ältere abgeschlossene Einträge sind über history abrufbar. Die Datenbank bewahrt den übrigen Verlauf. status, network, communication, operation, signal und assessment getrennt auswerten. Nur tatsächliche Messwerte dürfen einen positiven Status begründen.


## Standarddashboard der Desktopgeneration

`GET /api/system/{pid}?dashboard=true&minutes=10` liefert für angemeldete Leser `demo`, `now`, `sample` und `chart`. Die Punkte enthalten Unix-Zeit `stamp`, CPU in Prozent und bei vollständigem Messwert `throughput` in Mbit/s. Der aktuelle Wert kommt aus der letzten Messung, die Kurve aus höchstens 360 Zeitabschnitten. Inaktive Produktionen liefern keine Punkte. Ohne `dashboard=true` bleibt die Fachansicht unverändert.

Der native Statuskanal ist eine lokale Prozess-Pipe. Browser und iPad verwenden weiterhin die rollenbeschränkte API und WebSocket v3.

### Automatische Einrichtung

`POST /api/auto-setup/{pid}` ist auf lokale Administratoren und aktive reale Produktionen außerhalb der Show beschränkt. Kein Nutzinhalt erforderlich. Die Antwort enthält Quellenhinweise unter `notes` und je Gerät `id, name, changed, detail, group` unter `rows`. Die Gruppen `ready, problem, open` beschreiben konfigurierte Prüfungen, Meldungen beim Abgleich und fehlende Zuordnungen. Bei gleichzeitig geänderter Konfiguration bricht der Server mit 409 ab. Die SQLite-Transaktion protokolliert die geänderten Geräte-IDs. Einmaliger Abgleich einschließlich Netzsuche. Externe HTTP-Aufrufe ausschließlich GET gegen die konfigurierten Lese-Endpunkte, inklusive optionaler Surface-Liste unter `/api/v2/surfaces/v1` mit exakt freigegebenem Ursprung.

`POST /api/discovery/{pid}?active=true|false` aktiviert bzw. deaktiviert den Hintergrundabgleich für diese Produktion. Nur für lokale Administratoren. Einschalten und Zuordnung nur bei aktiver realer Produktion außerhalb der Show. Der Hintergrundlauf prüft nur lokale Nachbareinträge und Bonjour, wiederholt also nicht die gesamte Einrichtung. Der WebSocket liefert `auto_network` und bei vorliegendem Ergebnis `network_run` mit Zeit, Quellenhinweisen und Anzahl der Änderungen. Keine Weitergabe fremder Nachbarlisten. Die Einstellung wird bei Wiederherstellung entfernt.

`POST /api/surfaces/{pid}` ist auf lokale Administratoren und aktive reale Produktionen außerhalb der Show beschränkt. Der Ursprung muss der gespeicherten IPv4 und dem Port entsprechen. Ein optionaler Token wird erst nach erfolgreichem GET der Surface-Liste in der installierten Mac-App pro Ursprung lokal gespeichert. Bei abweichendem Datenbankpfad gilt nur die laufende Sitzung. Mit `forget=true` löscht StageWatch den lokalen Zugang ohne Companion-Aufruf. Mit `assign=true` werden alle Surface-Typen berücksichtigt, eindeutige Geräte zugeordnet und fehlende angelegt. Der periodische GET-Abgleich läuft alle 30 Sekunden für aktive reale Produktionen mit Lesetoken außerhalb der Show. Die lokale Verwaltung in `preferences` ist an Produktion und Ursprung gebunden. Nur zwei erfolgreiche periodische Listen ohne ID erlauben das Entfernen eines unveränderten automatischen Eintrags ohne Referenzen. Keine Token in Antworten, Geräten, Exporten oder Protokollen. Der HTTP-Transport zu Companion setzt ein vertrauenswürdiges Netz voraus.

`POST /api/signals/{pid}` liefert eindeutige NDI-Servicenamen. Mit `?art=true` liefert die Route stattdessen laufende ArtTimeCode-Quellen. Beide Abfragen verlangen lokale Administratorrechte und eine aktive reale Produktion außerhalb der Show. Sie speichern nichts. Der explizite Abgleich über `POST /api/auto-setup/{pid}` ergänzt auch eindeutige Signalzuordnungen. Die minütliche Netzsuche bleibt separat.

## Lokale Magewell-Zugänge

`POST /api/magewell/{pid}/{device_id}` nur als lokaler Admin für reale direkte Magewell-Prüfungen. JSON mit `host` und `action` (status, save, forget), bei save zusätzlich `user` und `password`. Antwort enthält ausschließlich `saved` und `persistent`. Kein Gerätezugriff durch diesen Endpunkt. Die Bindung umfasst Produktion, Geräte-ID und normalisierte MAC-Adresse, ohne MAC weiterhin IP. Desktop-Datei 0600 unter StageWatch-Credentials, im Entwicklungsbetrieb nur flüchtig.

## Lokale M4250-Zugänge

`POST /api/snmp/{pid}/{device_id}` nur als lokaler Admin für reale M4250. JSON mit host und action (status, save, forget), bei save zusätzlich level=authNoPriv, protocol (SHA512 oder SHA), user und password. Fehlt protocol bei älteren Clients, wird SHA verwendet. Antwort enthält nur saved, protocol und persistent. Keine SNMP-Abfrage im Endpunkt. Der Scheduler führt die GET-Abfragen nur bei aktiver Überwachung aus.


### Licht-Mac

Agent 0.5 sendet `SWQ:<32 Hexzeichen>:<on|off|unknown|error>:<SWA3-Paket>` am bestehenden UDP-Port 9031. Nur für diese gültigen Anfragen antwortet StageWatch vom gebundenen Port an die Absenderadresse mit `SWR:<Kennung>:<Sequenz>:<0|1>`. Der Agent akzeptiert ausschließlich die aktuelle Anfragekennung und steigende Sequenzen am verbundenen Socket. Änderungen des Wachbedarfs werden bei frischer Zuordnung mit bis zu zwei Wiederholungen mitgeteilt. Bei geänderten Sperren sendet der Agent seinen Zustand erneut. Der Bericht in `lights[].sample.wake` betrifft die tatsächlich angeforderten macOS-Sperren. Kein Rückkanal bei SWA1 bis SWA3. Kennung und Adressfilter ersetzen keine Authentifizierung. Nur in vertrauenswürdigen Techniknetzen verwenden.

Ab Agent 0.4 folgt bei SWA3 auf den bisherigen SWA2-Inhalt mit geändertem Präfix ein LF und ein JSON-Objekt mit Mac-Messwerten. Ein UDP-Datagramm bleibt auf 1400 Bytes begrenzt. Der Empfänger akzeptiert SWA2 und SWA3. SWA1 wird verworfen. `GET /api/system/{pid}` liefert in der Detailansicht `lights` als Liste je eindeutigem Empfangs- und Senderadresspaar mit grandMA3-Agentenprüfung. Nur aktive reale Produktionen ohne Wartung der jeweiligen Prüfung liefern Einträge. `missing` und `legacy` enthalten keine Messwerte. `ok` bezeichnet einen aktuellen Messbericht mit Empfangszeit `stamp`, Intervall in Sekunden und `sample`. CPU und RAM in Prozent, Speichergrößen in Bytes, Speicherdruck 0 bis 2. Fehlende Einzelwerte bleiben offen. Keine neuen Netzwerkabfragen.

Bei `POST /api/devices` mit Typ Rechner und `options.lightAgent="1"` werden die beiden dedizierten Agent-Prüfungen an direkten abhängigen Geräten in derselben Transaktion eingerichtet. `host` ist die private Sender-IP, `options.listen_ip` die optionale lokale Empfangsadresse. Ohne Angabe verwendet eine reale Produktion die eindeutige aktive IPv4 im direkten Netz des Senders, ersatzweise die gespeicherte Adresse desselben Geräts bei gleicher Sender-IP. Fehlt beides, folgt HTTP 400. Bei Mehrdeutigkeit oder konkurrierenden Prüfungen wird mit 409 abgebrochen. Kein Import aktiviert Monitoring. Die Verknüpfung verwendet die vorhandenen Geräteabhängigkeiten.

### Online-Zählung

Geräte in den Dashboard-Snapshots enthalten das boolesche Feld `dashboardOnline`. Die Menüleiste verwendet dieselbe Funktion aus `backend/online.py`. Das Feld dient der Anzeige, der technische Status bleibt maßgeblich für die Betriebsbewertung. Bei fehlendem Live-Puls oder inaktiver Produktion keine Online-Werte bestätigen. Nach dem Start protokolliert die Desktop-App einmalig die Zähler pro aktiver realer Produktions-ID ohne Gerätenamen und ohne neue Geräteabfragen.

### Lokaler QLab-Passcode

`POST /api/qlab/{pid}/{device_id}` ist auf lokale Administratoren und gespeicherte reale QLab-OSC-Geräte mit `127.0.0.1` beschränkt. Der JSON-Body enthält `action` (status, save oder forget), `host`, `port` als Text und `workspace` entsprechend der gespeicherten Auswahl. Für save sind zusätzlich `uid` aus der letzten eindeutigen Workspace-Beobachtung (maximal 30 Sekunden alt) und `passcode` als vier ASCII-Ziffern nötig. Die Antwort enthält nur saved, rejected, unconfirmed, mismatch, persistent, uid und name. unconfirmed kennzeichnet eine unklare Antwort oder eine Sperre aus der vorherigen Version. Status löst keine Netzwerkabfrage aus. Der Code ist kein Gerätefeld.

### Lokale IPv4-Zuordnung

Der Server aktualisiert bei bestätigtem Wechsel lokale Adressfelder aktiver realer Produktionen in einer SQLite-Transaktion. WebSocket v3 liefert die aktualisierten Einstellungen, Geräte und abgeschlossenen Systeminformationen über den vorhandenen Snapshot. Die lokale Bindung in der Preferences-Sektion `localIPv4` ist kein Austauschfeld. Keine neue Schreib-API.

### Adresskopplung des Licht-Macs

Ab Agent 0.7 stehen am lokalen Administratorzugang die Aktionen `status`, `start`, `confirm`, `cancel` und `remove` unter `POST /api/light-pair/{parent}/{action}` bereit. Zur Bestätigung und zum Abbruch ist die aktuelle Sitzungskennung als JSON-Feld `session` erforderlich. Der alte Endpunkt `code` entfällt. Bestehende Kopplungen melden nur ihren Zustand. Kein dauerhafter Schlüssel gelangt an die Oberfläche oder in einen Produktionsexport.

Eine neue Kopplung verwendet für höchstens 120 Sekunden TCP 9032 auf der konfigurierten IPv4. Der Server legt sich vor Empfang des öffentlichen Agentenschlüssels per SHA-256 auf seinen temporären öffentlichen Schlüssel fest. X25519 und HKDF-SHA256 liefern getrennt das Material für den dauerhaften Schlüssel, die gegenseitigen HMAC-Bestätigungen und den fünfstelligen Vergleich. Die Betreiber müssen die Codes an beiden Macs vergleichen und bestätigen. IP-Automatik und gespeicherte Schlüssel aus 0.6 bleiben kompatibel.

Ein aktiver verknüpfter Licht-Mac erhält per UDP 9032 eine Anfrage SWD6 mit Server-IP und Zufallswert. SWA6 ergänzt die Agent-IP und einen zweiten Zufallswert. SWC6 bestätigt beide IPs und Werte. Jede Nachricht enthält einen HMAC-SHA256 über den jeweiligen Nachrichtenkörper. Die Absenderadressen müssen übereinstimmen. Der Server wartet drei Sekunden auf eine eindeutige Antwort, prüft die gespeicherte Zuordnung erneut und wartet zwei Sekunden bis zum nächsten Durchgang. Bei fehlender Antwort folgt die Suche per Broadcast im lokalen Lichtnetz. Die bisherige Status- und Wachkommunikation bleibt getrennt.
