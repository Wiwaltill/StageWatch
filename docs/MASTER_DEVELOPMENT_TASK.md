# STAGEWATCH – MASTER DEVELOPMENT TASK V0.4.0 BIS V1.0.0

Repository:
https://github.com/Wiwaltill/StageWatch

Du übernimmst die vollständige Weiterentwicklung von StageWatch vom aktuellen Entwicklungsstand bis zu einem möglichst vollständigen, stabilen und installierbaren Release-Kandidaten für Version 1.0.0.

Es handelt sich um einen umfangreichen, zusammenhängenden Entwicklungsauftrag, der möglichst autonom in einer langen Arbeitsphase abgearbeitet werden soll.

Der Benutzer möchte während der Entwicklung nicht dauerhaft anwesend sein.

Arbeite strukturiert, eigenständig und versionsweise, ohne nach jedem Entwicklungsschritt auf eine weitere Aufforderung zu warten.

============================================================
0. AUTONOMIE UND ARBEITSWEISE
============================================================

Lies vor Beginn der Implementierung vollständig:

- AGENTS.md
- README.md
- CHANGELOG.md
- Bestehende Architektur-Dokumentation
- Benutzeranleitung
- Entwicklungsroadmap
- Bestehende Datenbankmigrationen
- Frontend und Backend
- Bestehende Tests
- GitHub Actions Workflows
- Bestehende Issues und offene Entwicklungsaufgaben, soweit zugänglich

Ermittle den tatsächlich aktuellen Entwicklungsstand.

Die beschriebenen Versionsnummern sind Arbeitspakete. Falls der aktuelle Entwicklungsstand bereits Teile davon enthält, übernimm und verbessere diese, ohne bestehende Funktionen unnötig neu zu entwickeln.

## Einmalige Klärungsphase

Prüfe zu Beginn den gesamten nachfolgenden Entwicklungsauftrag.

Falls tatsächlich zwingend erforderliche Informationen fehlen, stelle sämtliche notwendigen Rückfragen gesammelt in einer einzigen Nachricht vor Beginn der davon abhängigen Arbeiten.

Frage ausschließlich nach Informationen, die nicht sinnvoll durch konfigurierbare Werte, vorhandene Dokumentation, Repository-Analyse oder technisch vernünftige Standardentscheidungen ersetzt werden können.

Frage insbesondere nicht nach:
- IP-Adressen
- VLAN-IDs
- Portbelegungen
- Gerätenamen
- Passwörtern
- Zugangsdaten
- Seriennummern
- Individuellen Grenzwerten
- Exakten Auflösungen oder Monitorgrößen
- Der Zustimmung zu einzelnen Entwicklungsphasen
- Routineentscheidungen zur Implementierung

Diese Informationen werden später über die Benutzeroberfläche konfiguriert.

Falls keine zwingenden Rückfragen bestehen, beginne sofort selbstständig mit der Umsetzung.

## Autonome Durchführung

- Arbeite alle Entwicklungspakete in sinnvoller Reihenfolge ab.
- Warte nach einzelnen Versionen nicht auf eine Bestätigung.
- Triff gewöhnliche technische Entscheidungen eigenständig.
- Dokumentiere relevante Architekturentscheidungen.
- Entwickle echte Funktionalität anstelle rein visueller Platzhalter.
- Teste jede abgeschlossene Entwicklungsphase.
- Behebe gefundene Fehler selbstständig.
- Führe Regressionstests durch.
- Aktualisiere fortlaufend die Dokumentation.
- Erstelle sinnvolle, logisch getrennte Git-Commits.
- Nutze die im Projekt vorhandenen GitHub- und CI-Möglichkeiten.
- Verwende einen eigenen Entwicklungsbranch.
- Pushe die Entwicklungsschritte, soweit die vorhandenen Berechtigungen dies ermöglichen.
- Vermeide Force-Pushes und das Überschreiben fremder Änderungen.
- Erstelle abschließend einen zusammenhängenden Pull Request, sofern möglich.
- Keine automatische Veröffentlichung eines öffentlichen Releases.
- Keine Änderungen an anderen GitHub-Repositories.

Erstelle zu Beginn folgende Arbeitsdokumente beziehungsweise erweitere vorhandene gleichwertige Dokumente:

docs/DEVELOPMENT_PLAN.md
docs/IMPLEMENTATION_STATUS.md
docs/HARDWARE_VALIDATION.md
docs/KNOWN_LIMITATIONS.md
docs/ARCHITECTURE_DECISIONS.md

Verwende IMPLEMENTATION_STATUS.md als dauerhaftes Fortschrittsprotokoll mit den Zuständen:

- Offen
- In Bearbeitung
- Implementiert
- Automatisch getestet
- Hardwaretest ausstehend
- Blockiert
- Abgeschlossen

Aktualisiere dieses Dokument nach jedem größeren Arbeitspaket.

Falls der verfügbare Kontext knapp wird, sichere den Arbeitsstand und die konkreten nächsten Schritte nachvollziehbar im Repository.

Falls eine einzelne Integration technisch blockiert ist, dokumentiere den konkreten Grund und setze die übrigen Arbeitspakete fort.

Eine fehlende physische Testhardware ist kein Grund, die gesamte Entwicklung zu unterbrechen.

Nutze dokumentierte Protokolle, Testserver, aufgezeichnete oder eindeutig synthetische Testantworten, Mock-Adapter und automatisierte Integrationstests.

Kennzeichne Hardwarefunktionen ohne reale Hardwareabnahme transparent.

Erfinde niemals API-Endpunkte, Protokollantworten, Messwerte, unterstützte Gerätefunktionen oder erfolgreiche Hardwaretests.

============================================================
1. PROJEKTZIEL
============================================================

StageWatch ist ein professionelles, vollständig lokal betriebenes Monitoring-System für die technische Gesamtleitung von Live-Veranstaltungen.

Die erste reale Produktion ist eine große Karnevalsproduktion Ende Januar 2027.

StageWatch soll anschließend dauerhaft bei Konzerten, Karnevalsveranstaltungen, Bühnenproduktionen und anderen Veranstaltungen wiederverwendbar sein.

Die Anwendung muss auch unter Zeitdruck und in dunklen FOH-Umgebungen intuitiv bedienbar sein.

Die wichtigsten Ziele in dieser Reihenfolge:

1. Stabilität und Zuverlässigkeit
2. Keine Beeinträchtigung produktiver Veranstaltungstechnik
3. Schnelles Erkennen kritischer Ausfälle
4. Wahrheitsgemäße und nachvollziehbare Zustandsanzeigen
5. Ressourcenschonender Betrieb
6. Einfache Konfiguration
7. Professionelle Benutzeroberfläche
8. Erweiterbarkeit für zukünftige Geräte

============================================================
2. TECHNISCHE RAHMENBEDINGUNGEN
============================================================

Hauptsystem:
- MacBook Pro mit Apple Silicon M3 Max
- macOS
- StageWatch läuft auf dem Haupt-Mac
- Bedienung über lokalen Browser und iPad
- Separater Monitoring-Bildschirm möglich
- Offlinebetrieb ohne Internetverbindung

Bestehende Architektur möglichst beibehalten:
- Python
- FastAPI
- React
- TypeScript
- WebSockets
- SQLite

