Entwickle StageWatch zu einer eigenständigen macOS-Desktopanwendung weiter.

Arbeite auf Basis des aktuellsten Entwicklungsstands von StageWatch 1.0.0-rc.1 beziehungsweise dessen Nachfolgestand.

Prüfe insbesondere den Entwicklungsbranch development/1.0-rc, da der Hauptbranch möglicherweise noch einen älteren Entwicklungsstand enthält.

Lies vor Beginn AGENTS.md, README.md, CHANGELOG.md, die Architektur-Dokumentation und die vorhandenen Entwicklungsprotokolle.

## 1. Zielsetzung

StageWatch soll sich zukünftig auf dem Mac wie eine eigenständige professionelle Desktopanwendung bedienen lassen.

Beim Start über das Dock, den Programme-Ordner oder Launchpad soll sich direkt das StageWatch-Hauptfenster öffnen.

Ein separater Browser darf für die lokale Bedienung nicht mehr erforderlich sein.

Die bisherige Weboberfläche muss weiterhin für iPads und weitere autorisierte Netzwerkclients verfügbar bleiben.

Das bestehende Design gefällt mir bereits sehr gut und soll weitgehend erhalten bleiben.

Die beigefügte Designreferenz „Variante A“ ist die maßgebliche visuelle Orientierung.

## 2. Technische Architektur

Verwende eine native macOS-App mit Swift, AppKit beziehungsweise SwiftUI und WKWebView für die bestehende React-Oberfläche.

Die vorhandene Menüleisten-App soll entsprechend erweitert werden.

Behalte folgende Komponenten bei:
- Bestehendes Python/FastAPI-Backend
- Bestehendes React/TypeScript-Frontend
- Bestehende SQLite-Datenbank
- Geräteintegrationen
- WebSocket-Kommunikation
- Monitoring- und Alarmierungslogik
- Bestehende Netzwerkzugriffe
- Benutzerverwaltung
- Produktionskonfigurationen

Verwende eine gemeinsame Frontend-Codebasis für Desktop und Web.

Vermeide eine vollständige Neuentwicklung aller bestehenden Benutzeroberflächen in SwiftUI.

Ergänze native macOS-Funktionen dort, wo sie einen konkreten Mehrwert bieten.

Der lokale Webserver wird weiterhin automatisch durch die App verwaltet.

Alle notwendigen Bestandteile müssen im App-Bundle enthalten sein.

Es darf keine separate Installation von Python, Node.js oder npm erforderlich sein.

## 3. Designvorgaben

Orientiere dich eng an der beigefügten Designreferenz.

Das Design soll wie eine hochwertige professionelle Monitoring-Anwendung für Veranstaltungstechnik wirken.

Behalte die bestehende StageWatch-Designsprache bei.

Farbschema:
- Hintergrund: #0B0E13
- Panels: #131820
- Kopfbereich: #10141B
- Rahmenlinien: #272E38
- Primärtext: #EEF3FA
- Sekundärtext: #9AA7B8
- Akzentfarbe: #56DCCA
- Funktionsfähig: #4AD89B
- Warnung: #FFBD55
- Fehler: #FF686E
- Unbekannt: #96A2B3
- Wartung: #69AAFF

Weitere Designvorgaben:
- Durchgehendes Dark Theme
- Native macOS-Systemschrift
- Gut lesbare Typografie
- Tabellarische Ziffern für Messwerte
- Dezente Rahmenlinien
- Leicht abgerundete Ecken
- Gleichmäßige Abstände
- Kompakte Informationsdarstellung
- Einheitliche Outline-Icons
- Dezente Hover-Effekte
- Hoher Kontrast
- Keine übermäßigen Transparenzen
- Keine auffälligen Farbverläufe
- Keine unnötigen Glow-Effekte
- Keine dekorativen Animationen
- Keine permanente linke Seitenleiste

Die Anwendung soll auch in einer dunklen FOH-Umgebung angenehm und aus größerer Entfernung gut ablesbar sein.

