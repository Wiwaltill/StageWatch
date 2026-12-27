# StageWatch 1.1.0-rc.1 für macOS

Stand der Entwicklung vom 27. Dezember 2026. Der [Entwurf PR 2](https://github.com/Wiwaltill/StageWatch/pull/2) basiert auf `development/1.0-rc` bei 0c22b5d. Die Installation auf dem Show-Mac und ihre Daten wurden während der Entwicklung nicht geändert. Die folgenden Tests liefen in eigenen Verzeichnissen ohne Zugriff auf produktive Geräte. Eine Freigabe für eine Vorstellung steht aus.

[Auftrag](DESKTOP_DEVELOPMENT_TASK.md) · [Installation und Update](INSTALLATION_MACOS.md) · [Handbuch](BENUTZERANLEITUNG.md) · [Architektur](ARCHITEKTUR.md) · [Fortsetzung](RESUME.md)

## Paket und GitHub Actions

Der Paketstand ist [7ac15ab](https://github.com/Wiwaltill/StageWatch/commit/7ac15ab). Die anschließenden Änderungen betreffen Übergabe, Testaufnahmen und Dokumentation. Der [Mac-Workflow](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622) hat die App, DMG, ZIP, SHA256SUMS und Versionshinweise als [StageWatch-macOS-arm64](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622/artifacts/18005407574) bereitgestellt. Für den Download ist die Anmeldung bei GitHub erforderlich. Nach Ablauf der Artefaktaufbewahrung lässt sich der Workflow auf dem Entwicklungsbranch erneut auslösen.

[Push-Prüfung](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315684) · [PR-Prüfung](https://github.com/Wiwaltill/StageWatch/actions/runs/52183319787) · [Bildarchiv macOS](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622/artifacts/18005242969) · [Bildarchiv Browser](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315684/artifacts/18004303257)

Die lokale Ausgabe liegt im ignorierten Verzeichnis `dist/StageWatch-1.1.0-rc.1`. Das fertige Image wurde schreibgeschützt eingehängt, die ZIP separat entpackt und beide App-Signaturen geprüft. Die drei arm64-Programme und das Handbuch stimmen mit der gebauten App überein. Das DMG enthält den Programme-Link und das markierte Volume-Icon. Die lokalen SHA-256-Werte lauten wie folgt.

```text
83aada9e35b4406b63d374a4b0ff527f84c5c2f2247253fbde0c9d74c95a812d  StageWatch-macOS-arm64.dmg
99f226ff4f43bafe397f116ed6909f6ba620527ac3eebf548a6cc40ee9e0bd58  StageWatch-macOS-arm64.zip
```

Für den unabhängig erstellten GitHub-Build die Datei `SHA256SUMS` aus demselben Artefakt nutzen.

## Bedienung und Technik

- AppKit öffnet nach dem Start aus dem Dock ein eigenes Fenster. Der Startbildschirm wartet auf den verwalteten Server. Bei geschlossenen Fenstern bleiben Überwachung und die konfigurierten Netzwerkzugänge im Standardbetrieb erreichbar. Beim Beenden gilt der Schutz für laufende Shows.
- Die WKWebViews verwenden das gemeinsame React-Frontend. Fenster teilen die Anmeldung, besitzen eigene Ansichten, Layoutauswahl sowie Bildschirmpositionen und unterstützen unter anderem ⌘N, ⌘W, ⌘1 bis ⌘4, ⌃⌘F und schwebende Darstellung. Das Fenstermenü zeigt die geöffneten Ansichten. Die native Brücke akzeptiert nur den lokalen Hauptframe der verwalteten Instanz und festgelegte Aktionen.
- Das Standarddashboard kombiniert vier Statusfilter, Gerätetabelle, Recording, Timecode und Verlaufskurven. Die Geräteansicht behält technische Ebenen, Filter und Abhängigkeiten. Die Betriebsphase lässt sich über den farbigen Phasennamen mit Vorschau wechseln. Über das Layoutsymbol lassen sich weiterhin eigene Ansichten bearbeiten und sperren.
- Ein AppKit-Popover zeigt Server, Phase, Aufnahmebedarf und kritische Störungen. Die App unterstützt stille Mitteilungen, angeklickte Störungsziele und eine zentrale Tonausgabe. Ton, Mitteilungen und Dock-Aufmerksamkeit sind anfangs aus. Für diese Tests wurde kein Signal auf den Audioausgang gelegt.
- Die Einstellungen unter ⌘, betreffen Start, Darstellung, Alarmierung, Netzwerk, Daten und erweiterten Betrieb. Benutzer- und Sicherungsaktionen bleiben an die Serverrollen gebunden. Die Aufbewahrungseinstellung betrifft ausschließlich die komprimierte Historie der Systemmessungen im Arbeitsspeicher. Produktionsdaten, Vorfälle und Prüfläufe bleiben im bestehenden Schema 4.
- Backend, Frontend, CoreMIDI-Helfer, Icon und Handbuch sind im App-Paket enthalten. Das lokale Paket ist ad hoc signiert. Für die Apple-Notarisierung werden die hinterlegten optionalen Signierungsschritte und eigene Zertifikate benötigt.

## Tatsächliche Aufnahmen

Die Bilder stammen aus separaten Testläufen. Die Demo „Winter Open Air 2027“ enthält 16 simulierte Geräte. Abweichende Zahlen und Uhrzeiten zwischen den Ansichten ergeben sich aus der laufenden Simulation. Die Präsentation des AppKit-Popovers verwendet einen gezielten Testfall. Es wurden keine Bühnensteuerungen bedient und keine Mockups als Nachweis erstellt.

### macOS · eingebetteter WebKit-Inhalt

![WKWebView auf macOS mit Demo und zwei Diagrammen](screenshots/1.1/WKWebView-Dashboard-1512x982.png)

Die WKWebView nimmt den Inhalt mit `takeSnapshot` auf. Die native Titelleiste, Menüleiste des Betriebssystems und fremde Fenster werden dabei nicht erfasst. Der Test lässt die Fenster unsichtbar und simuliert die Sichtbarkeit des Dokuments für die Diagrammabfragen. [WKWebView mit lokalem Alarmtest](screenshots/1.1/WKWebView-Testalarm-1512x982.png) · [AppKit-Statusansicht mit synthetischen Testdaten](screenshots/1.1/AppKit-Menueleiste.png)

### Browser · Chrome

![Zweiter Touch-Client mit Anzeigerolle in Chrome bei 1180 × 820](screenshots/1.1/Browser-Touch-1180x820.png)

[Chrome bei 1512 × 982](screenshots/1.1/Browser-Dashboard-1512x982.png) · [Chrome bei 3840 × 2160](screenshots/1.1/Browser-Dashboard-3840x2160.png)

Die Kontrolle mit der gelieferten Variante A umfasste Kartenhöhe und Abstände, annähernd zwei Drittel Tabellenbreite, digitale Ziffern, Trennlinien, Farben und Kurvenachsen. Die Navigation bei 1180 Pixeln, der verfügbare Platz bei Alarmhinweisen und das Höhenverhalten beim Wechsel zu 4K wurden nach dem ersten Vergleich angepasst. Die zusätzlichen Symbole und der Demo-Hinweis erlauben die Bedienung und kennzeichnen simulierte Daten.

## Prüfprotokoll

| Prüfung | Umfang und Ergebnis |
| --- | --- |
| Python und Frontend | 122 Tests mit Python 3.12.12 bestanden. Typprüfung und Produktionsbuild mit Node 22.17.0 bestanden. |
| Desktop-Browser | 1512 × 982, 1728 × 1117, 1920 × 1080, 2560 × 1440, 3840 × 2160 und 1440 × 900. Zusätzlich 1180 × 820, 820 × 1180 und 390 × 844. Alle Menüziele bei drei Größen, Widget-Speicherung, Vorlagenentwurf, Filter und Ausfall des Servers geprüft. |
| Zweiter Arbeitsplatz | Separater Touch-Browser mit Anzeigerolle hat parallel zum Administrator den Layoutwechsel empfangen. Er besitzt keine native Brücke und keine Bearbeitungsleiste. |
| AppKit und WebKit | Verdeckter Test mit sechs Fenstergrößen einschließlich beider MacBook-Viewports. Anmeldung, fremde Navigation blockieren, Skalierung, Layoutbearbeitung, Testalarm, zwei Fenster, schwebende Ebene, Schließen, Geometrie, Wiederöffnung und Serverneustart mit gemeinsamer Wiederanmeldung bestanden. |
| Update | In einem temporären Verzeichnis erzeugte der gebündelte 1.0-Server ein eigenes Konto und die Karneval-Vorlage unter neutralem Testnamen. Der neue Launcher mit 1.1-Server behielt Konto, Startkonfiguration und 46 Gerätekonfigurationen im Entwurf. Integritätsprüfung bestanden. Ältere Schemamigrationen decken die Python-Tests ab. |
| Ausfälle | Der Lebenszyklustest beendet absichtlich nur seinen eigenen Testserver abrupt, überprüft die neue Prozess-ID und Anmeldung, beendet die App kontrolliert und prüft das Prozessende. Minimieren, Aufwachen und WebKit-Abbruch wurden über Delegate-Ereignisse simuliert. |
| Status und Alarm | Verdeckte AppKit-Steuerelemente, Statusfarben, Badge-Berechnung, Alarmplanung, Eskalation, Wiederholung und Offline-Fall geprüft. Keine echten Benachrichtigungen oder Audioausgabe. |
| Last | Drei Chrome-Kontexte bei 50, 100, 250 und 500 simulierten Objekten, jeweils 30 Sekunden und ein zusätzlicher Lauf bei 250 Objekten über 120 Sekunden. Keine JavaScript-Fehler. [Messwerte und Grenzen](LASTTEST.md). |

### Korrekturen und Reproduktion

Beim ersten lokalen Paketlauf war die Reihenfolge der Architekturprüfung mit `lipo` falsch. Im echten Lebenszyklustest blieb beim Beenden die Prozessrückmeldung in der modalen AppKit-Schleife aus. Jetzt wird sie auch in diesem Modus zugestellt. Das ursprünglich am Quellordner gesetzte Icon-Attribut fehlte auf dem gemounteten Image. Der Paketlauf setzt es am beschreibbaren Volume und prüft es am komprimierten DMG. Die erste [Push-Prüfung](https://github.com/Wiwaltill/StageWatch/actions/runs/52182220929) erkannte sporadisch eine abgeschnittene Kurve beim Wechsel auf 4K. Der Browser berechnet die Höhe jetzt im selben Layoutdurchlauf und der Test wartet zwei Frames vor der Messung. Die jeweils nächsten Prüfungen bestanden. Frühe in der Warteschlange stehende Mac-Läufe wurden durch neuere Commits abgelöst.

Zur Reproduktion den [Build](INSTALLATION_MACOS.md), die [Browserprüfung](MONITOR.md) und die [Lastprüfung](LASTTEST.md) verwenden. Der Mac-Build legt Aufnahmen unter `dist/macos.*/native` ab. Der CI-Test für die Datenübernahme startet mit dem eben erstellten Paket als Ausgangsstand. Für die echte Versionsgrenze wurde lokal zusätzlich die Option `--previous` verwendet.

## Ausstehende Abnahme

Die lokale Prüfung lief auf einem Apple-Silicon-Mac mit Loopback-Server ohne benötigtes Produktionsnetz. Internet, WLAN, Lautsprecher und Bildschirme des produktiven Arbeitsplatzes wurden nicht umgeschaltet. Noch zu prüfen sind eine physisch netzgetrennte Erstinstallation, Gatekeeper und Anmeldeobjekte, das älteste Zielsystem macOS 13, der tatsächliche M3-Max-Aufbau mit parallelen Showanwendungen, Fokus und Mission Control, echtes Vollbild, Abziehen eines Displays, Schlafzustand, Systemdialoge, Speichern von Downloads, Notfallbeenden während einer Show, Mitteilungszustellung, Audio-Routing und iPad über TLS mit WLAN-Wechsel. Eine mehrstündige Messung, Geräteabnahme und Generalprobe bleiben offen. [Prüfliste H3](HARDWARE_VALIDATION.md)