Native macOS-Komponenten dürfen ergänzt werden, wenn dies technisch sinnvoll ist.

Bevorzuge stabile, dokumentierte und gepflegte Bibliotheken mit geeigneten Lizenzen.

Vermeide unnötige externe Dienste und Cloud-Abhängigkeiten.

Alle benötigten Frontend-Ressourcen, Schriftarten und Bibliotheken müssen lokal verfügbar sein.

StageWatch muss weiterhin funktionieren, wenn keine Internetverbindung besteht.

Keine Telemetrie an externe Server.

Keine automatische Übertragung von Produktionsdaten.

============================================================
3. REALE PRODUKTIONSUMGEBUNG
============================================================

Berücksichtige folgende Geräte und Anwendungen.

LICHT

- 1x MacBook mit grandMA3 onPC
- 1x grandMA3 DMX-Key
- Art-Net Timecode von SuperTimeCode Converter

HAUPT-MACBOOK

- QLab
- Show-Timer
- Wireless Workbench
- Bitfocus Companion
- SuperTimeCode Converter
- NDI-Multiview
- StageWatch

NETZWERK

- 1x Swissonic Stage Router 2 MKII
- 2x Netgear AV M4250-10G2F-PoE+
- Möglichkeit mehrerer VLANs
- Ethernet und WLAN
- Unterschiedliche Netzwerkschnittstellen und Routing

VIDEO

- 2x Magewell Pro Convert NDI to HDMI
- 1x Magewell Pro Convert NDI to SDI
- 2x BirdDog PLAY
- 2x Sony Alpha 7 IV
- 1x Blackmagic ATEM 2 M/E Constellation HD
- 1x Blackmagic ATEM SDI Pro ISO
- 1x Hisense Smart TV als ATEM-Multiview am FOH

AUDIO

- 1x Midas M32R Live
- 6x Shure QLXD4

BEDIENOBERFLÄCHEN

- 1x Stream Deck MK1 lokal über USB
- 1x Stream Deck MK2 über Elgato Network Dock
- 1x Stream Deck MK2 Scissor Keys über Network Dock
- 1x Stream Deck XL über Network Dock
- 3x Elgato Network Dock

SHOW-TIMER

- 3x iPad
- 1x Apple TV

SIGNALQUELLEN

- 2x NDI-Stream aus QLab
- 1x NDI-Stream aus NDI-Multiview
- MIDI-Timecode aus QLab
- Art-Net-Timecode aus SuperTimeCode Converter

EIGENE REFERENZPROJEKTE

https://github.com/Wiwaltill/Show-Timer
https://github.com/Wiwaltill/companion-module-sony-alpha
https://github.com/Wiwaltill/Hisense-Companion-Module
https://github.com/Wiwaltill/ndi-multiview

Analysiere diese Repositories, soweit zugänglich, ausschließlich lesend.

Verändere die Referenzprojekte nicht.

Erstelle bei benötigten Erweiterungen dieser Projekte separate, direkt verwendbare Entwicklungsaufträge unter docs/external-integrations/.

Die Entwicklung eines eigenen Companion-Moduls für StageWatch wird ausdrücklich zurückgestellt.

Bestehende lesende Companion-Integrationen müssen erhalten und verbessert werden.

============================================================
4. VERBINDLICHE GRUNDSÄTZE
============================================================

StageWatch ist ein Monitoring-System.

Alle produktiven Geräteintegrationen müssen standardmäßig ausschließlich lesend arbeiten.

Keine automatischen:
- Kamera-Aufnahmestarts oder Stopps
- Änderungen von Mischpultparametern
- Cue-Starts
- Änderungen von Lichtwerten
- Switch-Konfigurationsänderungen
- PoE-Schaltungen
- Router-Konfigurationsänderungen
- Neustarts produktiver Geräte
- Änderungen von Gerätepresets

Verwende ausschließlich explizit konfigurierte und autorisierte Netzwerkziele.

Keine unaufgeforderten großflächigen Netzwerk- oder Portscans.

Unterscheide jederzeit zwischen:
- Netzwerkerreichbarkeit
- Kommunikationsfähigkeit
- Tatsächlichem Betriebszustand
- Signalzustand
- Messwertalter
- Erwartetem Zustand
- Alarmbewertung
- Manueller Bestätigung

Ein erfolgreicher Ping darf niemals als Nachweis eines einwandfreien Gerätebetriebs gelten.

Unbekannte oder veraltete Messwerte dürfen nicht als positiv bestätigte Zustände erscheinen.

============================================================
5. VERSION 0.4.0 – PROFESSIONELLES ALARMSYSTEM
============================================================

Entwickle ein umfassendes visuelles und akustisches Alarmsystem für den Livebetrieb.

Bestehende Alarmierungslogik, Betriebsphasen, Verzögerungen, Abhängigkeiten und Störungshistorie müssen integriert werden.

## 5.1 Alarmstufen

Information:
- Dezente blaue beziehungsweise neutrale Meldung
- Automatisches Ausblenden möglich
- Protokollierung nach Konfiguration

Warnung:
- Gelber Hinweisbalken
- Sichtbar, solange relevant
- Optionaler Alarmton

Fehler:
- Deutlich sichtbarer orangefarbener Bildschirmrand
- Hervorgehobene Meldung
- Quittierung möglich

Kritischer Fehler:
- Großer roter Alarmdialog
- Bildschirmübergreifender optischer Hinweis innerhalb der App
- Langsam pulsierender roter Bildschirmrand
- Alarm bleibt bis zur Quittierung sichtbar
- Optional wiederkehrender Alarmton
- Nach Quittierung weiterhin permanenter Statusindikator

Serververbindung verloren:
- Eigenständige, besonders auffällige Warnanzeige
- Letzte erfolgreiche Aktualisierung
- Dauer der Unterbrechung
- Automatische Wiederverbindung
- Keine weiterhin grün dargestellten Live-Zustände

Keine hektischen Blitzfolgen oder stroboskopartigen Effekte.

Berücksichtige reduzierte Bewegungen und biete eine vollständig statische Alternative.

## 5.2 Kritischer Alarmdialog

Darstellung mindestens folgender Informationen:
- Alarmstufe
- Gerätename
- Gewerk
- Standort
- Eindeutige Fehlerbeschreibung
- Erwarteter Zustand
- Tatsächlicher Zustand
- Zeitpunkt
- Laufende Störungsdauer
- Vermutete Ursache
- Betroffene Folgegeräte
- Letzter gültiger Messwert

Große, gut erreichbare Bedienelemente:
- Quittieren
- Details
- Temporär stummschalten
- Zur Geräteansicht

Der Alarm muss unabhängig von der aktuell geöffneten Unterseite angezeigt werden.

Er darf keine ungespeicherten Formulare oder Eingaben zerstören.

Mehrere gleichzeitige kritische Störungen werden priorisiert und übersichtlich zusammengefasst.

Keine unkontrolliert übereinanderliegenden Dialoge.

## 5.3 Alarmverhalten