## 4. Native Fensterarchitektur

Implementiere ein eigenständiges macOS-Hauptfenster.

Eigenschaften:
- Native rote, gelbe und grüne Fensterbuttons
- Schlanke dunkle Titelleiste
- Frei skalierbares Fenster
- Nativer macOS-Vollbildmodus
- Unterstützung von Mission Control
- Unterstützung mehrerer Monitore
- Speicherung von Fenstergröße und Position
- Wiederherstellung beim nächsten Start
- Unterstützung von Retina-Displays

Keine sichtbaren Browserbestandteile:
- Keine Adressleiste
- Keine Browser-Tabs
- Keine Browser-Navigation
- Keine Browser-Toolbar
- Keine sichtbaren localhost-Adressen

Verhindere unbeabsichtigte Seitennavigation und horizontale Navigationsgesten innerhalb der eingebetteten Oberfläche.

Externe Dokumentationslinks sollen bei Bedarf im Standardbrowser geöffnet werden.

Die Fensterdarstellung muss optisch mit dem bisherigen StageWatch-Design harmonieren.

## 5. Horizontale Hauptnavigation

Behalte die horizontale Navigation entsprechend der Designreferenz bei.

Links:
- StageWatch-Logo als türkisfarbene Signalkurve
- Schriftzug StageWatch

Mittig:
- Übersicht
- Monitoring
- Produktion
- System

Rechts:
- Verbindungsindikator
- Text zum Verbindungsstatus
- Zugriff auf Benachrichtigungen
- Vollbildfunktion
- Benutzer- beziehungsweise Einstellungsmenü

Der aktive Navigationsbereich wird durch eine türkise Unterstreichung hervorgehoben.

Unterseiten sollen über übersichtliche Dropdown-Menüs oder eine kontextabhängige zweite horizontale Navigation erreichbar sein.

Vorgesehene Struktur:

ÜBERSICHT
- Dashboard
- Systemcheck
- Störungen
- Ereignisprotokoll

MONITORING
- Systemperformance
- Netzwerk
- Netzwerktopologie
- Recording
- Video und NDI
- Audio und Funk
- Licht und Timecode
- Signalwege

PRODUKTION
- Produktionen
- Geräte
- Betriebsphasen
- Erwartungsmatrix
- Checklisten
- Netzwerke
- Integrationen

SYSTEM
- Einstellungen
- Benutzerverwaltung
- Sicherungen
- Diagnose
- Über StageWatch

Bereits vorhandene Funktionen dürfen durch die neue Navigation nicht verloren gehen.

## 6. Dashboard entsprechend der Designreferenz

Überarbeite das Standarddashboard entsprechend der beigefügten Variante A.

### Kopfbereich

Links:
- Große Überschrift „Dashboard“

Rechts:
- Produktionsauswahl
- Aktuelle Betriebsphase als farbiger Button
- Aktuelle Uhrzeit einschließlich Sekunden

Die aktive Betriebsphase muss unmittelbar geändert werden können.

### Erste Reihe – Statusübersicht

Vier gleichmäßig breite Statuskarten:

1. Online
   - Grünes Geräte-Icon
   - Große grüne Anzahl

2. Warnungen
   - Gelbes Warnsymbol
   - Große gelbe Anzahl

3. Fehler
   - Rotes Fehlersymbol
   - Große rote Anzahl

4. Gesamt
   - Neutrales Ebenen-Icon
   - Gesamtzahl der überwachten Objekte

Die Karten sollen einen einheitlichen dunklen Hintergrund besitzen.

Farbe primär für Icons, Zahlen und Statusinformationen verwenden.

Beim Anklicken einer Karte wird die Geräteübersicht entsprechend gefiltert.

Keine Doppelzählung uneindeutiger Gerätezustände.

### Zweite Reihe – Geräte und Showbetrieb

Linker Bereich, ungefähr zwei Drittel der Breite:

