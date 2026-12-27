# StageWatch auf dem Mac

## Installation

Der Testbuild benötigt einen Mac mit Apple Silicon und macOS 13 oder höher. Python, Node und npm sind auf dem Zielgerät entbehrlich. Der Build enthält den lokalen Server, das Dashboard und den CoreMIDI-Lesehelfer.

1. Im GitHub-Actions-Lauf **StageWatch macOS** das Artefakt **StageWatch-macOS-arm64** herunterladen und entpacken. Den tatsächlichen Signierungsstatus in `Release-Notes.md` prüfen. `SHA256SUMS` enthält die Prüfsummen von ZIP und DMG.
2. `StageWatch-macOS-arm64.dmg` öffnen und **StageWatch** in **Programme** ziehen. Alternativ die enthaltene ZIP entpacken und die App verschieben. Das Image auswerfen.
3. **StageWatch** aus Programme starten. Das Menü **SW** zeigt den Serverstatus und die Zahl offener Störungen. Das Dashboard öffnet sich beim ersten erfolgreichen Serverstart im Standardbrowser.
4. Am Mac zuerst lokal ein Administratorkonto mit sicherem Passwort anlegen. Nur danach bei Bedarf den LAN-Zugriff einrichten. Für ein iPad ein separates Konto mit möglichst eingeschränkter Rolle anlegen.

Der Standardbuild ist ad hoc signiert und nicht bei Apple notarisiert. Gatekeeper kann heruntergeladene Testpakete ablehnen. In diesem Fall einen vertrauenswürdig signierten und notarisierten Build verwenden. Keine Schutzmechanismen deaktivieren. Die App hat noch keine Freigabe für den Showbetrieb.

## Betrieb und iPad

- **SW → Servereinstellungen** zeigt standardmäßig `127.0.0.1` und Port `8765`. Der Port ist zwischen 1024 und 65535 wählbar. Bei einem Konflikt die vorhandene Instanz prüfen oder einen freien Port auswählen.
- Für das LAN die feste IPv4-Adresse des Techniknetzes, eine PEM-Zertifikatskette und den passenden unverschlüsselten privaten PEM-Schlüssel auf dem Mac wählen. Die Dateien lokal zugriffsgeschützt halten. Das Zertifikat muss für die LAN-IP gültig und auf den Clients vertrauenswürdig sein. Für den zusätzlichen lokalen HTTPS-Aufruf muss es auch `127.0.0.1` enthalten. Keine Zertifikatswarnungen ignorieren. Das Speichern startet den Server neu. Bei einem Neustart neu anmelden.
- Zugriffe werden nur auf den ausgewählten Adressen angeboten. Eine ungültige LAN-Konfiguration führt zum Abbruch. Für rein lokalen Betrieb im Menü wieder `127.0.0.1` auswählen. Bei Adressänderung nach einem Netzwerkwechsel die Einstellungen prüfen. Zugriff über lokales Netz und Firewall nur für das vorgesehene Techniknetz gestatten.
- Das iPad im Techniknetz verbinden, **SW → QR-Code für iPad** anzeigen, mit der Kamera scannen und im Browser anmelden. Der Code enthält nur die Adresse. Das Dashboard bleibt offline nutzbar, solange der Server über das lokale Netz erreichbar ist.
- **SW → Bei Anmeldung starten** ist optional. Gegebenenfalls die macOS-Anmeldeobjekte prüfen. **Diagnose exportieren** erfordert eine aktive Admin-Anmeldung im Standardbrowser. Bei aktiver Show oder unbekanntem Status fragt die App vor Stoppen, Neustart und Beenden nach.
- Bei Ruhezustand wird die Überwachung unterbrochen. Nach dem Aufwecken auf aktuelle Messungen und Wiederverbindung achten. Die App überprüft Statusmeldungen des eigenen Servers. Ein Strich im Menü bedeutet, dass kein frischer Status vorliegt. Nach einem Absturz gibt es höchstens drei automatische Wiederanläufe pro manuellem Start.

## Daten, Update und Fehlerdiagnose

**SW → Datenordner öffnen** führt zu `~/Library/Application Support/StageWatch`. Dort liegen `stagewatch.sqlite`, die Startkonfiguration `launcher.json` und die Instanzsperre. Der App-Datenordner ist vom Entwicklungsbestand im Repository getrennt. Das Serverprotokoll unter `~/Library/Logs/StageWatch/server.log` rotiert mit höchstens zwei älteren Dateien. Keine Daten im App-Paket ablegen.

Vor einem Update Server und App kontrolliert beenden. Den vollständigen Datenordner sichern, dann das App-Paket ersetzen. Bei einer Wiederherstellung nur den zusammengehörigen, zur Version passenden Bestand bei gestopptem Server zurückspielen. Zugangsdaten und private Schlüssel getrennt schützen. Bei Startfehlern zunächst Port, verfügbare lokale IPv4, TLS-Dateien, freien Speicher und Serverprotokoll prüfen.

## Build für Entwicklung und CI

Auf dem Build-Mac werden die Xcode Command Line Tools mit Swift, ein arm64-Python 3.12.12 und Node 22 benötigt. Im Repository mit einer separaten virtuellen Umgebung ausführen.

```sh
python3.12 -m venv .venv/macos
source .venv/macos/bin/activate
python -m pip install -r macos/requirements-build.txt
npm ci --prefix frontend
npm run build --prefix frontend
python -m pytest -q
macos/build.sh
```

Der angezeigte neue Ordner unter `dist/` enthält `StageWatch.app`, ZIP, DMG, Prüfsummen, Versionshinweise und `Build.log`. Die App wird in ZIP und DMG verpackt, damit ausführbare Dateien und symbolische Links erhalten bleiben. Das Skript prüft Signatur, CoreMIDI-Selbsttest, Serverstart auf Loopback in einem temporären Verzeichnis, Dashboard, Portkonflikt, Instanzschutz, Neustart, Zugriffssperren, DMG und Prüfsummen. Eine Sichtprüfung der Menüaktionen, Gatekeeper, Ruhezustand, Netzwerkwechsel und iPad-Verbindung bleibt Teil der manuellen Abnahme.

Der Workflow `.github/workflows/macos.yml` erstellt standardmäßig ein Testartefakt auf Apple Silicon. Kein automatischer Release. Für einen separat ausgelösten Lauf auf geprüftem Code optional `sign` mit den GitHub Secrets `MACOS_P12_BASE64`, `MACOS_P12_PASSWORD` und `MACOS_SIGN_IDENTITY` für eine Developer ID Application verwenden. `notarize` schließt das Signieren ein und benötigt zusätzlich `MACOS_APPLE_ID`, `MACOS_APP_PASSWORD` und `MACOS_TEAM_ID`. Nur bei bewusster Auswahl werden App und DMG bei Apple eingereicht. Den Signierungsweg und die Notarisierung vor Verteilung gesondert testen.