Implementiere:
- Gruppierung zusammenhängender Störungen
- Priorisierung der vermuteten Ursache
- Unterdrückung redundanter Folgealarme
- Erneute Alarmierung nach tatsächlicher Wiederherstellung und erneutem Ausfall
- Konfigurierbare Eskalation
- Konfigurierbare Wiederholungsintervalle
- Zeitlich begrenzte Stummschaltung
- Globale Quittierung mit Protokollierung
- Lokale Stummschaltung je Browser
- Unterscheidung zwischen Quittierung und Fehlerbehebung

Ein quittierter Fehler bleibt technisch weiterhin ein Fehler.

Beim Ausfall eines Switches darf keine unübersichtliche Flut einzelner gleichartiger Alarmdialoge entstehen.

## 5.4 Akustische Alarmierung

Implementiere mehrere eindeutig unterscheidbare, lokal erzeugte kurze Alarmtöne.

Keine Musik und keine Online-Audiodienste.

Konfigurierbar:
- Aktiviert oder deaktiviert
- Lautstärke
- Alarmstufen
- Wiederholung
- Betriebsphasen
- Individuelle Browsereinstellungen
- Alarmtest

Akustische Ausgabe standardmäßig deaktiviert.

Berücksichtige Browser-Autoplay-Beschränkungen.

Zeige eindeutig an, ob die Audioausgabe tatsächlich freigeschaltet ist oder durch den Browser blockiert wird.

Die Audioeinstellungen des Haupt-Macs dürfen niemals automatisch geändert werden.

StageWatch darf keine Audioausgänge von QLab oder anderen Anwendungen übernehmen.

Stelle einen visuellen Alarm auch bei fehlender Audiofreigabe sicher.

## 5.5 Alarmtest

Erstelle eine eigene Testfunktion für:
- Information
- Warnung
- Fehler
- Kritischer Fehler
- Mehrfachausfall
- Serververbindungsverlust

Testalarme müssen eindeutig gekennzeichnet sein und dürfen keine realen Geräte beeinflussen oder die echte Störungshistorie verfälschen.

============================================================
6. VERSION 0.5.0 – MACOS SYSTEM PERFORMANCE
============================================================

Entwickle eine professionelle Systemüberwachung für den Haupt-Mac.

Die Architektur muss später auch weitere Macs mit einem optionalen Remote-Agent unterstützen können.

Die lokale Überwachung des Haupt-Macs muss ohne separaten Rechner funktionieren.

## 6.1 Systemmetriken

Erfasse soweit mit stabilen macOS-Schnittstellen verfügbar:
- CPU-Gesamtauslastung
- CPU-Auslastung pro Kern
- Anzahl verfügbarer Kerne
- Performance- und Effizienzkerne, soweit zuverlässig erkennbar
- GPU-Auslastung
- Arbeitsspeicher gesamt
- Verwendeter Arbeitsspeicher
- Verfügbarer Arbeitsspeicher
- Speicherdruck
- Swap-Nutzung
- Interner SSD-Speicher
- Freier SSD-Speicher
- Datenträger-Lese- und Schreibdurchsatz
- Externe Datenträger
- Akkuladestand
- Netzteilstatus
- Ladezustand
- Thermischer Systemzustand
- Systemlaufzeit
- Zeitpunkt des letzten Neustarts

Prüfe geeignete native macOS-Schnittstellen, psutil und bei Bedarf einen kleinen nativen Swift-Helper.

Bevorzuge Lösungen ohne Root-Rechte.

GPU- und Sensorinformationen müssen auf Apple Silicon technisch verifiziert werden.

Keine ungeprüften privaten APIs als zwingende Voraussetzung.

Keine regelmäßigen administrativen Passwortabfragen.

Falls eine Metrik nicht zuverlässig verfügbar ist, zeige „Nicht verfügbar“ mit Begründung.

Keine geschätzte GPU-Auslastung als echten Messwert ausgeben.

## 6.2 Prozessüberwachung

Überwache konfigurierbare lokale Anwendungen.

Vorkonfigurierte Anwendungen:
- QLab
- Companion
- Show-Timer
- Wireless Workbench
- SuperTimeCode Converter
- NDI-Multiview
- StageWatch selbst

Erfasse:
- Prozess aktiv
- Prozess beendet
- Prozess-ID
- Prozesslaufzeit
- CPU-Auslastung
- RAM-Nutzung
- Neustarts
- Unerwartete Prozessbeendigung
- Antwortfähigkeit, sofern technisch überprüfbar

Prozess vorhanden bedeutet nicht automatisch Anwendung funktionsfähig.

Unterstütze Anwendungen mit mehreren Unterprozessen.

Ermögliche die Auswahl laufender Anwendungen über eine lokale Auswahlliste.

Keine automatische Beendigung oder Neustarts dieser Anwendungen.

## 6.3 Netzwerkperformance des Macs

Erfasse jede Netzwerkschnittstelle getrennt:
- Gerätename
- Netzwerkinterface
- IPv4-Adresse
- Verbindungszustand
- Verbindungsgeschwindigkeit, sofern verfügbar
- Empfangene Daten pro Sekunde
- Gesendete Daten pro Sekunde
- Kumulierte Datenmenge
- Paketfehler
- Verworfene Pakete
- Prozentuale Auslastung getrennt nach RX und TX

Unterstütze:
- Ethernet
- WLAN
- USB-Netzwerkadapter
- Thunderbolt-Netzwerkadapter
- Mehrere parallele Interfaces

Berücksichtige Full-Duplex-Verbindungen bei der Berechnung.

Ein unbekannter Link-Speed darf keine erfundene Auslastung erzeugen.

## 6.4 Performance-Dashboard

Erstelle eine eigene Hauptseite „System“.

Darstellung:
- Große Übersichtskarten
- CPU-Verlaufsdiagramm
- GPU-Verlaufsdiagramm
- Arbeitsspeicher
- Speicherdruck
- Netzwerk RX und TX
- SSD-Auslastung
- Thermischer Zustand
- Prozessübersicht
- Höchstwerte der laufenden Produktion

Zeiträume:
- 1 Minute
- 5 Minuten
- 15 Minuten
- 60 Minuten
- 6 Stunden
- Gesamte Produktion

Ermögliche die Darstellung mehrerer Messwerte in einem Diagramm.

Verwende effiziente Zeitreihenspeicherung mit Verdichtung älterer Messwerte.

Keine unbegrenzt wachsenden Datenbanken.

## 6.5 Grenzwerte

Erstelle frei editierbare Warn- und Fehlergrenzen mit Verzögerung und Hysterese.

Sinnvolle, editierbare Startwerte:
- CPU-Warnung ab 80 Prozent über 30 Sekunden
- CPU-Fehler ab 95 Prozent über 30 Sekunden
- GPU-Warnung ab 85 Prozent über 30 Sekunden
- Netzwerk-Warnung ab 75 Prozent
- Netzwerk-Fehler ab 90 Prozent
- SSD-Warnung unter 100 GB
- SSD-Fehler unter 30 GB
- Warnung bei erhöhtem Speicherdruck
- Kritisch bei kritischem thermischem Zustand
- Warnung bei unerwartetem Verlust der Netzversorgung

Kurze Lastspitzen dürfen nicht automatisch eine Alarmflut auslösen.

============================================================
7. VERSION 0.6.0 – NETZWERK UND NETGEAR M4250
============================================================