Geräteübersicht als kompakte Tabelle mit:
- Geräteicon
- Gerätename
- Statuspunkt
- Statusbezeichnung
- Wichtigstem aktuellen Messwert
- Optionaler Störungsinformation

Beispielgeräte:
- Haupt-Mac
- grandMA3 onPC
- QLab
- ATEM SDI Pro ISO
- Shure QLXD
- Switch FOH

Kritische Geräte sollen bei entsprechender Einstellung automatisch nach oben sortiert werden.

Rechter Bereich, ungefähr ein Drittel der Breite:

Widget Recording:
- Sony Kamera 1
- Sony Kamera 2
- ATEM ISO
- Roter Aufnahmeindikator
- Tatsächlicher Aufnahmezustand
- Laufende Aufnahmezeit

Darunter Widget Timecode:
- Große digitale Timecode-Anzeige
- HH:MM:SS:FF
- Aktive Quelle
- Framerate
- Empfangsstatus

Timecode-Ziffern müssen auch aus größerer Entfernung gut erkennbar sein.

### Dritte Reihe – Performance

Zwei gleich breite Diagramme.

Links:
- CPU-Auslastung
- Aktueller Prozentwert in Türkis
- Türkises Liniendiagramm
- Dezente Flächenfüllung
- Zeitachse und Prozentachse

Rechts:
- Netzwerkdurchsatz
- Aktueller Durchsatz in Blau
- Blaues Liniendiagramm
- Optional getrennte RX- und TX-Kurven
- Zeitachse und Mbit/s-Achse

Alle dargestellten Werte müssen aus dem echten Monitoring stammen.

Beispieldaten dürfen ausschließlich im Demo-Modus erscheinen.

## 7. Individuelle Dashboard-Konfiguration

Erhalte und verbessere das bestehende Widget-System.

Das beschriebene Dashboard ist das Standardlayout.

Der Benutzer muss weiterhin:
- Widgets hinzufügen
- Widgets entfernen
- Widgets verschieben
- Größen verändern
- Layouts speichern
- Layouts duplizieren
- Layouts zurücksetzen
- Layouts sperren

können.

Ergänze eine komfortable Layoutbearbeitung mit sichtbarem Bearbeitungsmodus.

Im normalen Showbetrieb dürfen Widgets nicht versehentlich verschoben werden.

## 8. Mehrfensterbetrieb

Implementiere die Möglichkeit, einzelne Monitoring-Seiten als eigenständige native Fenster zu öffnen.

Beispielsweise:
- Dashboard
- Recording
- Netzwerk
- Timecode
- Funkübersicht
- Systemperformance
- Störungen
- Einzelne Dashboard-Layouts

Dafür soll jede geeignete Unterseite eine Funktion „In neuem Fenster öffnen“ erhalten.

Alle Fenster nutzen dieselbe Backend-Instanz und dieselben Produktionsdaten.

Keine mehrfach gestarteten Monitoring-Prozesse oder Geräteabfragen.

Jedes Fenster soll unabhängig:
- Positioniert werden können
- Auf einen anderen Monitor verschoben werden können
- In Vollbild wechseln können
- Eine eigene Ansicht besitzen
- Eine eigene Layoutkonfiguration besitzen
- Optional dauerhaft im Vordergrund bleiben können

Fensterpositionen und Ansichten sollen beim nächsten Start wiederhergestellt werden können.

Berücksichtige zwischenzeitlich entfernte externe Monitore.

Kein Fenster darf dauerhaft außerhalb der sichtbaren Bildschirmfläche geöffnet werden.

## 9. Native macOS-Menüleiste

Implementiere eine vollständige native Menüstruktur.

STAGEWATCH
- Über StageWatch
- Einstellungen
- StageWatch ausblenden
- StageWatch beenden

DATEI
- Neue Produktion
- Produktion öffnen
- Importieren
- Exportieren
- Sicherung erstellen

ANSICHT
- Dashboard
- Monitoring-Modus
- Vollbild
- Neues Fenster
- Layout bearbeiten
- Layout sperren

