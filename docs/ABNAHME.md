# Abnahme vor der Karnevalsproduktion

**Status offen.** Softwaretests, Demo und isolierte Paketprüfungen reichen für die Freigabe im Showaufbau allein nicht aus. Diese Liste gehört zur Übergabe an die technische Leitung. Für den Einzeltest den [Ablauf der ersten Hardwareprobe](FIRST_REAL_WORLD_TEST.md) verwenden. Pro physischem Gerät, Empfänger und Signalweg ein [Prüfblatt mit Firmware, Messwerten, Grenzen und Gegenprobe](HARDWARE_VALIDATION.md) ausfüllen.

| Prüfkopf | Eintrag |
| --- | --- |
| Produktion, Datum, Ort | |
| Verantwortliche Leitung und Gewerke | |
| StageWatch-Version, Commit, Mac und macOS | |
| Datenbanksicherung und geprüfter Rückweg | |
| Netze, Clients und geplanter Betriebszeitraum | |
| Position der Einzelprotokolle und PDFs | |

## Rahmen und Zugänge

- [ ] Geschützte lokale Installation und tatsächlichen Signierungsstatus prüfen. Server und Menüleiste nach Start, Neustart, Netzwerkwechsel und Aufwachen beobachten.
- [ ] Getrennte Konten für Administration, Bedienung und Anzeige testen. Änderungen mit falscher Rolle müssen abgelehnt werden. Ablauf der Sitzung und erneute Anmeldung einplanen.
- [ ] Lokales HTTPS und WSS im Techniknetz mit gültigem Zertifikat vom iPad prüfen. Keine Zertifikatswarnungen übergehen. Keine Erreichbarkeit aus fremden Netzen vorsehen. Internetzugang für den Betriebstest trennen.
- [ ] Demo, Entwurf, Aktiv, Pausiert und Archiviert getrennt prüfen. Nur die autorisierte aktive reale Produktion darf ihre Geräte abfragen. Die Phase Pause bei laufender Aufzeichnung gesondert prüfen.
- [ ] Auf dem Hauptmonitor und iPad die verwendeten Layouts, die Sperre, Lesbarkeit, Hoch- und Querformat, lange Namen, Alarmüberlagerungen und Vollbild prüfen. Bei Bedarf Smartphone als Reserveanzeige testen.

## Geräte und Signalwege

- [ ] Router, alle VLANs und lokalen Quelladressen gegen den Netzplan prüfen. Referenz zuerst normal, dann bei gestörter Route und bei einzelnem Gerätedefekt vergleichen. ICMP-Filter ausschließen.
- [ ] Beide M4250 mit ihrem tatsächlichen Firmwarestand prüfen. SNMP-Leserechte, Zuordnung aller zwölf Ports, Uplinks, PoE, Zählerverlauf, Neustart und Ausfall eines Pflichtports kontrollieren. Managementoberfläche parallel beobachten.
- [ ] Companion-Version, HTTP-Freigabe, Statusklassen, reale Variablennamen und eindeutige Surface-IDs bestätigen. Alle vier Decks und die drei Docks einzeln zuordnen. Ablehnung bei fehlender Freigabe prüfen.
- [ ] Beide Sony-Kameras ausschließlich über Companion betreiben. Aufnahme, geschätzte Zeitbasis, Akkustand, externe Versorgung, Kartenschacht, Temperaturanzeigen und Datenalter mit Companion vergleichen. Keine Überhitzung provozieren. Verbindung und Wiederanlauf während REC prüfen.
- [ ] ATEM Constellation und SDI Pro ISO getrennt abgleichen. Program und Preview beider Ebenen, fehlende SSD vor Aufnahmebeginn, globales REC, Stopp im Sollzeitraum, Restzeit und vollständige ISO-Dateien nach Abschluss überprüfen. Keine laufenden Medien abziehen.
- [ ] Hisense mit Standby, HDMI-Wechsel, fehlender Quelle, getrenntem MQTT und tatsächlichem Bild vergleichen. Ein ausgewählter HDMI-Eingang genügt für den Bildnachweis nicht.
- [ ] Drei iPads und Apple TV anhand der tatsächlichen Show-Timer-IDs zuordnen. Online, Offline, Intervall und Reload-Hinweis gegen den Timer prüfen. Bild und Verhalten nach WLAN-Wechsel vor Ort kontrollieren.
- [ ] Drei NDI-Quellen und alle fünf Decoder namentlich zuordnen. Quellenausfall, falsche Auswahl, unpassendes Format und fehlende Ausgabe separat bewerten. Jeden Endbildschirm vor Ort prüfen. Keine zusätzlichen NDI-Empfänger durch StageWatch.
- [ ] Sechs QLXD4 mit unterschiedlichen Sender- und Batteriezuständen parallel zu Wireless Workbench testen. M32R mit dem vorhandenen Bedienprogramm abgleichen. Audio- und Funkqualität separat kontrollieren.
- [ ] QLab-Workspace, Cue-Liste, grandMA3-Rückmeldungen, Lichtausgabe sowie MIDI- und Art-Net-Timecode mit den Originalanzeigen vergleichen. Portkonflikt, Pause, Aussetzer, Sprung und Timecode-Bedarf prüfen. Fehlende Diagnose am DMX-Key und am Pult manuell ergänzen.

