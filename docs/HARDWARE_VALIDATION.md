# Hardware-Abnahmeprotokoll für Karneval 2027

**Keine Einsatzfreigabe.** Alle unten aufgeführten Feldabnahmen sind offen. Die Matrix trennt die vorgesehenen Modelle, implementierten Datenwege und tatsächlich erreichten Prüfstufen. Die Spalten „Automatisch geprüft“ beschreiben Softwaretests mit simulierten Antworten oder isolierten lokalen Prozessen. Die Messprobe am Haupt-Mac und der arm64-Pakettest sind gesondert ausgewiesen. Für die praktische Durchführung siehe [Erster Aufbau](FIRST_REAL_WORLD_TEST.md).

## Prüfblatt je physischem Gerät oder Signal

Diese Tabelle pro Seriennummer, Quellen-ID bzw. Instanz kopieren. Für Geräte mit mehreren Signalwegen jeden Weg einzeln prüfen. Keine Passwörter oder vertraulichen Schlüssel eintragen.

| Feld | Eintrag |
| --- | --- |
| Testdatum, Ort, verantwortliche Personen | |
| StageWatch-Version, Commit, macOS-Version, Browser | |
| Kennung aus der Matrix, Gerät, Inventarnummer, Firmware, Modulversion | |
| Produktion, Phase, Netzwerk, Schnittstelle, Freigabe durch | |
| Konfiguration und erwartetes Verhalten | |
| Referenz am Gerät und Zeitstempel | |
| Messung in StageWatch und Alter des Wertes | |
| Erreichbarkeit, Kommunikation, Betriebs- und Signalzustand | |
| Störung, Alarmverzögerung, Quittierung, Wiederkehr | |
| Auswirkungen auf andere Programme und Gegenprobe ohne StageWatch | |
| Ergebnis und Nachweis, beispielsweise lokales Prüfprotokoll | |
| Abweichung, Ersatzkontrolle, Nachtest und Zuständigkeit | |
| Entscheidung der technischen Leitung, Datum und Unterschrift | |

Pro Test **bestanden**, **abweichend**, **gesperrt** oder **offen** vermerken. Als bestanden gilt nur das geprüfte Merkmal am dokumentierten Modell mit dieser Firmware. Fehlende Daten als unbekannt führen. Messwertalter und manuelle Sichtprüfung separat festhalten. Bei Aussetzern in der Steuerung oder Wiedergabe die betreffende Prüfung aussetzen und zur vorherigen Konfiguration zurückkehren.

## Hauptsystem, Bedienung und Netz