MONITORING
- Systemcheck starten
- Störungen anzeigen
- Alarmtest
- Betriebsphase auswählen

FENSTER
- Minimieren
- Alle Fenster nach vorne
- Übersicht offener Fenster

HILFE
- Benutzerhandbuch
- Diagnoseexport
- Versionsinformationen

Implementiere sinnvolle native Tastaturkurzbefehle:
- CMD + N für neues Fenster
- CMD + W für Fenster schließen
- CMD + , für Einstellungen
- CMD + Q für Beenden
- CTRL + CMD + F für Vollbild
- CMD + 1 bis CMD + 4 für Hauptbereiche

Vermeide Konflikte mit systemweiten und produktiven Anwendungen.

Keine globalen Tastaturkürzel ohne ausdrückliche Aktivierung.

## 10. Menüleistenstatus

Erhalte die bestehende Menüleistenfunktion und erweitere sie.

Das Menüleistensymbol soll den aktuellen Gesamtzustand widerspiegeln.

Optional konfigurierbare Anzeige:
- Gesamtstatus
- Anzahl Warnungen
- Anzahl kritischer Fehler
- Recording-Status
- Aktive Betriebsphase

Beispiel:
Grüner Statuspunkt | 46 Geräte | 2 Warnungen | REC 3/3

Beim Anklicken öffnet sich ein natives Popover mit:
- Aktueller Produktion
- Betriebsphase
- Gesamtstatus
- Offenen kritischen Fehlern
- Recording-Zusammenfassung
- Serverstatus
- Dashboard öffnen
- Monitoring-Fenster öffnen
- Einstellungen
- Diagnose

Die Anzeige muss auch bei geschlossenen Hauptfenstern aktuell bleiben.

## 11. Native Alarmierung

Integriere das bestehende StageWatch-Alarmsystem in die macOS-App.

Ergänze:
- Native macOS-Benachrichtigungen
- Dock-Badge für offene kritische Störungen
- Zustandsabhängiges Menüleistensymbol
- Optionale Aufmerksamkeit über das Dock
- Anklickbare Benachrichtigungen mit direktem Sprung zur Störung

Erhalte die bereits vorhandenen:
- Großen Alarmdialoge
- Visuellen Warnungen
- Alarmtöne
- Quittierungen
- Eskalationen
- Alarmverzögerungen
- Testalarme

Verhindere doppelte akustische Alarmierung bei mehreren geöffneten Fenstern.

Es darf nur eine zentrale lokale Alarmtoninstanz existieren.

StageWatch darf während einer laufenden Show niemals ungefragt den Fokus von QLab, grandMA3, Companion oder anderen Anwendungen übernehmen.

Kein automatisches Öffnen eines Fensters über einer produktiven Videoausgabe.

Keine automatischen Vollbildwechsel.

Native Benachrichtigungen und akustische Ausgabe müssen individuell deaktivierbar sein.

## 12. Verhalten beim Starten und Beenden

Beim Start:
- Native Anwendung öffnen
- Überprüfen, ob bereits eine Instanz läuft
- Backend kontrolliert starten
- Datenbank prüfen
- Bestehende Konfiguration laden
- Hauptfenster öffnen
- Letzte Produktion wiederherstellen
- Verbindungsstatus anzeigen

Erstelle einen dezenten Startbildschirm mit StageWatch-Logo und tatsächlichem Initialisierungsstatus.

Beim Schließen des letzten Fensters soll die Anwendung optional im Hintergrund weiterlaufen.

Die Überwachung und der iPad-Zugriff müssen dabei erhalten bleiben.

Beim erneuten Klick auf das Dock-Icon öffnet sich das Hauptfenster wieder.

Beim vollständigen Beenden:
- Während einer aktiven Show Sicherheitsabfrage anzeigen
- Monitoring kontrolliert beenden
- Datenbank sauber schließen
- Backend-Prozesse beenden
- Keine verwaisten Prozesse zurücklassen

## 13. App-Einstellungen