## Betriebsprobe und Rückfall

- [ ] Aufbau → Systemcheck → Einlass → Show → Pause → Show → Showende → Abbau mit zwei Browsern und am iPad durchspielen. Vorabregeln, fehlende Messwerte, Übergangszeiten, Folgefehler, Quittierungen und Neustart überprüfen.
- [ ] Die sechs [lokalen Alarmtests](ALARME.md) ohne neue Einträge in der echten Störungshistorie durchführen. Audioausgabe erst nach Prüfung des Signalwegs freigeben. Bei gesperrtem Ton bleiben visuelle Hinweise erforderlich.
- [ ] Reale Überwachungsereignisse im vereinbarten Probeaufbau prüfen. Anlass, Soll und Ist, Wiederholung, Eskalation, lokale und globale Stummschaltung, Mehrfachausfall, Erholung und erneuten Ausfall dokumentieren.
- [ ] Haupt-Mac mit QLab, Show-Timer, Wireless Workbench, Companion, Super Timecode Converter und Multiview über eine volle Probendauer vergleichen. CPU, Speicher, Netzlast, Prüfalter, Audioaussetzer, Frameverluste und Cue-Timing mit und ohne StageWatch protokollieren. [Lasttest](LASTTEST.md) und tatsächliche Testdauer ergänzen.
- [ ] WebSocket-Ausfall, fehlende Aktualisierung, Browser im Standby und Serverneustart testen. Letzten Stand und Wiederverbindung prüfen. Unabhängige Anzeigen der Gewerke als Rückfallebene vereinbaren.
- [ ] PDF-Protokoll und Wiederholung ohne alte Bestätigungen kontrollieren. Sicherung auf einer isolierten Testinstallation wiederherstellen, Produktionszustände und Konten prüfen. Diagnoseexport vor Weitergabe sichten.

**Abbruch und Nachtest.** Bei beeinträchtigter Wiedergabe, Steuerung oder Netzwerkstabilität die betreffende Prüfung aussetzen oder die Produktion pausieren. Betroffene Programme und die Rückkehr zum Ausgangszustand dokumentieren. Kritische Ausfälle ausschließlich in einer abgestimmten Probe nachstellen.

## Entscheidung

| Abweichung | Ersatzkontrolle | Verantwortlich | Nachtest und Ergebnis |
| --- | --- | --- | --- |
| | | | |
| | | | |

- [ ] Einzelprotokolle und noch offene [Einschränkungen](KNOWN_LIMITATIONS.md) geprüft
- [ ] Freigabeumfang, ausgenommene Funktionen und Rückfallverfahren festgelegt

Entscheidung der technischen Leitung ____________________<br>
Name, Datum und Unterschrift ____________________

### LACP am Haupt-Mac (offen)

Außerhalb der Show mit aktiver realer Testproduktion und freigegebenem Warnton beide Leitungen einzeln trennen und jeweils vor dem nächsten Versuch vollständig wiederherstellen. Zeit bis zur Warnung, Name, Ton, Quittierung, automatische Schließung und erneute Alarmierung protokollieren. Totalausfall nur isoliert prüfen. Bei Netzverlust die lokale Anzeige verwenden.

### Lokale Adresswechsel (Hardwaretest offen)

In einem isolierten Probenetz DHCP-Wechsel bei einer aktiven Produktion prüfen. Bei gemeinsam genutzter MAC nur eine VLAN-Adresse ändern. Empfänger, Ereignisprotokoll, Companion-Zugang und unveränderte Gegenstellen kontrollieren. Danach Adresswechsel bei beendetem Server und Wiederanlauf prüfen. Keine DHCP-Versuche im Showbetrieb.

### Adresskopplung Agent 0.6 (offen)

Im isolierten Lichtnetz die beiden Macs koppeln. Erst je eine Adresse, dann beide ändern. Bestätigte Zieladresse, drei Geräteadressen, Ereignis, Empfang der Messwerte und Wachschutz prüfen. Bei falschem Code, gesperrtem Broadcast oder widersprüchlicher Zuordnung darf keine fremde Adresse übernommen werden. Neustart, Stoppen, Widerruf und manuelle Adresse testen.


### Agent 0.7 (Hardwaretest offen)

Mit bereits gekoppeltem Agenten 0.6 die Haupt-App aktualisieren und die bestehende Zuordnung prüfen. Auf dem Licht-Mac die App ersetzen, denselben Benutzer verwenden und die Verbindung ohne neuen Vergleich kontrollieren. In einer separaten Testproduktion die neue Kopplung mit fünf Zeichen, Abbruch, Ablauf, gesperrtem TCP 9032 und Neustart prüfen. Die Betriebskopplung nicht lösen.