Implementiere eine lesende SNMP-Integration für Netgear AV M4250.

Zielgeräte:
- 2x Netgear M4250-10G2F-PoE+

Recherchiere die tatsächlich dokumentierten MIBs und unterstützten Funktionen.

Unterstütze:
- SNMPv3 bevorzugt
- SNMPv2c für bestehende abgeschottete Installationen
- Konfigurierbare Pollingintervalle
- Verbindungsprüfung
- Verständliche Fehlermeldungen

Zugangsdaten sicher speichern und niemals in Logs oder regulären Exporten ausgeben.

## 7.1 Switch-Informationen

Soweit unterstützt:
- Modell
- Firmware
- Gerätename
- Betriebszeit
- Temperatur
- Lüfterstatus
- PoE-Gesamtbudget
- Aktueller PoE-Verbrauch
- Verbleibendes PoE-Budget
- CPU und Speicher des Switches
- Uplinkstatus

## 7.2 Portüberwachung

Je Port:
- Portnummer
- Portname
- Beschriftung
- Zugeordnetes Gerät
- Administrativer Zustand
- Tatsächlicher Linkstatus
- Verbindungsgeschwindigkeit
- Duplex
- RX Mbit/s
- TX Mbit/s
- Prozentuale Auslastung
- Empfangsfehler
- Sendefehler
- Discards
- PoE-Zustand
- PoE-Verbrauch
- VLAN-Zuordnung, soweit verfügbar
- Letzter Linkwechsel

Verwende möglichst 64-Bit-Zähler.

Berücksichtige Counter-Reset, Neustarts und Überläufe.

## 7.3 Grafische Switch-Ansicht

Erstelle eine hochwertige grafische Darstellung der Switch-Front.

Beachte die tatsächliche Portanordnung des konfigurierten Gerätemodells.

Farbcodierung:
- Grün für normalen Link
- Gelb für Warnung
- Rot für unerwarteten Linkverlust
- Grau für ungenutzten Port
- Blau als ergänzende PoE-Kennzeichnung

Beim Anklicken eines Ports öffnet sich ein Detailpanel mit aktuellen Messwerten, Verlauf und zugeordnetem Gerät.

Zusätzlich tabellarische Ansicht mit Sortierung und Filtern.

## 7.4 Netzwerktopologie

Erstelle eine interaktive Netzwerktopologie auf Basis der konfigurierten Geräte, Switches, Ports, VLANs und Abhängigkeiten.

Funktionen:
- Geräte frei positionierbar
- Zoom
- Verschieben
- Automatische Anordnung
- Gruppierung nach Standort und VLAN
- Farbige Verbindungen
- Anzeige von Uplinks
- Anzeige der aktuellen Auslastung
- Hervorhebung unterbrochener Verbindungen
- Speicherung der Anordnung pro Produktion

Automatisch erkannte LLDP- oder MAC-Zuordnungen nur übernehmen, wenn zuverlässig verfügbar und nachvollziehbar.

Manuelle Zuordnungen müssen jederzeit möglich bleiben.

============================================================
8. VERSION 0.7.0 – BLACKMAGIC ATEM UND RECORDING
============================================================

Implementiere Monitoring für:
- Blackmagic ATEM 2 M/E Constellation HD
- Blackmagic ATEM SDI Pro ISO

Prüfe gepflegte Bibliotheken, dokumentierte Schnittstellen und deren Kompatibilität mit der bestehenden Architektur.

Berücksichtige begrenzte Geräteverbindungen und parallel laufendes Companion beziehungsweise ATEM Software Control.

Bevorzuge eine bestehende belastbare Datenquelle, wenn eine zusätzliche Verbindung problematisch wäre.

## 8.1 Allgemeiner ATEM-Status

Soweit tatsächlich unterstützt:
- Erreichbarkeit
- Protokollverbindung
- Modell
- Program
- Preview
- Eingangsbezeichnungen
- Aktive Quellen
- Videoformat
- Signalstatus, falls tatsächlich verfügbar

Ein ausgewählter Eingang ist kein Nachweis eines gültigen Videosignals.

## 8.2 ATEM SDI Pro ISO

Soweit tatsächlich unterstützt:
- Aufnahmestatus
- Aufnahmefehler
- Aufnahmezeit
- SSD angeschlossen
- Datenträgerstatus
- Verbleibende Aufnahmezeit
- Verfügbarer Speicher
- Aktiver Datenträger
- ISO-Aufnahmekonfiguration

Erkenne:
- Unerwarteten Recording-Stopp
- Aufnahme nicht gestartet
- SSD-Verlust
- Datenträgerfehler
- Knappe Restaufnahmezeit

Keine Behauptung, dass alle vier ISO-Dateien korrekt geschrieben werden, wenn die Schnittstelle nur einen globalen Aufnahmezustand bestätigt.

## 8.3 Gemeinsame Recording-Seite

Erstelle eine eigene Hauptseite „Recording“.

Kombiniere:
- Sony Alpha 7 IV Kamera 1
- Sony Alpha 7 IV Kamera 2
- ATEM SDI Pro ISO

Je Recorder:
- Großer REC-Indikator
- Name
- Verbindung
- Aufnahmedauer
- Startzeit
- Restzeit
- Akkustand
- Stromversorgung
- Temperaturwarnung
- Speichermedium
- Fehlerzustand
- Letzte Aktualisierung

Stelle nur tatsächlich verfügbare Werte dar.

Geschätzte Zeitwerte eindeutig markieren.

Implementiere einen zusammenfassenden Status:
„3 von 3 erforderlichen Recordern nehmen auf“.

Die Anzahl erforderlicher Recorder ergibt sich aus der aktuellen Betriebsphase und Konfiguration.

## 8.4 Sony-Sonderregel

Die Sony-Kameras erlauben nur eine gleichzeitige Steuerverbindung.

Diese wird durch das vorhandene Companion-Modul verwendet.

StageWatch darf niemals eine direkte eigene Sony-Steuerverbindung öffnen.

Nutze ausschließlich bereits vorhandene Companion-Daten.

Prüfe und verbessere die bestehende Implementierung anhand des Referenzrepositories.

============================================================
9. VERSION 0.8.0 – MAGEWELL, BIRDDOG UND NDI
============================================================

Implementiere Monitoring für:
- Magewell Pro Convert NDI to HDMI
- Magewell Pro Convert NDI to SDI
- BirdDog PLAY

Nutze offizielle verfügbare Herstellerdokumentation.

Implementiere getrennte Adapter mit Fähigkeitserkennung je Gerät und Firmware.

## 9.1 Decoderstatus

Soweit verfügbar:
- Gerätename
- Modell
- Firmware
- Erreichbarkeit
- API-Verbindung
- Aktuelle NDI-Quelle
- Erwartete NDI-Quelle
- Empfangsstatus
- Videoauflösung
- Framerate
- Eingangssignal
- Ausgangssignal
- Netzwerkdurchsatz
- Decoderfehler
- Temperatur
- Betriebszeit

Melde insbesondere:
- Decoder offline
- Falsche Quelle ausgewählt
- Quelle verloren
- Kein gültiges Eingangssignal
- Abweichende Auflösung oder Framerate

Keine Änderung der Decoderkonfiguration.