| Gerät und Zielmodell | Protokoll und Port | Einrichtung | Unterstützte Messwerte | Automatisch geprüft | Abnahme vor Ort | Einschränkungen und mögliche Auswirkungen |
| --- | --- | --- | --- | --- | --- | --- |
| H1 · MacBook Pro M3 Max, Apple Silicon | Lokale Systemzähler, kein Port | [System](SYSTEM.md), Prozessnamen und Schwellwerte je Produktion | CPU/Kerne, RAM, Swap, Speicherplatz, Netzwerk, Energie, Thermik, ggf. GPU | Raten, Zählerreset, Hysterese, Verdichtung und Alarmabschluss. Reale Stichprobe auf macOS 15.7.7 | Dauerlast, Aktivitätsanzeige, Akku, Ethernet, WLAN, USB- und Thunderbolt-Adapter, Datenträgerwechsel | GPU fakultativ. Keine Fernabfrage anderer Macs. Abtastung kostet CPU. |
| H2 · QLab, Show-Timer, Companion, Wireless Workbench, Super Timecode Converter, NDI-Multiview und StageWatch auf H1 | Lokale Prozessliste, kein Port | Installierte Prozessnamen prüfen | Präsenz, Prozessgruppe, CPU und RAM, beobachtete Neustarts | Hostmodul getestet. Individuelle Prozessnamen offen | Alle sieben separat identifizieren und Referenzlast mit und ohne Überwachung vergleichen | Präsenz belegt keine Antwortfähigkeit. Geteilter Speicher kann mehrfach zählen. |
| H3 · StageWatch-Menüleiste auf H1, Browser, externer Bildschirm und iPad | HTTP/WS nur lokal, HTTPS/WSS im LAN, TCP 8765 änderbar | [Installation](INSTALLATION_MACOS.md), [Rollen und Zertifikat](ZUGRIFF.md) | Serverstatus, offene Störungen, letzte Verbindung | arm64-App ad hoc signiert, Signatur, Port- und Instanzschutz, Dashboard und Neustart lokal geprüft. [Browserlast](LASTTEST.md) | App aus DMG, Menü und Autostart, LAN-Zertifikat, iPad hoch und quer, Vollbild, Standby, Netzwerkwechsel und Wiederanmeldung | Kein Nachweis der Apple-Notarisierung. Browser und Bildschirm beanspruchen Ressourcen. Lokalen Alarmton nur bei freiem Audio-Routing prüfen. |
| N1 · Swissonic Stage Router 2 MKII und freigegebene Netzreferenzen | ICMP ohne Port oder TCP am freigegebenen Dienst | Einzelne IP, lokales Interface, VLAN, Referenz, Routing und ggf. Port | Erreichbarkeit oder TCP-Verbindungsaufbau, möglicher übergeordneter Ausfall | Bindung, Abhängigkeiten, Timeout und Segmentausfall | Kabel und WLAN, mehrere lokale IPs, erlaubte VLAN-Routen und ICMP-Filter gegen Netzplan prüfen | Keine Router-API. TCP-Verbindungen können protokolliert werden. Ping belegt keine Routing- oder Gerätefunktion. |
| N2 · 2 × Netgear AV M4250-10G2F-PoE+ GSM4212P | SNMP GET, UDP 161 | [SNMP-Profil](SWITCHES.md) je IP, v3 authPriv bevorzugt, 12 ifIndex-Werte, Pflichtports, ggf. bestätigte PoE-Indizes | sysDescr, Name, Laufzeit, Link, Speed, Duplex, RX/TX, Fehler, Discards, optionale PoE-Angaben | Synthetische OIDs, fehlende Werte, Dateirechte, Raten und Zählersprünge | Beide Switches, Ports 1–8 PoE+, 9–10 Kupfer, 11–12 SFP, Uplink, Portwechsel, Gegenprobe Managementansicht | Kein bestätigter Portverbrauch oder dynamisches VLAN-Mapping. SNMP belastet Management-CPU. Gleichzeitigen AV-Verkehr prüfen. |

## Companion, Bediengeräte und Timer

Für **C1–C5** gilt der explizit konfigurierte HTTP-Port von Companion. StageWatch greift bei Sony, Hisense, ATEM und Stream Decks ausschließlich über Companion zu. [Schnittstellen](SCHNITTSTELLEN.md) und [Recording](RECORDING.md) nennen die Vertragsversionen.