Erstelle ein übersichtliches macOS-Einstellungsfenster mit folgenden Kategorien:

ALLGEMEIN
- Automatisch bei Anmeldung starten
- Hauptfenster beim Start öffnen
- Letzte Produktion laden
- Fenster wiederherstellen
- Beim Schließen im Hintergrund weiterlaufen

DARSTELLUNG
- UI-Skalierung
- Schriftgröße
- Informationsdichte
- Animationen
- Diagrammzeiträume
- Menüleistenanzeige

ALARMIERUNG
- Native Benachrichtigungen
- Alarmton
- Lautstärke
- Visuelle Intensität
- Alarmwiederholungen
- Alarmtest

NETZWERK
- Lokaler Serverport
- Netzwerkzugriff
- Aktive Interfaces
- TLS-Konfiguration
- iPad-Zugriff
- QR-Code

DATEN
- Datenbankpfad
- Sicherungen
- Historienaufbewahrung
- Diagnoseexport

ERWEITERT
- Logging
- Ressourcenverbrauch
- Backend-Status
- Migration und Wiederherstellung

Erhalte bereits vorhandene Einstellungen und vermeide doppelte, widersprüchliche Konfigurationsmöglichkeiten.

## 14. iPad und Weboberfläche

Die vorhandene Webanwendung bleibt vollständig erhalten.

Der Zugriff über iPad und weitere Browser soll weiterhin funktionieren.

Desktop und Web verwenden dieselben:
- Produktionsdaten
- Geräte
- Benutzer
- Betriebsphasen
- Alarmzustände
- Monitoring-Ergebnisse
- Layoutdefinitionen

Die native Mac-App darf nicht erforderlich sein, um bereits autorisierte Browserfunktionen innerhalb eines laufenden Servers zu bedienen.

Nutze eine saubere Trennung zwischen:
- Gemeinsamem Frontend
- Desktop-spezifischen Funktionen
- Browser-spezifischen Funktionen

Die eingebettete WKWebView darf ausschließlich vertrauenswürdige lokale StageWatch-Inhalte mit Zugriff auf native Funktionen erhalten.

Native JavaScript-Bridges auf minimal erforderliche Funktionen beschränken.

Keine beliebige Shell-Ausführung über die Weboberfläche.

## 15. App-Icon

Erstelle ein professionelles eigenständiges StageWatch-App-Icon.

Gestaltung:
- Dunkler Hintergrund passend zum Dashboard
- Türkisfarbene stilisierte Signalkurve
- Klare, einfache Form
- Auch in kleinen Größen gut erkennbar
- Hochwertige macOS-Optik
- Keine Schrift
- Keine unnötigen Details

Erstelle alle erforderlichen Icon-Größen und integriere das Icon in:
- App-Bundle
- Dock
- Menüleiste als angepasste Template-Version
- DMG
- Startbildschirm
- Über-StageWatch-Dialog

## 16. Performance und Stabilität

Der Haupt-Mac führt gleichzeitig QLab, NDI-Multiview, Companion, Wireless Workbench, SuperTimeCode Converter und Show-Timer aus.

Die Desktop-App muss ressourcenschonend bleiben.

Achte insbesondere auf:
- Keine mehrfachen Backend-Instanzen
- Keine mehrfachen Geräteabfragen
- Keine unnötigen WebSocket-Verbindungen
- Begrenzte Aktualisierungsraten von Diagrammen
- Keine unkontrolliert wachsenden Speicherbelegungen
- Reduzierte Renderinglast bei minimierten Fenstern
- Wiederherstellung nach WKWebView-Prozessabstürzen
- Zuverlässigen Weiterbetrieb der serverseitigen Überwachung
- Wiederverbindung nach Sleep und Wake
- Monitorwechsel
- Netzwerkwechsel

Das Minimieren oder Schließen eines Fensters darf die eigentliche Geräteüberwachung nicht unterbrechen.

## 17. Tests und visuelle Kontrolle