## 9.2 NDI-Signalwege

Erstelle eine eigene Ansicht „Signalwege“.

Unterstütze:
- 2x QLab NDI-Ausgang
- 1x NDI-Multiview-Ausgang
- 5x Decoder
- Frei konfigurierbare weitere Quellen und Empfänger

Visualisiere:
Quelle → Netzwerk → Decoder → Zielgerät

Zeige zu jedem Abschnitt die tatsächlich messbare Information an.

Unterscheide:
- Quelle konfiguriert
- Quelle sichtbar
- Quelle ausgewählt
- Frames empfangen
- Ausgabe bestätigt
- Tatsächliches Bild am Endgerät manuell bestätigt

StageWatch darf nicht standardmäßig zusätzliche vollständige NDI-Streams abonnieren oder dekodieren.

Vermeide zusätzliche Netzwerklast auf dem Haupt-Mac.

Prüfe leichtgewichtige Discovery- oder Metadatenmöglichkeiten nur bei vertretbarem Ressourcenbedarf und zulässiger SDK-Nutzung.

## 9.3 NDI-Multiview

Analysiere das Referenzprojekt.

Nutze vorhandene lesende Diagnosemöglichkeiten.

Falls eine zusätzliche Monitoring-API im Referenzprojekt notwendig ist:
- Dokumentiere einen konkreten Schnittstellenvertrag.
- Erstelle einen separaten Codex-Auftrag für dieses Projekt.
- Implementiere in StageWatch einen dazu passenden, getesteten Adapter.
- Aktiviere diesen nur bei tatsächlich verfügbarer Schnittstelle.

============================================================
10. VERSION 0.9.0 – QLAB, GRANDMA3 UND TIMECODE
============================================================

## 10.1 QLab

Implementiere eine lesende QLab-Integration über dokumentierte OSC-Schnittstellen.

Unterstütze nach Möglichkeit:
- QLab erreichbar
- Geöffnete Workspaces
- Erwarteter Workspace
- Aktive Cue-Liste
- Laufende Cues
- Aktuelle Cue-Nummer
- Cue-Name
- Nächste Cue
- Playback-Status
- Vorhandene Fehlerzustände, soweit verfügbar

Konfigurierbare OSC-Adresse, Ports und Workspace-Zuordnung.

Keine GO-, STOP-, PANIC- oder sonstigen Steuerbefehle senden.

## 10.2 Art-Net Timecode

Implementiere eine passive ArtTimeCode-Überwachung.

Auswertung:
- Empfang vorhanden
- Quelladresse
- Netzwerkinterface
- Stunden
- Minuten
- Sekunden
- Frames
- Framerate
- Letztes Paket
- Fortschritt
- Stillstand
- Unterbrechungen
- Zeitsprünge
- Rückwärtssprünge

Berücksichtige mögliche Portkonflikte mit vorhandener Art-Net-Software.

Keine Übernahme exklusiver Netzwerkressourcen auf Kosten produktiver Anwendungen.

Wenn ein paralleler Empfang technisch nicht möglich ist, zeige eine verständliche Konfigurationsmeldung.

Keine Art-Net-Steuerdaten senden.

## 10.3 MIDI-Timecode

Prüfe einen lesenden macOS-CoreMIDI-Adapter.

Unterstütze:
- Auswahl vorhandener MIDI-Quellen
- Beobachtung von MTC Quarter Frames
- Full-Frame-Meldungen
- Framerate
- Empfangsstatus
- Fortschritt
- Unterbrechungen

Keine Änderung bestehender MIDI-Routings.

## 10.4 Timecode-Vergleich

Erstelle eine eigene Timecode-Ansicht mit großen gut lesbaren Ziffern.

Datenquellen:
- QLab MTC
- Art-Net Timecode aus SuperTimeCode Converter
- grandMA3 Timecode Slot, sofern Rückmeldung vorhanden

Zeige:
- Aktuellen Timecode je Quelle
- Framerate
- Letzte Aktualisierung
- Differenz in Frames
- Differenz in Millisekunden
- Messunsicherheit
- Erkannten Stillstand

Vergleiche nur tatsächlich vergleichbare Zeitquellen.

Berücksichtige MTC-Rekonstruktionsverzögerungen, Empfangslatenz, Framerate und Messzeitpunkte.

Keine falschen Genauigkeitsversprechen.

Unterstütze unterschiedliche Timecode-Startbereiche, insbesondere 1 h, 10 h und 11 h.

Sprünge zwischen Titeln müssen erlaubt sein.

Timecode-Überwachung muss manuell oder durch tatsächlich beobachtete Showzustände aktiviert werden können.

Ein planmäßig stehender Timecode darf keinen Fehler auslösen.

## 10.5 grandMA3

Zielsystem:
- grandMA3 onPC auf einem separaten Mac
- DMX-Key
- Bestehende Show mit Sequenzen und Timecode-Slots
- Berücksichtige grandMA3 Version 2.5.1.1 als relevante Umgebung

Prüfe dokumentierte Möglichkeiten über OSC und Lua.

Zielwerte:
- Software erreichbar
- Session-Status
- Aktuelle Sequenz
- Aktuelle Cue
- Timecode-Slot
- Empfangener Timecode
- Heartbeat
- Parameterfreigabe beziehungsweise DMX-Key-Status, soweit zugänglich

Falls dafür ein kleines grandMA3-Lua-Plugin erforderlich ist, darf dieses als optionales Zusatzartefakt innerhalb des StageWatch-Repositories vorbereitet werden.

Das Plugin darf ausschließlich Statusdaten exportieren.

Keine Änderungen an Sequenzen, Cues, Patch, Presets, Executor-Belegungen oder Showdaten.

Keine automatische Installation auf dem Lichtsystem.

Erstelle eine separate Installations- und Testanleitung.

============================================================
11. VERSION 0.10.0 – SHURE UND MIDAS
============================================================

## 11.1 Shure QLXD4

Implementiere einen lesenden Adapter für sechs QLXD4-Empfänger.

Nutze dokumentierte Shure Command Strings und überprüfe TCP-Port 2202 anhand der Herstellerdokumentation.

Unterstütze zuverlässige Wiederverbindungen, begrenzte Abfrageraten und parallelen Betrieb mit Wireless Workbench.

Soweit dokumentiert und bestätigt:
- Gerätename
- Kanalname
- Frequenz
- Empfängerstatus
- Senderstatus
- Batteriestatus
- Batterietyp
- RF-Status
- Audio-Status
- Mute
- Warnmeldungen

Keine nicht dokumentierten RF- oder Batteriewerte erfinden.

Batteriebalken dürfen nicht ohne belastbare Grundlage in Prozent umgerechnet werden.

Keine Frequenzänderungen, Gain-Änderungen oder Synchronisationsbefehle.

## 11.2 Funkübersicht

Erstelle eine eigene Funkseite.

Zeige sechs übersichtliche Empfängerkacheln.

Je Kanal:
- Kanalnummer
- Individueller Name
- Empfängerstatus
- Senderstatus
- Frequenz
- Batterieanzeige
- Verfügbare RF- und Audioinformationen
- Letzte Aktualisierung
- Alarmzustand

Reservekanäle müssen je Betriebsphase optional konfigurierbar sein.