| Gerät und Zielmodell | Protokoll und Port | Einrichtung | Unterstützte Messwerte | Automatisch geprüft | Abnahme vor Ort | Einschränkungen und mögliche Auswirkungen |
| --- | --- | --- | --- | --- | --- | --- |
| C1 · Bitfocus Companion, API der 5.1-Reihe | HTTP GET, konfigurierter TCP-Port | IP, HTTP-Freigabe, eindeutige Labels | Modulstatus und freigegebene Variablen | Statusklassen, Antwortfehler, Aktualität | Variablen, Labelwechsel, API-Ablehnung und erneute Verbindung | Zusätzliche HTTP-Anfragen können Modulrechner belasten. |
| C2 · 2 × Sony Alpha 7 IV | C1 | Je Kamera eigenes Sony-Label, REC-Soll pro Phase | Verbindung, REC, geschätzte Zeiten, Akku, Versorgung, Speicher und Temperaturwarnung soweit geliefert | Alte und fehlende Werte, aktueller Disconnect, unbestätigtes REC | Beide Kameras getrennt, zwei Slots, Start, Stopp, erneute Verbindung während REC | Keine zweite Kamerasitzung. Schätzzeiten und Modulaktualität beachten. Companion-Leseverkehr. |
| C3 · Hisense Smart TV FOH | C1 | Hisense-Label und erwarteter Eingang | Modulverbindung, Strom, Quelle, Lautstärke und Mute | HDMI-Abweichung und MQTT-Ausfall | Standby, Wechsel, fehlendes Eingangssignal und reales Bild prüfen | Alter des Modulwerts unbekannt. Die Eingangswahl belegt kein Bild. Companion-Leseverkehr. |
| C4 · 1 × Stream Deck MK1 USB, 1 × MK2, 1 × MK2 Scissor Keys, 1 × XL | C1, Surface-REST | Genau eine Surface-ID pro Deck, Origin und Lesetoken ausschließlich am Server | Von Companion gemeldete Verbindung | Surface-Abruf und fehlende Freigabe | Alle vier einzeln zuordnen und Aufnahme in Companion beobachten, lokale Tastenfunktion separat prüfen | Keine Tastenbetätigung durch StageWatch. Verbindung belegt weder Tastenfunktion noch Dock-Link. |
| C5 · 3 × Elgato Network Dock | N1 und N2, Deck über C4 | Dock-IP sofern autorisiert, zugehöriger Port und Abhängigkeit | Erreichbarkeit, zugeordneter Port und separates Deck | Generische Abhängigkeiten und Surface-Status | Jedes Dock, Ethernet-Link und Deck getrennt überprüfen | Kein Dock-spezifischer Treiber. GET- und eventueller ICMP-Verkehr. |
| T1 · Show-Timer, 3 × iPad und 1 × Apple TV | HTTP GET /api/state auf 127.0.0.1, tatsächlicher Timer-TCP-Port | API am Haupt-Mac und vier eindeutige Client-IDs | Serverstatus, Online-Meldung, Intervall, Plattform und Reload-Hinweis | Simulierte Zustände, fehlende Clients und Ausfälle | IDs, Standby, WLAN-Wiederkehr, alte Clientversion und Anzeige gegen Timer abgleichen | Zeitfenster des Timers beachten. Keine Client-Steuerung. Der Abruf liest den Serverzustand, die Bildanzeige bleibt separat zu prüfen. |

## Recording, Video und NDI

| Gerät und Zielmodell | Protokoll und Port | Einrichtung | Unterstützte Messwerte | Automatisch geprüft | Abnahme vor Ort | Einschränkungen und mögliche Auswirkungen |
| --- | --- | --- | --- | --- | --- | --- |
| V1 · Blackmagic ATEM 2 M/E Constellation HD | C1, bmd-atem | ATEM-Label und Prüfung ATEM | PGM/PVW M/E 1 und 2 | Auswahl und unvollständige Antworten | Beide Ebenen gegen ATEM Software Control und Multiview prüfen | Kein Nachweis für Eingangssignal. HTTP-Abfragen über bestehende Sitzung. |
| V2 · Blackmagic ATEM SDI Pro ISO | C1, bmd-atem | ATEM-ISO-Label, Sollvolume, Restzeitschwelle | Globales REC, Dauer, Restzeit und Arbeitsvolume soweit gemeldet | Fehlende Daten, Stopp, Medium- und Aufnahmefehler | Start, Stopp, fehlende SSD vor Start, Restzeit und alle ISO-Dateien nach Abschluss einzeln prüfen | Kein Nachweis aller Dateischreibvorgänge. Abrufalter am Companion. |
| V3 · 2 × Magewell Pro Convert NDI to HDMI und 1 × NDI to SDI | HTTP GET TCP 80 oder C1 | [Decoder](VIDEO.md), IP oder Label, Quelle, Format, Rate und Ziel | Geräteinformationen, NDI-Quelle, Format, Rate, Bitrate, Temperatur und Anschlussstatus je Firmware | Simulierte Zusammenfassung, Zugriffsfehler, Timeout | Alle drei einzeln mit richtigem, falschem und unterbrochenem Eingang prüfen. Ausgabe vor Ort ansehen | Keine automatische Anmeldung. GETs kosten API-Kapazität. Anschlussstatus belegt kein Bild. |
| V4 · 2 × BirdDog PLAY | HTTP GET TCP 8080 oder C1 | Je Decoder IP oder Label, Sollquelle, Format und Rate | Geräteinformationen, Kanal 1, Quelle, Decoderstatus, Format und Bitrate je Firmware | Mehrere Antwortvarianten und Companion | Beide Firmwarestände, Quellenausfall und Wiederkehr gegen Bildmonitor prüfen | Fehlende Endpunkte bleiben offen. REST-Leseverkehr beobachten. |
| V5 · 2 × QLab-NDI-Ausgang, 1 × NDI-Multiview-Ausgang | Planung plus V3/V4, optional lokales HTTP GET TCP 53014 | Quelle und Ziel zuordnen, Multiview-Status nur mit bewusster lokaler Tokenfreigabe | Konfiguration, vorhandene Empfängerinformationen und Fortschritt der Multiview-Sendezähler soweit verfügbar | Zählerfortschritt, Reset, Berechtigungsprüfung, optionale Metadaten | Alle drei Wege bei laufender Wiedergabe, Stillbild, fehlender Quelle, Fensterwechsel und Bild am Ziel beobachten | Kein eigener NDI-Abonnent. Bestehende Diagnose kann Ressourcen kosten. Keine universelle Bestätigung jedes Frames. |

