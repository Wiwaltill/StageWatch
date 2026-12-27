# Konten und geschütztes LAN

Standardstart auf 127.0.0.1. Beim ersten Aufruf auf dem Server ein persönliches Administratorkonto anlegen. Ein lokaler Benutzer mit Zugriff auf diese noch leere Installation kann die Einrichtung übernehmen. Den Mac deshalb zuerst selbst einrichten. Kein Standardkennwort. Unter Einstellungen weitere Konten anlegen und gegebenenfalls entfernen. Kennwörter müssen 12 bis 256 Zeichen lang sein. Benutzername aus ASCII-Buchstaben, Ziffern, Punkt, Unterstrich oder Bindestrich. Passwortwechsel über ein zweites Administratorkonto und Neuanlage. Es gibt keinen Fernzugriff zur Kontowiederherstellung.

Administratoren konfigurieren und sichern. Operatoren dürfen quittieren, zeitweise stummschalten, Systemchecks bedienen, Phasen und Timecode-Bedarf wechseln. Anzeige darf lesen. Manche Bedienelemente bleiben sichtbar, der Server lehnt unzulässige Änderungen ab. Abmeldung und Kontolöschung beenden die zugehörigen Sitzungen. Ohne Häkchen endet die Sitzung spätestens nach 12 Stunden oder beim Serverneustart. „Angemeldet bleiben“ gilt im jeweiligen Browserprofil bzw. der App für 30 Tage ab Anmeldung, auch über Neustarts hinweg. Nur auf persönlichen Geräten verwenden. Abmelden widerruft die aktuelle Sitzung für alle Fenster mit demselben Cookie. Eine Wiederherstellung beendet alle Sitzungen. Das HttpOnly-Cookie enthält einen Zufallswert. SQLite speichert für dauerhafte Sitzungen nur dessen SHA-256-Prüfwert, Kontonamen und Ablaufzeit. Vor der Show ausreichend Zeit einplanen.

Lokales SQLite-Konto mit zufälligem Salt und PBKDF2-HMAC-SHA256 über hashlib (600000 Iterationen), begrenzte parallele Berechnung und Fehlversuche. Zufällige Sitzung nur im Arbeitsspeicher, HttpOnly und SameSite Strict, Secure bei TLS. Orientierung an [OWASP Passwortspeicherung](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) und [Sitzungen](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html). Backups enthalten Konten und müssen wie die Datenbank vertraulich bleiben.

## iPad

Nur im abgeschotteten Veranstaltungsnetz, Firewall auf vertrauenswürdige Clients begrenzen, keine Portweiterleitung. Zertifikat mit der lokalen IPv4 als Subject Alternative Name bei der eigenen vertrauenswürdigen CA ausstellen und auf dem iPad nur das geprüfte öffentliche Stammzertifikat installieren und dafür das Vertrauen aktivieren. Server-Schlüssel ausschließlich auf dem Mac belassen. Keine Zertifikatswarnungen umgehen.

Nach Ersteinrichtung lokal beenden und für den Quellstart genau einen Prozess mit der gewählten privaten IP starten. Beispiel mit eigenen Werten im Terminal ersetzen.

```sh
.venv/bin/python -m uvicorn backend.main:app --no-proxy-headers --host "$LAN_IP" --port 8765 --ssl-certfile "$CERT" --ssl-keyfile "$KEY"
```

Auf dem iPad die HTTPS-Adresse mit dieser IP und Port öffnen, mit Anzeige- oder Operatorkonto anmelden. Das Frontend wechselt automatisch auf WSS. Kein Reverse Proxy und keine weitergeleiteten Header. Bei Netzverlust die rote Verbindungsanzeige prüfen. Abnahme an echter Hardware und Prüfung der Zertifikatskette stehen aus.