Ein bewusst ausgeschalteter Handsender darf nicht mit einem ausgefallenen Empfänger verwechselt werden.

## 11.3 Midas M32R Live

Implementiere eine lesende OSC-Integration.

Soweit unterstützt:
- Verbindung
- Modell
- Firmware
- Mixer-Name
- Aktuelle Szene
- Ausgewählte Kanalzustände
- Mutes
- Definierte wichtige Busse
- Verfügbare Pegeldaten
- Clock- beziehungsweise Synchronisationszustand

Pegelabfragen standardmäßig ressourcenschonend konfigurieren.

Keine Mischpultparameter verändern.

Keine exklusiven oder störenden Abonnements bestehender Steuerprogramme übernehmen.

============================================================
12. VERSION 0.11.0 – DATENSICHERUNG UND BETRIEBSSICHERHEIT
============================================================

## 12.1 Automatische Sicherungen

Implementiere:
- Automatische Sicherung vor Datenbankmigrationen
- Manuelle Sicherungen
- Konfigurierbare regelmäßige Sicherungen
- Aufbewahrungsregeln
- Prüfen der Sicherungsintegrität
- Wiederherstellung über die Benutzeroberfläche

Verwende für laufende SQLite-Datenbanken eine konsistente Backup-Methode.

Keine ungesicherte Wiederherstellung über bestehende Nutzerdaten.

## 12.2 Produktionsexport

Ermögliche Export und Import einzelner Produktionen.

Enthalten:
- Geräte
- Gewerke
- Standorte
- Netzwerkzuordnungen
- Abhängigkeiten
- Betriebsphasen
- Erwartungen
- Checklisten
- Dashboard-Konfiguration
- Signalwege
- Grenzwerte
- Topologie
- Optional historische Daten

Keine Passwörter oder Zugangsdaten im regulären Export.

Implementiere versionierte Exportformate, Validierung und Konfliktbehandlung.

Es muss möglich sein, eine bestehende Produktion als Vorlage für eine neue Veranstaltung zu duplizieren.

## 12.3 Selbstüberwachung

Überwache StageWatch selbst.

Erfasse:
- Serverlaufzeit
- CPU und RAM
- Anzahl verbundener Clients
- Zustand der Prüfschleifen
- Letzte erfolgreiche Aktualisierung
- Datenbankzustand
- Datenbankgröße
- Warteschlangen
- Ausgefallene Adapter
- Verzögerte Prüfungen
- WebSocket-Verbindungen

Ein aktiver WebSocket allein darf nicht ausreichen, um ein funktionierendes Backend anzunehmen.

Implementiere Heartbeats und erkenne eingefrorene Monitoring-Prozesse.

Bei Ausfall des Haupt-Macs muss ein weiterhin aktiver externer Browser den Verbindungsverlust deutlich anzeigen.

## 12.4 Zugriffsrechte

Implementiere mindestens:
- Administrator
- Operator
- Reiner Anzeigemodus

Administrator:
- Vollständige Konfiguration

Operator:
- Anzeige
- Quittieren
- Systemchecks
- Betriebsphasen wechseln

Anzeige:
- Ausschließlich lesender Zugriff

Berechtigungen serverseitig durchsetzen, einschließlich WebSockets und API.

Biete eine unkomplizierte Ersteinrichtung ohne vorgegebenes Standardpasswort.

Schütze Anmeldedaten mit etablierten Bibliotheken und sicheren Speichermechanismen.

Unterstütze eine sichere lokale Standardkonfiguration und dokumentiere die Einrichtung eines geschützten LAN-Zugriffs auf dem iPad.

Keine ungeschützte Veröffentlichung ins Internet.

## 12.5 Diagnoseexport

Erstelle einen Diagnoseexport als ZIP-Datei.

Enthalten:
- StageWatch-Version
- Systeminformationen
- Adapterstatus
- Bereinigte Logs
- Fehlerberichte
- Datenbankschema-Version
- Letzte relevante Monitoring-Probleme
- Konfigurationsübersicht ohne Geheimnisse

Der Export muss für die spätere Fehleranalyse durch Codex geeignet sein.

Passwörter, Tokens, private Schlüssel und vergleichbare sensible Daten konsequent entfernen.

============================================================
13. VERSION 0.12.0 – NATIVE MACOS-APP UND DMG
============================================================

Ziel ist eine möglichst unkomplizierte Installation ohne Terminalbedienung.

Entwickle eine eigenständige macOS-Anwendung für Apple Silicon.

Der Benutzer soll später:
1. Eine DMG-Datei herunterladen.
2. StageWatch in den Programme-Ordner ziehen.
3. StageWatch normal starten.
4. Über eine grafische Oberfläche arbeiten.

Keine manuelle Python-, Node- oder npm-Installation auf dem Zielgerät.

Untersuche die sinnvollste stabile Paketierung der vorhandenen Architektur.

Bevorzugt:
- Native macOS-Menüleisten-App
- Gebündeltes Backend
- Lokal gebündeltes Frontend
- Optional eigenes Fenster
- Browserzugriff weiterhin möglich

## 13.1 Menüleisten-App

Funktionen:
- StageWatch öffnen
- Dashboard öffnen
- Lokale Serveradresse anzeigen
- LAN-Adresse anzeigen
- QR-Code zum Öffnen auf dem iPad
- Serverstatus
- Anzahl aktueller Störungen
- Server starten und stoppen
- Server kontrolliert neu starten
- Einstellungen
- Diagnoseexport
- Datenordner öffnen
- Versionsinformationen
- Beenden

Verhindere versehentliches Beenden während einer aktiven Show durch eine Bestätigung.

## 13.2 Verhalten unter macOS

- Optionaler Autostart bei Anmeldung
- Nur eine Serverinstanz gleichzeitig
- Kontrollierter Serverstart
- Sauberer Shutdown
- Wiederherstellung nach Absturz
- Begrenzte automatische Neustartversuche
- Keine endlosen Neustartschleifen
- Erkennung belegter Ports
- Verständliche Fehlermeldungen
- Behandlung von Sleep und Wake
- Wiederherstellung nach Netzwerkwechsel

Nutzerdaten im geeigneten macOS-Application-Support-Verzeichnis speichern.

Logs in geeigneten macOS-Logverzeichnissen speichern.

Keine Nutzerdaten innerhalb des App-Bundles.

## 13.3 GitHub Actions

Erstelle einen reproduzierbaren macOS-Build-Workflow.

Zielartefakte:
- StageWatch.app
- StageWatch-macOS-arm64.dmg
- ZIP-Alternative
- SHA-256-Prüfsummen
- Build-Protokoll
- Release Notes

Teste den Build nach Möglichkeit automatisiert auf einem Apple-Silicon-Runner.

Falls keine Apple-Developer-Zertifikate oder Notarisierungszugänge vorhanden sind:
- Erstelle einen lokal beziehungsweise ad hoc signierten Testbuild, soweit möglich.
- Dokumentiere den tatsächlichen Signierungsstatus.
- Behaupte keine erfolgreiche Apple-Notarisierung.
- Bereite optionale Signierung und Notarisierung über GitHub Secrets vor.
- Keine Umgehung von macOS-Schutzfunktionen.