## Audio, Licht und Zeit

| Gerät und Zielmodell | Protokoll und Port | Einrichtung | Unterstützte Messwerte | Automatisch geprüft | Abnahme vor Ort | Einschränkungen und mögliche Auswirkungen |
| --- | --- | --- | --- | --- | --- | --- |
| A1 · 6 × Shure QLXD4 | TCP 2202, GET | [Audio](AUDIO.md), IP und Kanalnummer je Empfänger, Reserve je Phase | Empfänger, Senderhinweise, Frequenz, Batterie, ggf. Mute und SAMPLE | Sechs simulierte Gegenstellen, Wiederkehr, Fehlercodes und Batterietypen | Alle sechs parallel zu Wireless Workbench, AA, Akku, Reserve und ausgeschalteter Sender | Keine Prozentumrechnung aus Balken. Zusätzliche TCP-Sitzungen können Verbindungslimits treffen. |
| A2 · Midas M32R Live | OSC/UDP 10023 | IP, optionale Kanal- und Buslisten | Modell, Firmware, Show, Slot, Clock-Einstellung, Mix-Schalter | Simulierter M32R und Fremdmodell, Abfragen ohne Parameter | Firmware und Werte mit Pult und M32-Edit vergleichen | Keine Bestätigung von Clock-Lock, aktiver Szene oder effektivem Mute. UDP-Last und Antwortverluste beobachten. |
| L1 · QLab 5 auf H1 | OSC über TCP/SLIP, standardmäßig 53000 | [Show](SHOW.md), IP, Port, eindeutiger Workspace | Workspace, Cue-Liste, laufende und ggf. folgende Cues | Simulierter Leseverkehr und OSC-Formate | Passcodeschutz, Workspace-Wechsel, Playback und gleichzeitige Bedienung | Zugriff kann eingeschränkt sein. Zusätzliche Abfragen gegen Cue-Timing prüfen. |
| L2 · MIDI-Timecode aus QLab | CoreMIDI lokal ohne Netzwerkport | Bestehende Quell-UID, optional gemeinsame Vergleichsgruppe | Quarter-/Full-Frame, Rate, Fortschritt, Empfang | Swift-Selbsttest, Zeitvergleich und Korrektur | Vorwärts, rückwärts, Pause, Titelwechsel und Referenzmonitor | Kein Routingwechsel. Verzögerung durch Rekonstruktion und Puffer. |
| L3 · Art-Net-Timecode aus Super Timecode Converter | ArtTimeCode UDP 6454 eingehend | Quell-IP, freie lokale IPv4, Stream-ID, Unicast | Zeit, Rate, Lücken, Sprünge, Stillstand und Altersvergleich | Pakete, Zeitbereiche, Portkonflikt, Fortschritt und Ausfall | 01, 10 und 11 Stunden, unterschiedliche Raten, Sendepausen und Wiederkehr | Kann mit anderen Empfängern um denselben Port konkurrieren. Kein Port-Sharing. |
| L4 · Separates MacBook mit grandMA3 onPC 2.5.1.1 | Optionaler OSC-Empfang auf freiem eigenen UDP-Port, ggf. N1 | [Testshow und Export](grandma3/README.md), Absender und dedizierter Ausgang | Heartbeat, selektierte Sequenz, letzte aktive Cue sofern geliefert | Synthetischer OSC-Heartbeat | Lua-Beispiel ausschließlich an freigegebener Testshow, Versionskompatibilität und Timerende prüfen | Keine Aussage zu Session oder Timecode-Slot. Zeitlich begrenzter Timer beansprucht OSC-Ausgang und Rechenzeit. |
| L5 · grandMA3 DMX-Key | Manuell, kein StageWatch-Port | Manuelle Systemcheck-Aufgabe | Bestätigung einer Person mit Prüfzeit | Systemcheck und Protokoll, kein Key-Adapter | Parameterfreigabe und tatsächliche Ausgabe durch Lichtverantwortliche bestätigen | Keine automatische Statusquelle und kein Zugriff auf den Dongle. |