Führe zusätzlich zu den bisherigen Tests folgende Prüfungen durch:

- Erstinstallation
- Update einer vorhandenen Installation
- Migration bestehender Daten
- Start ohne Internet
- Start ohne verfügbares Produktionsnetzwerk
- Wiederholter App-Start
- Mehrfensterbetrieb
- Schließen und erneutes Öffnen
- Vollbildmodus
- Externer Monitor
- Alarmierung bei minimiertem Fenster
- Gleichzeitiger iPad-Zugriff
- Ausfall des lokalen Backends
- Wiederherstellung der Verbindung
- Kontrolliertes Beenden
- Erneuter Start nach Absturz

Prüfe die Darstellung mindestens für:
- MacBook Pro 14 Zoll
- MacBook Pro 16 Zoll
- 1920 × 1080
- 2560 × 1440
- 3840 × 2160
- iPad Querformat

Erstelle echte Screenshots der implementierten Oberfläche mit Demo-Daten, soweit die Entwicklungsumgebung dies ermöglicht.

Vergleiche die Darstellung mit der beigefügten Designreferenz.

Prüfe insbesondere:
- Abstände
- Schriftgrößen
- Farbgebung
- Diagramme
- Kartenproportionen
- Tabellen
- Navigation
- Skalierung

Korrigiere erkennbare Abweichungen eigenständig.

Kennzeichne Browser-Screenshots und native macOS-Screenshots eindeutig und verwende keine generierten Mockups als Nachweis der tatsächlichen Implementierung.

## 18. Build und Bereitstellung

Erweitere den vorhandenen GitHub-Actions-Workflow für die neue Desktop-App.

Zielplattform:
- macOS
- Apple Silicon
- arm64
- MacBook Pro M3 Max

Erstelle:
- StageWatch.app
- StageWatch-macOS-arm64.dmg
- ZIP-Alternative
- SHA-256-Prüfsummen
- Release Notes
- Installationsanleitung
- Update-Anleitung

Prüfe das erzeugte App-Bundle einschließlich aller Backend-Abhängigkeiten und Frontend-Ressourcen.

Erhalte die vorhandene lokale Signierung und bereite weiterhin die optionale Apple-Developer-Signierung und Notarisierung vor.

Bestehende Produktionsdaten dürfen bei einem Update nicht überschrieben werden.

## 19. Abschluss und Arbeitsweise

Arbeite eigenständig und vollständig bis zu einem installierbaren Entwicklungsstand.

Stelle nur Rückfragen, wenn zwingend notwendige Informationen fehlen, die nicht sinnvoll durch technische Standardentscheidungen ersetzt werden können.

Erstelle einen eigenen Entwicklungsbranch auf Basis des neuesten vollständigen StageWatch-Entwicklungsstands.

Verändere keine anderen Repositories.

Erhalte alle bisherigen Monitoring-Funktionen.

Dokumentiere die Weiterentwicklung als Version 1.1.0-rc.1, sofern dies zur aktuellen Versionshistorie passt.

Aktualisiere:
- README.md
- CHANGELOG.md
- AGENTS.md
- IMPLEMENTATION_STATUS.md
- RESUME.md
- Architektur-Dokumentation
- Benutzerhandbuch
- Installationsanleitung

Führe alle verfügbaren Tests, Builds und GitHub-Actions-Prüfungen durch.

Behebe auftretende Fehler selbstständig.

Erstelle einen Pull Request mit einer Zusammenfassung der Änderungen und stelle das DMG über GitHub Actions zur Verfügung.

Keine automatische Veröffentlichung eines öffentlichen Releases und keine automatische Zusammenführung in main.

Schließe mit einem vollständigen Bericht ab, einschließlich:
- Implementierter Desktop-Funktionen
- Screenshots
- Testergebnissen
- Build-Artefakten
- Bekannten Einschränkungen
- Ausstehenden Tests auf echter Hardware

Beginne unmittelbar mit der Umsetzung und beschränke dich nicht auf eine Architekturplanung.