Stelle erfolgreiche Build-Artefakte über GitHub Actions zum manuellen Test bereit.

============================================================
14. VERSION 0.13.0 – UI UND USER EXPERIENCE
============================================================

Überprüfe und überarbeite die gesamte Benutzeroberfläche.

Ziel ist ein professionelles Werkzeug für Veranstaltungstechniker.

Design:
- Hochwertiger Dark Mode
- Ruhige Hintergrundfarben
- Gut lesbare Typografie
- Klare Hierarchien
- Große Statusindikatoren
- Einheitliche Icons
- Wenig visuelle Ablenkung
- Ausreichend Kontrast
- Keine unnötigen Animationen
- Keine übermäßigen dekorativen Farbverläufe
- Keine unnötigen Marketingtexte
- Kein überladenes Kartenlayout
- Deutsche Benutzeroberfläche

Orientierung an professioneller Monitoring- und Veranstaltungstechniksoftware.

## 14.1 Hauptnavigation

Erstelle eine logisch gruppierte Navigation, beispielsweise:

ÜBERSICHT
- Dashboard
- Systemcheck
- Störungen

MONITORING
- System
- Netzwerk
- Recording
- Video und NDI
- Audio und Funk
- Licht und Timecode
- Signalwege

KONFIGURATION
- Produktionen
- Geräte
- Betriebsphasen
- Erwartungsmatrix
- Netzwerke
- Integrationen

SYSTEM
- Einstellungen
- Sicherungen
- Diagnose
- Benutzerverwaltung

Gruppen müssen bei Bedarf einklappbar sein.

## 14.2 Individuelles Dashboard

Ermögliche eine konfigurierbare Dashboard-Anordnung.

Verfügbare Widgets:
- Gesamtstatus
- Betriebsphase
- Aktive Störungen
- Kritische Fehler
- Recording
- Timecode
- CPU
- GPU
- Arbeitsspeicher
- Netzwerkdurchsatz
- Switchstatus
- Funkübersicht
- Geräte eines bestimmten Gewerks
- Signalwege
- Systemcheck
- Show-Timer
- Einzelne frei wählbare Geräte
- Einzelne Messwerte

Unterstütze:
- Hinzufügen
- Entfernen
- Verschieben
- Größenanpassung
- Speicherung
- Zurücksetzen
- Mehrere Dashboard-Layouts
- Sperren des Layouts im Showbetrieb

## 14.3 Monitoring-Modus

Entwickle einen speziellen Modus für einen permanenten externen Bildschirm.

Eigenschaften:
- Bildschirmfüllend
- Ausgeblendete Navigation
- Große Statusanzeigen
- Uhrzeit
- Produktionsname
- Betriebsphase
- Serververbindung
- Letzte Aktualisierung
- Kritische Alarme
- Konfigurierbare Widgets
- Optional automatischer Seitenwechsel
- Optional Bildschirm wach halten, soweit vom Browser unterstützt

Bei kritischen Alarmen muss ein automatischer Seitenwechsel pausieren.

## 14.4 Responsive Design

Optimiere mindestens für:
- 1920 × 1080
- 2560 × 1440
- 3840 × 2160
- MacBook Pro
- iPad Querformat
- iPad Hochformat
- Smartphone als kompakte Notfallübersicht

Prüfe:
- Keine abgeschnittenen Inhalte
- Keine überlappenden Dialoge
- Keine unnötigen horizontalen Scrollbalken
- Gut erreichbare Touch-Bedienelemente
- Funktionierende Tabellen
- Funktionierende Vollbildansicht
- Lesbarkeit aus größerer Entfernung

Führe automatisierte Browserprüfungen und Screenshot-Tests durch, soweit möglich.

============================================================
15. VERSION 0.14.0 – STABILITÄT UND BELASTUNGSTESTS
============================================================

Entwickle eine umfassende Simulations- und Testumgebung.

Die Simulation muss ohne echte Veranstaltungshardware funktionieren.

## 15.1 Simulierte Geräte

Erstelle realistische Testadapter oder Testserver für:
- Companion
- Show-Timer
- Netgear SNMP
- ATEM
- Sony über Companion
- Hisense über Companion
- Magewell
- BirdDog
- Shure
- Midas
- QLab
- Timecode
- macOS-Systemdaten

Simulierte Werte müssen immer klar von realen Produktionsdaten getrennt sein.

## 15.2 Fehlerszenarien

Teste mindestens:

- Ein einzelnes Gerät fällt aus
- Ein kompletter Switch fällt aus
- Mehrere Geräte antworten gleichzeitig nicht
- Netzwerkverbindung des Haupt-Macs bricht ab
- WebSocket bleibt offen, aber Daten aktualisieren sich nicht
- Hauptserver startet neu
- Externer Browser verliert die Verbindung
- iPad wechselt zwischen WLAN und Standby
- Aufnahme einer Kamera stoppt
- ATEM verliert das Speichermedium
- Timecode bleibt stehen
- Timecode springt auf einen anderen Titel
- NDI-Quelle verschwindet
- Decoder ist online, empfängt aber kein Signal
- Shure-Handsender wird ausgeschaltet
- Batterie wird kritisch
- CPU-Last steigt stark
- SSD wird voll
- Ein Adapter liefert ungültige Daten
- Eine API antwortet extrem langsam
- Ein Adapter wirft wiederholt Exceptions
- Datenbank ist kurzzeitig gesperrt
- Konfiguration wird während des Betriebs geändert
- Mehrere Benutzer quittieren gleichzeitig
- Betriebsphase wird während einer Störung gewechselt
- Show wird mehrfach pausiert und fortgesetzt

## 15.3 Belastungstests

Teste verschiedene Größenordnungen:
- 50 überwachte Objekte
- 100 überwachte Objekte
- 250 überwachte Objekte
- 500 überwachte Objekte als Stresstest

Teste mehrere gleichzeitige Browserclients.

Prüfe:
- CPU-Bedarf
- Speicherbedarf
- Datenbankwachstum
- Aktualisierungsverzögerung
- WebSocket-Durchsatz
- Reaktionsfähigkeit der Oberfläche
- Anzahl paralleler Prüfungen
- Wiederherstellungsverhalten
- Ressourcenlecks
- Auswirkungen fehlerhafter Geräte

Implementiere einen mehrstündigen automatisierbaren Dauertest.

Führe im verfügbaren Entwicklungszeitraum einen aussagekräftigen realen Belastungstest durch und dokumentiere dessen tatsächliche Dauer.

Wenn ein vollständiger Test über beispielsweise zwölf Stunden in der aktuellen Sitzung nicht ausführbar ist, stelle einen separat startbaren GitHub-Actions- oder lokalen Dauertest bereit.

Keine erfundenen Testzeiten oder Messergebnisse.

## 15.4 Performanceoptimierung

Verwende:
- Begrenzte Parallelität
- Individuelle Timeouts
- Ressourcenschonende Pollingintervalle
- Backoff bei nicht erreichbaren Geräten
- Wiederverwendung geeigneter Verbindungen
- Effiziente WebSocket-Aktualisierungen
- Begrenzte Historien
- Hintergrundverarbeitung
- Datenverdichtung
- Schutz gegen blockierende Adapter