Die finale Abnahme erfordert einen protokollierten Gesamtaufbau einschließlich mehrstündiger Probe, Ausweichverfahren und ausdrücklicher Freigabe. Ein einzelner erfolgreich geprüfter Datenweg genügt dafür nicht.

## Ergänzung H3 · Abnahme der Desktop-App 1.1

In einem abgestimmten Wartungsfenster pro Schritt Zeit, Mac, Systemversion, betroffene Ausgabe und Ergebnis protokollieren. [Automatisierte Vorprüfung](DESKTOP_REPORT.md) und [Updateanleitung](INSTALLATION_MACOS.md) beachten.

- [ ] Auf dem Ziel-M3-Max aus dem DMG installieren, Integrität, Gatekeeper und ersten Start bei getrenntem Internet und fehlendem Produktionsnetz prüfen. Autostart über die Systemeinstellungen kontrollieren.
- [ ] Mit Kopie einer freigegebenen Sicherung die Übernahme von Konto, Geräten, Phase und Layout prüfen. Import bei bereits vorhandenem Bestand auslassen. Produktionsfreigaben vor dem Verbinden vergleichen.
- [ ] App über Dock und Programme erneut aufrufen. Fensterliste, verschiedene Layouts, ⌘1 bis ⌘4, ⌘N, ⌘W, ⌘, und ⌃⌘F in jeder Ansicht prüfen. Mission Control und Vollbild auf externer Ausgabe kontrollieren. Bildschirm abziehen und erneut öffnen.
- [ ] Benutzerhandbuch, Dateiauswahl, JSON-Import und -Export, PDF und Diagnose-ZIP über das echte macOS-Fenster prüfen. Nur anonymisierte Testdaten verwenden.
- [ ] Alarmtest mit isoliertem Audioausgang durchführen. Bei mehreren, minimierten und geschlossenen Fenstern auf genau ein lokales Signal, das Badge, die Mitteilung und den Sprung zum Eintrag achten. Keine Übernahme des Tastaturfokus oder der Videoausgabe. Auch gesperrte Benachrichtigungsrechte prüfen.
- [ ] Echtes iPad über HTTPS verbinden und Browserrechte prüfen. Fenster schließen, WLAN und Interface wechseln, Schlaf- und Aufwachzyklus prüfen. Daten erst nach neuer Bestätigung verwenden.
- [ ] Beenden in der Show abbrechen. Außerhalb der Show beenden, Serverende prüfen und erneut starten. Längere Probe mit QLab, NDI-Multiview, Companion, Wireless Workbench, Super Timecode Converter und Show-Timer. Mehrstündige Last separat protokollieren.
