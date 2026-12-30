# StageWatch auf dem Mac

## Installation

Der Entwicklungskandidat 1.1.0-rc.1 benötigt einen Mac mit Apple Silicon und macOS 13 oder höher. Python, Node und npm sind auf dem Zielgerät entbehrlich. Der Build enthält den lokalen Server, das Dashboard und den CoreMIDI-Lesehelfer.

1. Im GitHub-Actions-Lauf **StageWatch macOS** das Artefakt **StageWatch-macOS-arm64** herunterladen und entpacken. Den tatsächlichen Signierungsstatus in `Release-Notes.md` prüfen. `SHA256SUMS` enthält die Prüfsummen von ZIP und DMG.
2. `StageWatch-macOS-arm64.dmg` öffnen und **StageWatch** in **Programme** ziehen. Alternativ die enthaltene ZIP entpacken und die App verschieben. Das Image auswerfen.
3. **StageWatch** aus Programme starten. Das dunkle App-Fenster zeigt den Startstatus. Sobald der eingebettete Server und die Datenbank bereit sind, erscheint die Anmeldung. Die Signalkurve in der Menüleiste öffnet die Statusübersicht. Ein Rechtsklick öffnet das Servermenü.
4. Am Mac zuerst lokal ein Administratorkonto mit sicherem Passwort anlegen. Nur danach bei Bedarf den LAN-Zugriff einrichten. Für ein iPad ein separates Konto mit möglichst eingeschränkter Rolle anlegen.

Der Standardbuild ist ad hoc signiert und nicht bei Apple notarisiert. Gatekeeper kann heruntergeladene Testpakete ablehnen. In diesem Fall einen vertrauenswürdig signierten und notarisierten Build verwenden. Keine Schutzmechanismen deaktivieren. Die App hat noch keine Freigabe für den Showbetrieb.

Die Prüfsummen im entpackten Artefakt vor der Installation mit `shasum -a 256 -c SHA256SUMS` vergleichen. Beide Dateien des betreffenden Builds müssen vorhanden sein. Lokale und auf GitHub erstellte Pakete haben eigene Prüfsummen.

## Betrieb und iPad

### Fernzugriff auf allen Schnittstellen