Ein langsames oder fehlerhaftes Gerät darf die übrige Überwachung nicht aufhalten.

Die Monitoring-Leistung darf nicht von einem geöffneten Browser abhängen.

============================================================
16. BESTEHENDE FUNKTIONEN ERHALTEN UND PRÜFEN
============================================================

Überprüfe insbesondere die bereits vorhandenen Funktionen aus Version 0.1 bis 0.3.

- Produktionsverwaltung
- Geräteverwaltung
- Karneval-2027-Vorlage
- VLAN-Verwaltung
- Geräteabhängigkeiten
- Demo-Modus
- Ping und TCP
- Companion-Integration
- Sony-Integration
- Hisense-Integration
- Show-Timer-Integration
- Stream-Deck-Überwachung
- Betriebsphasen
- Erwartungsmatrix
- Alarmverzögerungen
- Störungshistorie
- Quittierung
- Wartungsmodus
- Systemchecks
- Manuelle Checklisten
- PDF-Prüfprotokolle

Behebe vorhandene Fehler und unvollständige Implementierungen.

Überprüfe insbesondere, dass nur ausdrücklich aktive reale Produktionen Netzwerkprüfungen ausführen.

Eine lediglich gespeicherte oder archivierte Produktion darf nicht automatisch weiterhin Geräte abfragen.

Ergänze einen klaren Zustand:
- Entwurf
- Aktiv
- Pausiert
- Archiviert

Demo-Produktionen dürfen niemals echte Netzwerkabfragen ausführen.

============================================================
17. DOKUMENTATION UND HARDWAREABNAHME
============================================================

Erstelle eine vollständige deutschsprachige Dokumentation.

Mindestens:
- README.md
- CHANGELOG.md
- Installationsanleitung macOS
- Benutzerhandbuch
- Schnellstartanleitung
- Anleitung Einrichtung iPad
- Anleitung Netzwerke und VLANs
- Anleitung je Geräteintegration
- Alarmierungsanleitung
- Anleitung Betriebsphasen
- Anleitung Systemcheck
- Backup und Wiederherstellung
- Fehlerdiagnose
- Architekturübersicht
- API-Dokumentation
- Hardware-Abnahmeprotokoll
- Liste bekannter Einschränkungen

Erstelle für jede Hardwareintegration eine Tabelle mit:

- Gerät
- Unterstützte Modelle
- Verwendetes Protokoll
- Benötigte Einstellungen
- Benötigte Ports
- Unterstützte Messwerte
- Automatisch getestete Funktionen
- Noch erforderliche Hardwaretests
- Bekannte Einschränkungen
- Mögliche Auswirkungen auf andere Steuerprogramme

Erstelle zusätzlich:

docs/FIRST_REAL_WORLD_TEST.md

Dieses Dokument soll mir als Benutzer später Schritt für Schritt erklären, wie ich StageWatch nach Fertigstellung erstmals mit meiner echten Hardware teste.

Gliedere die Prüfung in:
1. Installation auf dem Haupt-Mac
2. Lokales Systemmonitoring
3. Alarmtests
4. Netzwerk und Switches
5. Companion und Kameras
6. Show-Timer
7. ATEM
8. NDI
9. Audio
10. Licht und Timecode
11. Komplette Generalprobe
12. Ausfall- und Wiederherstellungstests

Erstelle eine übersichtliche Abnahmeliste, die ich während der Prüfung abhaken kann.

============================================================
18. RELEASE-KANDIDAT V1.0.0
============================================================

Führe nach Abschluss aller Arbeitspakete eine vollständige technische und funktionale Prüfung durch.

Überprüfe:
- Backend-Tests
- Frontend-Tests
- Integrationstests
- Datenbankmigrationen
- Browser-Tests
- Typprüfung
- Build
- macOS-Paketierung
- CI
- Dokumentation
- Ressourcennutzung
- Fehlerbehandlung
- Abwärtskompatibilität
- Offlinebetrieb

Prüfe den gesamten Code auf:
- Unfertige Platzhalter
- Nicht funktionierende Buttons
- Veraltete TODOs
- Fehlerhafte Statusanzeigen
- Ungenutzten Code
- Unbehandelte Exceptions
- Ungewollte Schreibzugriffe auf Geräte
- Unbeabsichtigte Verarbeitung sensibler Informationen
- Potenzielle Datenverluste
- Absturzursachen
- Endlose Wiederverbindungsschleifen

Behebe gefundene Probleme soweit möglich eigenständig.

Erstelle einen Release-Kandidaten unter der Versionsbezeichnung:

1.0.0-rc.1

Verwende die endgültige stabile Version 1.0.0 erst nach dokumentierter Hardwareabnahme und ausdrücklicher Freigabe durch den Benutzer.

Priorisiere einen tatsächlich funktionierenden Release-Kandidaten gegenüber einer bloß vollständig erscheinenden Versionsnummer.

============================================================
19. ABSCHLUSSBERICHT
============================================================

Erstelle abschließend einen ausführlichen, aber übersichtlichen Abschlussbericht in deutscher Sprache.

Dieser muss enthalten:

1. Tatsächlich implementierte Funktionen pro Version
2. Übersicht sämtlicher Geräteintegrationen
3. Automatisch getestete Funktionen
4. Ergebnisse der Belastungstests
5. Erfolgreiche und fehlgeschlagene CI-Prüfungen
6. Verfügbare Installationsartefakte
7. Links zu Build-Artefakten, Commits und Pull Request
8. Noch offene technische Probleme
9. Funktionen, die reale Hardwaretests benötigen
10. Notwendige Änderungen an externen Referenzprojekten
11. Bekannte Einschränkungen
12. Konkrete nächste Schritte für meine Hardwareabnahme

Verwende für jede Funktion eine eindeutige Bewertung:

- Vollständig implementiert und automatisch getestet
- Implementiert, Hardwareabnahme ausstehend
- Teilweise implementiert
- Technisch blockiert
- Nicht implementiert

Fasse zusätzlich zusammen, welche Funktionen ich bereits zu Hause ohne weitere Veranstaltungshardware testen kann.

============================================================
20. ENDGÜLTIGER ARBEITSAUFTRAG
============================================================

Beginne jetzt mit der vollständigen Analyse und der anschließenden Implementierung.

Arbeite eigenständig und kontinuierlich durch sämtliche Arbeitspakete.

Beende deine Tätigkeit nicht nach der Erstellung eines Entwicklungsplans.

Beende deine Tätigkeit nicht nach Version 0.4.

Beende deine Tätigkeit nicht nach Version 0.5.

Warte zwischen den einzelnen Versionen nicht auf weitere Benutzeranweisungen.

Führe alle technisch möglichen Entwicklungs-, Test-, Dokumentations- und Build-Schritte innerhalb des verfügbaren Arbeitszeitraums aus.

Wenn einzelne Funktionen nicht vollständig realisierbar sind, dokumentiere diese ehrlich, stelle die übrigen Funktionen fertig und verhindere, dass unfertige Integrationen den produktiven Betrieb beeinträchtigen.

Das Ziel ist ein möglichst vollständiger, ressourcenschonender, professioneller und installierbarer StageWatch-Release-Kandidat, den ich anschließend mit meiner realen Veranstaltungstechnik prüfen kann.