1. Am Haupt-Mac zuerst ein Administratorkonto einrichten. Unter **StageWatch → Einstellungen → Netzwerk** auf **Fernzugriff aktivieren** klicken. Nur in vertrauenswürdigen Netzen verwenden. Alle erreichbaren Clients, auch über VPN, IPv6 oder später verbundene Netze, können die Anzeigedaten aller Produktionen ohne Passwort lesen. Dazu zählen Namen, Geräte, IP-Adressen und Meldungen. Die QR-Anzeige ist unverschlüsselt. Dritte im Übertragungsweg können Daten lesen und verändern. Eine ältere HTTPS-Freigabe bleibt beim Update unverändert. Für die neue Direktansicht den Fernzugriff einmal ausschalten und wieder aktivieren.
2. **Nur anzeigen** – QR-Code der Adresse im gemeinsamen Netz scannen. Das Dashboard öffnet sich ohne Zertifikat und Passwort. Standardmäßig wird eine aktive reale Produktion bevorzugt.
3. **Bearbeiten** – Unter „Anmeldung über HTTPS“ das öffentliche Zertifikat StageWatch.cer sichern und vom eigenen Mac direkt auf das iPad übertragen. Profil installieren und unter **Einstellungen → Allgemein → Info → Zertifikatsvertrauenseinstellungen** das volle Vertrauen für die eigene StageWatch-Stammzertifizierungsstelle aktivieren. [Apple-Anleitung](https://support.apple.com/de-de/102390). Das Vertrauen gilt systemweit. „Anmelden“ öffnet den HTTPS-Zugang. Adresse vor der Eingabe prüfen, keine Warnungen übergehen. Lokale Integrationszugänge bleiben dem Haupt-Mac vorbehalten.
4. **Fernzugriff deaktivieren** beendet den zusätzlichen Zugang und trennt seine Verbindungen beim nächsten Statuszyklus. Die Auswahl bleibt über Neustarts erhalten. Die Freigabe ersetzt keine Firewall- oder VLAN-Regeln. Bereits übertragene Daten können auf Clients verbleiben.

Die Direktanzeige nutzt TCP 8768 (bei Konflikt mit dem lokalen Port 8769). HTTPS nutzt TCP 8766, bei Belegung durch den eigenen lokalen Server 8767. Bei Adressänderungen können die Clients kurz neu verbinden. Die lokale Zertifizierungsstelle bleibt erhalten. Der private Schlüssel im geschützten Datenordner RemoteTLS muss einschließlich der privaten App-Sicherungen geheim bleiben.

### Bisheriger Zugang mit eigenem Zertifikat

- **StageWatch → Einstellungen → Netzwerk** verwendet standardmäßig `127.0.0.1` und Port `8765`. Der Port ist zwischen 1024 und 65535 wählbar. Bei einem Konflikt die vorhandene Instanz prüfen oder einen freien Port auswählen.
- Für das LAN die feste IPv4-Adresse des Techniknetzes, eine PEM-Zertifikatskette und den passenden unverschlüsselten privaten PEM-Schlüssel auf dem Mac wählen. Die Dateien lokal zugriffsgeschützt halten. Das Zertifikat muss für die LAN-IP gültig und auf den Clients vertrauenswürdig sein. Für den zusätzlichen lokalen HTTPS-Aufruf muss es auch `127.0.0.1` enthalten. Keine Zertifikatswarnungen ignorieren. Das Speichern startet den Server neu. Bei einem Neustart neu anmelden.
- Zugriffe werden nur auf den ausgewählten Adressen angeboten. Eine ungültige LAN-Konfiguration führt zum Abbruch. Für rein lokalen Betrieb im Menü wieder `127.0.0.1` auswählen. Bei Adressänderung nach einem Netzwerkwechsel die Einstellungen prüfen. Zugriff über lokales Netz und Firewall nur für das vorgesehene Techniknetz gestatten.
- Das iPad im Techniknetz verbinden, **Einstellungen → Netzwerk → QR-Code für iPad** anzeigen, mit der Kamera scannen und im Browser anmelden. Der Code enthält nur die Adresse. Das Dashboard bleibt offline nutzbar, solange der Server über das lokale Netz erreichbar ist.
- **Einstellungen → Allgemein → Bei der Anmeldung starten** ist optional. Gegebenenfalls die macOS-Anmeldeobjekte prüfen. **Diagnose exportieren** erfordert eine aktive Admin-Anmeldung im auslösenden Fenster. Bei aktiver Show oder unbekanntem Status fragt die App vor Stoppen, Neustart und Beenden nach.
- Bei Ruhezustand wird die Überwachung unterbrochen. Nach dem Aufwecken auf aktuelle Messungen und Wiederverbindung achten. Die App überprüft Statusmeldungen des eigenen Servers. Ein Strich im Menü bedeutet, dass kein frischer Status vorliegt. Nach einem Absturz gibt es höchstens drei automatische Wiederanläufe pro manuellem Start.

## Daten, Update und Fehlerdiagnose

**Einstellungen → Daten → Datenordner** führt zu `~/Library/Application Support/StageWatch`. Dort liegen `stagewatch.sqlite`, die Startkonfiguration `launcher.json` und die Instanzsperre. Der App-Datenordner ist vom Entwicklungsbestand im Repository getrennt. Das Serverprotokoll unter `~/Library/Logs/StageWatch/server.log` rotiert mit höchstens zwei älteren Dateien. Keine Daten im App-Paket ablegen.

### Update der Menüleisten-App 1.0 oder einer Desktopversion

1. Im Wartungsfenster die Betriebsphasen und aktiven Produktionen prüfen. Die bestehende Freigabe zur Überwachung bleibt erhalten. Bei Bedarf vor dem Beenden pausieren. Unter **System → Sicherungen** als Administrator eine vollständige Sicherung erstellen und prüfen.
2. StageWatch über das Menüleistensymbol oder mit ⌘Q vollständig beenden. Das Schließen des Fensters lässt den Server standardmäßig weiterlaufen. Den vollständigen Datenordner und die bisherige App separat sichern.
3. Nur `/Applications/StageWatch.app` durch die neue App ersetzen. Datenbank, `launcher.json`, Schlüssel und Sicherungen bleiben außerhalb des Bundles. Die frühere 1.0 verwendet bereits Schema 4. Bei älteren unterstützten Beständen führt der Server die gesicherte Migration aus.
4. App starten und mit dem bisherigen Konto anmelden. Unter **Produktion → Produktionen** Bestand, Phase, Ziele und Freigabe prüfen. Eine vorhandene Produktion wie „Karneval 2027“ bleibt erhalten. Einen erneuten Import vermeiden. Erst nach frischen Befunden und Prüfung des Alarmausgangs für die Probe nutzen.

 Bei einer Wiederherstellung nur den zusammengehörigen, zur Version passenden Bestand bei gestopptem Server zurückspielen. Zugangsdaten und private Schlüssel getrennt schützen. Bei Startfehlern zunächst Port, verfügbare lokale IPv4, TLS-Dateien, freien Speicher und Serverprotokoll prüfen.

## Build für Entwicklung und CI

Auf dem Build-Mac werden Xcode mit Swift, SetFile und den Command Line Tools, ein arm64-Python 3.12 und Node 22 benötigt. Im Repository mit einer separaten virtuellen Umgebung ausführen.

```sh
python3.12 -m venv .venv/macos
source .venv/macos/bin/activate
python -m pip install -r macos/requirements-build.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m pytest -q
macos/build.sh
```

Der angezeigte neue Ordner unter `dist/` enthält `StageWatch.app`, ZIP, DMG, Prüfsummen, Versionshinweise und `Build.log`. Die App wird in ZIP und DMG verpackt, damit ausführbare Dateien und symbolische Links erhalten bleiben. Das Skript prüft Signatur, CoreMIDI-Selbsttest, Serverstart auf Loopback in einem temporären Verzeichnis, Dashboard, Portkonflikt, Instanzschutz, Neustart, Zugriffssperren, verdeckte WKWebView-Fenster, Wiederanlauf nach erzwungenem Testserverabbruch, DMG und Prüfsummen. Für den zusätzlichen Versionsvergleich `python -m bench.upgrade <neuer-StageWatchServer> --previous <alter-StageWatchServer>` mit den jeweiligen Dateien aus Contents/MacOS ausführen. Die Prüfung verwendet nur temporäre Bestände. Eine Sichtprüfung der Menüaktionen, Gatekeeper, Ruhezustand, Netzwerkwechsel und iPad-Verbindung bleibt Teil der manuellen Abnahme.

Der Workflow `.github/workflows/macos.yml` erstellt standardmäßig ein Testartefakt auf Apple Silicon. Kein automatischer Release. Für einen separat ausgelösten Lauf auf geprüftem Code optional `sign` mit den GitHub Secrets `MACOS_P12_BASE64`, `MACOS_P12_PASSWORD` und `MACOS_SIGN_IDENTITY` für eine Developer ID Application verwenden. `notarize` schließt das Signieren ein und benötigt zusätzlich `MACOS_APPLE_ID`, `MACOS_APP_PASSWORD` und `MACOS_TEAM_ID`. Nur bei bewusster Auswahl werden App und DMG bei Apple eingereicht. Den Signierungsweg und die Notarisierung vor Verteilung gesondert testen.
