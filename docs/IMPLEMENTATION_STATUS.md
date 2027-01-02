# Fortschrittsprotokoll

- Kurzform mit acht simulierten VLANs in fünf Breiten von 390 bis 1920 Pixeln geprüft. Die Badges blieben einzeilig, der Profilname Default ist sichtbar. Frontend, Komponentenprüfung, neun Chrome-Größen, 263 Python-Tests und WKWebView bestanden.
- Einzeilige VLAN-Badges mit acht simulierten VLANs und zwei Switches einschließlich Mehrfachbelegung in sechs Breiten von 390 bis 1920 Pixeln geprüft. Die Badges blieben jeweils 21 Pixel hoch. Frontend, Komponentenprüfung, neun Chrome-Größen, 263 Python-Tests und WKWebView bestanden.
- Acht VLAN-Farben aus der Profilansicht nach sRGB übertragen. Browserprüfung mit simulierten freien Ports bestätigt alle acht Farbwerte und den Umbruch bei 390 Pixeln. Frontend, Komponentenprüfung, neun Chrome-Größen, 263 Python-Tests und WKWebView bestanden. Keine zusätzlichen Geräteabfragen.
- Die Topologie fasst aktive LAG-Ports mit gegenseitiger LLDP-Zuordnung als „Auto LAG“ zusammen. Komponententest prüft beide Enden, abweichende Gegenports und vollständige Portdetails. Frontend, 263 Python-Tests, neun Chrome-Größen und WKWebView bestanden.
- LACP-Partner, VLAN-Portlisten und letzte Portbelegung getestet. Live bestätigen beide Switches ihre Aggregate und der Haupt-Mac beide Adapter. 263 Python-Tests, Frontend, Komponentenprüfung, neun Chrome-Größen und WKWebView bestanden. Während der Präzisierung des Portverlaufs verlor der erste Paketbau durch den neuen Frontend-Build eine Asset-Datei. Der Zwischenstand wurde verworfen und vollständig neu gebaut.
- Portwechsel auf einen zuvor belegten Anschluss mit Switch-Lesedaten nachgestellt. Dock und Stream Deck im gerenderten Port, früherer automatischer Eintrag ausgeblendet. Companion bestätigt beide Geräte am selben Standort. Separater Komponententest prüft manuelle Belegung und fehlende Bestätigung. Frontend, 261 Python-Tests und WKWebView bestanden.
- Network Docks als nummerierte Netzwerkgeräte, bestehende automatische Importe behalten ihre ID. Tests für wiederholten Abgleich, mehrdeutige Adressen und Deck-Zuordnung. Alle zwölf Ports im Browser geprüft. Frontend, 261 Python-Tests, Chrome in neun Größen und WKWebView bestanden.
- Die Produktionsliste kennzeichnet die im jeweiligen Fenster geöffnete Produktion mit türkisfarbenem Rahmen und „Geöffnet“. Der Überwachungsmodus bleibt separat sichtbar. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket f2417d8 geprüft. App war beendet, Gastport geschlossen. Phase Aufbau per SQLite lesend bestätigt. Nach Sicherung installiert und gestartet. Prozesse, Server, Dateien, SQLite und 49 Geräte geprüft. Keine bekannten Fehler der Markierung. Nächster Schritt ist die Kontrolle der laufenden GitHub Actions.

- Ohne Priorisierung sortiert das Dashboard alle Geräte alphabetisch mit natürlicher Zahlenfolge. Der Produktionswechsel erfolgt auf allen Seiten über **Produktion → Produktionen → Öffnen**. Das Auswahlfeld in der Kopfzeile entfällt. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket 0169649 im Aufbau nach Sicherung installiert und neu gestartet. Prozesse, Server, ausgelieferte Dateien, Datenbankintegrität und Produktion mit 49 Geräten geprüft. Nächster Schritt ist die Kontrolle der laufenden GitHub Actions. Keine bekannten Fehler dieser Änderung.

- Dashboard sortiert innerhalb der Prioritätsgruppen nach deutschem Gerätenamen mit natürlicher Zahlenfolge. Technische Fehler bleiben phasenunabhängig sichtbar. Produktionsauswahl nur auf den übrigen Seiten. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket ace0e95 nach Sicherung im Aufbau installiert und neu gestartet. Prozesse, Server, Frontend-Dateien, SQLite und 49 Geräte geprüft. GitHub-Prüfungen bei Abnahme noch offen. Nächster Schritt ist die Kontrolle der CI-Ergebnisse. Keine bekannten Fehler der Sortierung.

- Licht-Agent nach Update mit bestehender Kopplung geprüft. UDP 9032 mit bestätigtem Adressabgleich und UDP 9031 mit Lebenszeichen und Antwort passiv beobachtet. Automatische lokale Adresswahl einschließlich Offline-Fallback und manueller Ausnahme geprüft. 261 Python-Tests, Frontend, neun Chrome-Größen und WKWebView bestanden. Keine Netzänderung oder neue Kopplung. Echter DHCP-Wechsel offen.
- Deaktivierte Companion-Module melden eine Warnung. Keine Variablenabfragen bis zur erneuten Aktivierung. Eine vom aktiven Modul gemeldete Trennung bleibt ein Fehler.
- Aktueller main-Stand inklusive Licht-Agent-Änderungen. 259 Tests, Frontend, WKWebView und neun Chrome-Größen bestanden. Die erste gemeinsame Browserprüfung hatte noch das Adressfeld aus dem Zwischenstand angezeigt. Nach Neubau bestanden. Paket e4e5b7b vollständig gebaut, signaturgeprüft, nach privater Sicherung im Abbau installiert und neu gestartet. App, Server, ausgelieferte Dateien und SQLite-Integrität geprüft. Live-Abgleich von 49 Geräten, 18 online nach Dashboardlogik. Ein deaktiviertes Modul meldet jetzt Warnung statt Fehler. Kein externer Schreibzugriff. GitHub-Prüfungen des App-Stands bei Abnahme noch offen. Nächster Schritt ist der Hardwaretest der nicht antwortenden Geräte bei Wiederaufbau.

- Verknüpfte grandMA3- und DMX-Key-Geräte übernehmen Sender- und Empfangsadresse vom Licht-Mac. Die Adressen werden nur am Rechner bearbeitet. Der System Monitor kommt ausschließlich vom Agenten. Agent 0.1 und 0.2 (SWA1) werden nicht mehr unterstützt. 258 Tests und Frontend-Build bestanden. Hardwareabnahme offen.

- Show-Timer und Companion werten gültige Einträge unabhängig von lückenhaften Nachbarn aus. Fehlende Zusatzwerte bei Sony, Hisense, Shure, IEM, BirdDog und M4250 lassen bestätigte Verbindungen bestehen. Unbekannter HF-Status bestätigt keine Freigabe. Fehlender Pflichtportstatus warnt, bestätigter Linkverlust bleibt ein Fehler.
- Stand 70d555f auf main. Erster Testlauf mit gesperrtem HTTPS-Testport, danach isolierter Paketstand mit 259 bestandenen Tests, Frontend-Build, neun Chrome-Größen und WKWebView geprüft. Durch e4e5b7b ergänzt und abgenommen, siehe oben. Kein bekannter Testfehler offen. Hardwareabnahme für nicht erreichbare Geräte ausstehend. Keine NDI-Empfänger gestartet.

- Licht-Agent 0.7.0 und Haupt-App zeigen bei neuen Kopplungen fünf Zeichen zum Vergleich an. Vorhandene Kopplungen aus 0.6 bleiben gültig. [Einrichtung](LIGHT_AGENT.md). 253 Python-Tests, Frontend, Chrome in neun Größen, Swift/Python-Loopback mit Kurzcode und UDP sowie universelle Agent-DMG bestanden. Echte Neukopplung und Agent-Update auf dem Licht-Mac offen. Bestehende Kopplung nicht lösen.

- QLab OSC erkennt unnummerierte Cues über /cue_id/. Fehlende Playhead-Daten lassen die bestätigte Kommunikation und die Liste laufender Cues bestehen. 252 Tests bestanden. Direkter QLab-Lesetest mit leerer Nummer und gültigem Namen erfolgreich. Vor dem Update waren die beiden NDI-Quellen angekündigt und im Abbau grün, aber intern durch QLab blockiert.

- Licht-Agent 0.6.0 und Haupt-Mac finden sich nach einmaliger Kopplung bei geänderten IPv4-Adressen im selben Lichtnetz wieder. Feste Zieladresse weiterhin möglich. [Einrichtung](LIGHT_AGENT.md). 251 Tests mit lokalem Testport bestanden, vorher HTTPS-Bindung in der Sandbox gesperrt. Swift/Python-Loopback, simulierte Adresswechsel, Signatur und universelle Agent-DMG geprüft. Chrome in neun Größen mit Kopplung im Entwurf und WKWebView bestanden. Der Browsertest wartet vor der QLab-Abfrage auf die erste simulierte Beobachtung. Echte Zwei-Mac-Probe offen.

- QR-Direktansicht über HTTP ohne Zertifikat. Ausschließlich lesend, auch mit Sitzungscookie. „Anmelden“ wechselt vor der Eingabe zu HTTPS. 248 Tests bestanden, drei WebSocket-Bibliothekswarnungen. Chrome im iPad-Format mit regulärer Zertifikatsprüfung für die Direktanzeige, temporärer Testausnahme für die Anmeldung. Gast → Admin → Gast erfolgreich. WKWebView bestanden. Physisches iPad offen.

- Fernzugriff mit eigener HTTPS-Gastansicht. 246 Tests bestanden, drei Deprecation-Warnungen der WebSocket-Bibliothek. Testhänger beim Abschalten offener Verbindungen und SQLite-Thread im Testaufbau korrigiert. HTTPS und WSS über Loopback mit Test-CA verifiziert. iPad-Kontomenü nach Überlagerung korrigiert. Chrome mit temporärem TLS-Testprofil und Testzertifikatsausnahme für die UI prüfte Gast → Admin → Gast sowie Anmelden in sechs Breiten. Regulärer Browsertest in neun Größen und WKWebView bestanden. Echte iPad-Vertrauensstellung und Zugriff über die Hardware-Netze offen. Kein produktiver Fernzugriff aktiviert.

- Produktionsaustausch mit Historie akzeptiert die Systemereignisse für LACP und lokale IPv4-Wechsel. Adapterbindungen bleiben lokal. Der zusätzliche Exportversuch zeigte eine veraltete Prüfung der Systemnummern. Nach Korrektur 244 Tests einschließlich HTTP-Rückimport und Frontend-Build bestanden. Erstes Paket nicht ausrollen. Nachfolger mit korrigierter Historie verwenden. GitHub-Prüfungen des Zwischenstands 9564700 gestartet.

- Automatischer IPv4-Abgleich am Haupt-Mac für aktive reale Produktionen. Getrennte Zuordnung von Adaptern, LAG und VLANs mit Ereignisprotokoll. [System](SYSTEM.md) beschreibt Grenzen und Abnahme. 243 Tests und Frontend bestanden. Adresswechsel von WLAN und Art-Net an einer flüchtigen Datenkopie simuliert, nur betroffene Felder aktualisiert. Kein echter DHCP-Wechsel. Hardwareprobe offen.

- LACP am Haupt-Mac überwacht bond0 im Sekundentakt. Bei Verlust der Redundanz warnt StageWatch, bei Totalausfall folgt ein kritischer Alarm. Siehe [System](SYSTEM.md). 238 Tests, Frontend und isolierter WKWebView-Test bestanden. Paketbau samt Signatur, Upgrade, WKWebView und DMG bestanden. Lokal nach privater Sicherung installiert. Prozesse, Startseite, Frontend, Datenbankintegrität und Produktion geprüft. Health-API ohne Anmeldung 401. Installierte App meldete en33 inaktiv und schloss nach 9 s bei 2/2 automatisch. Abbau ohne Ton. Isolierter Zeitversuch nach Korrektur des Row/Tupel-Vergleichs: 0,90 s bis Warnung, 1,01 s bis kritisch, 1,00 s bis Schließung (jeweils ab simuliertem Zustandswechsel, ohne Oberfläche). Kontrollierte Hardwareabnahme mit Ton bleibt offen. CI für 3ad4059: [StageWatch](https://github.com/Wiwaltill/StageWatch/actions/runs/52641678820) fehlgeschlagen beim Außenklick wie auf dda63c5, [macOS](https://github.com/Wiwaltill/StageWatch/actions/runs/52641678868) bestanden.

- Der Browsertest wartet vor dem Außenklick auf das Ende der automatischen Einrichtung. Der erste lokale Lauf scheiterte später beim simulierten QLab-Passcode. Wiederholung nach Anpassung in Chrome in neun Größen bestanden, 238 Python-Tests und Frontend erneut grün. Keine App-Änderung.

- Menüleistenfenster und App-Dialoge schließen bei Außenklick. Escape schließt den obersten Dialog. Kritische Meldungen bleiben über „Alarm öffnen“ erreichbar. 235 Tests, Chrome in neun Größen und WKWebView bestanden. Isolierter Alarm über einem Formular ohne Quittierung oder Stummschaltung verkleinert, wieder geöffnet und bei neuem Alarm erneut angezeigt. Manueller Außenklick in andere macOS-Apps noch offen.

- Das Menüleistenfenster zeigt den Wachschutz für Haupt-Mac und Licht-Mac getrennt über die vorhandenen Statusmeldungen.

- „Alle quittieren“ erfasst alle noch unquittierten aktiven Meldungen der ausgewählten Produktion einschließlich Informationen, Folgefehlern und stummgeschalteten Meldungen. 235 Tests, WKWebView, Paket und Installation geprüft. Zwei Chrome-Versuche mit extern eingefügten Testdaten ohne sichtbare Meldungen. Über den Testserver bestanden beide Fälle mit gemischten und ausschließlich informativen Meldungen.

- Mehrfaches Quittieren derselben Störung erhält den ersten Zeitstempel. Die geschlossene Menüleiste bereitet die Geräteliste erst beim Öffnen auf.

Statuswerte sind Offen, In Bearbeitung, Implementiert, Automatisch getestet, Hardwaretest ausstehend, Blockiert und Abgeschlossen. Die letzte Zeile pro Paket ist maßgeblich. Automatische Tests ersetzen keine Hardwareabnahme.

| Paket | Stand | Nachweis oder nächster Schritt |
|---|---|---|
| ATEM ISO · Datenträger | Live geprüft | RTMD 0x000C und RTMS 3 passiv empfangen. Zweite T9-Meldung mit korrigiertem Decoder als verbunden und aufzeichnend erkannt. Erster Testlauf mit fehlender SSD-Verlustwarnung, Leerwert für verschwundenes Arbeitsvolume wiederhergestellt. 229 Tests und WKWebView bestanden. Chrome nach Timeout beim simulierten QLab-Dialog im zweiten Lauf fehlerfrei. Paket, Installation, HTTP, Frontend, SQLite und Aufbauphasen geprüft. |
| ATEM ISO · Aufnahmedauer | Hardwaretest ausstehend | 221 Python-Tests, darunter wiederholte RTMR-Werte, Korrektur und Neustart der Aufnahme. Frontend und WKWebView bestanden. Chrome nach Timeout im simulierten QLab-Dialog bei Wiederholung in neun Größen bestanden. Mac-Paket geprüft und nach Sicherung installiert. Prozesse, HTTP, Frontend, SQLite und beide Aufbauphasen geprüft. |
| M4250 Portbelegung und PoE | Live geprüft | Beide Switches, acht PoE-Ports je Switch, zwei Verbindungswege über LLDP. 193 Tests nach Korrektur der Zyklusprüfung, Chrome und WKWebView bestanden. Isolierter Live-Test mit vervollständigten Testzeilen bestätigt Watt und Nachbarn. |
| M4250 SHA512/authNoPriv | Live geprüft | Auf beiden Switches je zwölf Portnamen und Zähler gelesen. 189 Tests, Chrome, WKWebView und eingebetteter SNMP-Starttest bestanden. Keine Schreibbefehle. PoE-Zuordnung bleibt offen. |
| M4250 SHA/authNoPriv | Hardwaretest ausstehend | 188 Tests, WKWebView und Paket bestanden. Chrome beim ersten Schließen nach den Prüfungen abgebrochen, Wiederholung erfolgreich. Lokale Installation geprüft, 48 Geräte unverändert. Zugang und Portnamen je Switch noch live prüfen. |
| Sennheiser SR IEM G4 | Lesend geprüft | Firmware 1.2.0 beantwortete fünf GET-Anfragen. 185 Tests, Chrome und WKWebView bestanden. Lokaler UDP-Test zunächst durch Sandbox blockiert, durch isolierten Test der gesendeten Bytes ersetzt. HF-Mute nur simuliert. |
| BirdDog PLAY Empfang | Live geprüft | 183 Tests, Chrome und WKWebView bestanden. Beide PLAY mit Firmware 1.0.34 per Ping und Status-GET geprüft. Isoliertes Dashboard mit aktuellen Messwerten grün bei 1080p30 und 1080p25, kein HDMI-Status im Signalweg. |
| Signalwege ohne Bildbestätigung | Automatisch getestet | 183 Tests, Chrome und WKWebView bestanden. Simulierter Decoder mit Testbeamer zeigt den verbundenen Ausgang ohne Bildstatus oder Bestätigung. |
| Magewell-Betriebszustand | HDMI 1 geprüft | 183 Tests, Chrome und WKWebView bestanden. HDMI 1 mit echten API- und Ping-Werten im isolierten Dashboard grün, QLab 1 mit 1080p30. HDMI 2 und SDI ausstehend. |
| Magewell-Zugänge | Hardwaretest ausstehend | 178 Tests, Frontend, WKWebView und macOS-Build bestanden. Chrome zunächst ohne direkte Prüfungen im Entwurf, anschließend mit drei simulierten Geräten erfolgreich. Installation und Neustart im Aufbau geprüft, 47 unveränderte Geräte. Reale Anmeldung nach lokaler Eingabe offen. |
| 1.1 BirdDog PLAY | Automatisch getestet | 176 Tests und WKWebView bestanden. Zwei PLAY live per GET mit 1080p25 und 1080p30 geprüft. Magewell HDMI 1 antwortet mit Code 37. Kein Anmeldeversuch, keine zusätzliche NDI-Verbindung. |
| 1.1 Modulstatus | Automatisch getestet | 171 Python-Tests, JS-Statusfälle für 17 Adapter, neun Browsergrößen und WKWebView bestanden. Companion lesend geprüft. Constellation verbunden, SDI Pro ISO mit Verbindungsfehler. ISO im verbundenen Zustand nur simuliert. |
| 1.1 Dialoglayout | Automatisch getestet | 171 Tests, WKWebView und Pakettest bestanden. Acht Dialoge in Chrome bei 1440 × 800, 820 × 650, 390 × 670 und 740 × 410. Nach anfänglichen Testfehlern Fensterwechsel und Scrollposition getrennt geprüft, zwei Zeichenzyklen abgewartet und Alarm ohne Kopfzeile berücksichtigt. |
| 1.1 Seitenlayout | Automatisch getestet | 171 Tests, WKWebView, neun Dashboardgrößen. Menüseiten bei 390, 820, 1440 und 2560 px getestet. Auswahlsymbole nach Sichtprüfung mit CSS statt eingebetteten Bildern dargestellt. |
| 1.1 Systemseiten | Automatisch getestet | 171 Tests, WKWebView und neun Browsergrößen. Alle fünf Systemseiten bei 390, 820 und 1440 px auf Breite, Spalten und Überlauf geprüft. |
| 1.1 Integrationsübersicht | Automatisch getestet | 171 Tests, WKWebView und neun Browsergrößen. Abstand und Textumbruch bei 390, 820 und 1440 px geprüft. |
| 1.1 Abstände und Timecode | Automatisch getestet | 171 Tests, WKWebView und neun Browsergrößen. Timecode-Karten mit simulierten Quellen zusätzlich bei 390, 435, 820 und 1440 px auf Überlauf geprüft. |
| 1.1 Offene Einstellungen aller Integrationen je Produktion anzeigen | Automatisch getestet | Integrationen zeigen fehlende Angaben pro Gerät mit direktem Einstieg in die Bearbeitung. 171 Tests, neun Browsergrößen und WKWebView bestanden. Keine Übernahme von IPs zwischen Produktionen. |
| 1.1 Lesende Geräteprüfungen ohne Zieladresse vorbereiten | Automatisch getestet | Vorlage und Einrichtung bereiten QLXD4, M4250, Licht-Mac und passives grandMA3 OSC vor. Keine angenommene USB-Verbindung. Nach Korrektur eines Importzyklus 171 Tests bestanden. Hardwareabnahme offen. |
| 1.1 Erwartungsmatrix automatisch nach Geräteprüfung und Phase vorbelegen | Automatisch getestet | Automatische Vorgaben werten Mac-Prozesse und NDI-Ankündigungen direkt aus und prüfen Decoder und Multiview im Systemcheck und in der Show auf Signal. Eigene Regeln bleiben vorrangig. 170 Tests, neun Browsergrößen und WKWebView bestanden. |
| 1.1 Erwartungsmatrix mit der Geräteliste synchronisieren | Automatisch getestet | Die Erwartungsmatrix nutzt den Gerätebestand der Geräteübersicht ohne Suchfilter. Gelöschte Geräte entfallen auch aus Auswahl und Bearbeitung. Hinzufügen und Löschen bei geöffneter Matrix im Browser getestet. 160 Tests, neun Browsergrößen und WKWebView bestanden. |
| 1.1 Erreichbaren Swissonic Stage Router im Dashboard grün anzeigen | Automatisch getestet | Ein aktueller erfolgreicher Ping des Swissonic Stage Routers zählt in der Online-Kachel und im Filter. Die Beschriftung „Erreichbar“ bleibt erhalten. 160 Tests, JS-Tests, neun Browsergrößen und WKWebView bestanden. |
| 1.1 NDI-Signalwege automatisch aus Decoder-Status ableiten | Automatisch getestet | Direkte Decoderantworten ordnen aktuelle Quellen und Empfangsstatus getrennt vom Plan zu. 160 Tests, neun Browsergrößen und WKWebView bestanden. Simulierter Quellenwechsel mit Planabweichung im Browser bestätigt. Alle fünf realen Decoder beim Test offline, Hardwareabnahme offen. |
| 1.1 BirdDog und Magewell direkt mit Ping und Geräte-API überwachen | Automatisch getestet | Direkte Decoderprüfung mit getrenntem Ping, API- und Signalstatus. 158 Tests, JS-Anzeige, neun Browsergrößen und WKWebView bestanden. Fünf Decoder in Karneval-Produktionskopie eingerichtet und lesend geprüft. Alle offline, positive Hardwareabnahme offen. |
| 1.1 NDI-Quellen anhand der Bonjour-Präsenz online oder offline anzeigen | Automatisch getestet | Sichtbare NDI-Namen zählen grün zu Online, fehlende rot zu Fehler. Bei ausgefallener Suche bleibt der Status unbekannt. 155 Tests, JS-Anzeigetests, neun Browsergrößen und WKWebView bestanden. Alle drei Karneval-Quellen passiv gefunden. Offline mit Testdaten geprüft. |
| 1.1 Show-Timer-Clients mit einheitlichem Namenspräfix anzeigen | Automatisch getestet | Show Timer · erscheint vor Clientnamen in der Anzeige. Originalnamen bleiben für Bearbeitung und Synchronisation erhalten. 154 Tests, JS-Tests, neun Browsergrößen und WKWebView bestanden. |
| 1.1 Online-Einträge im FOH-Dashboard durchgehend grün anzeigen | Automatisch getestet | Statuspunkt und Text verwenden dieselbe grüne Kategorie wie die Online-Kachel. Browser prüft beide Farben. 154 Tests, neun Browsergrößen und WKWebView bestanden. |
| 1.1 Laufende Apps und bestätigte Verbindungen in der Online-Kachel zählen | Automatisch getestet | Online-Zähler und Filter berücksichtigen Läuft, Modul verbunden und Verbunden. Technischer Status bleibt separat. 154 Tests, JS-Tests, neun Browsergrößen, WKWebView und Pakettest bestanden. Lokales Update einschließlich Framevergleich installiert und Neustart geprüft. |
| 1.1 MTC und Art-Net im Dashboard in Frames vergleichen | Automatisch getestet | Laufend geschätzte Abweichung und direkter Vergleich der angezeigten Endframes für eindeutige Paare gleicher Gruppe und Rate. 154 Tests, JS-Vergleichstests, neun Browsergrößen und WKWebView bestanden. Simulierter MTC-Vorsprung von einem Frame im Dashboard bestätigt. |
| 1.1 Letzten empfangenen Timecode im Dashboard behalten | Automatisch getestet | FOH und Widget zeigen bei unterbrochenem MTC oder ArtTimeCode den letzten empfangenen Frame mit Quelle und Phasenwarnung. 154 Tests, WKWebView und neun Browsergrößen bestanden. Simulierter MTC-Stopp im Dashboard bestätigt, keine Zeitgeber gesteuert. |
| 1.1 Elgato-Dock-Abhängigkeiten über Companion-Standorte abgleichen | Automatisch getestet | Standortvariablen per GET auswerten, bei eindeutigen Paaren Dock-Verknüpfungen nachführen und bei Local lösen. 154 Tests, neun Browsergrößen und WKWebView bestanden. In der Produktionskopie zwei korrigierte Zuordnungen und das Entfernen des unbenutzten dritten Docks geprüft. |
| 1.1 Blockierende Geräte beim Löschen benennen | Automatisch getestet | Löschmeldung nennt alle blockierenden Geräte mit Beziehungsart sowie Netzwerkreferenzen. 18 API- und Adaptertests bestanden. |
| 1.1 Alle Companion-Surfaces unabhängig vom Gerätetyp übernehmen | Automatisch getestet | Modellfilter entfernt, getrennte Surfaces explizit als offline anzeigen. 152 Tests, Status-Anzeigetest, neun Browsergrößen und WKWebView bestanden. In der Produktionskopie alle acht Surface-Zuordnungen und Einzelstatus über GET bestätigt, fünf verbunden. Keine zusätzlichen NDI-Streams. |
| 1.1 Show-Timer-Displays automatisch übernehmen und Offlinezustand anzeigen | Automatisch getestet | Displayliste per lokalem GET alle 15 Sekunden außerhalb der Show abgleichen. Nur bestätigte Löschungen automatisch verwalteter unveränderter Displays ohne Verweise übernehmen. 152 Tests, Anzeigeprüfung, neun Browsergrößen und WKWebView bestanden. Karneval 2027 meldet derzeit keine Displays. Offline und Löschen mit Testdaten geprüft, Hardwareprobe offen. |
| 1.1 Stream Decks automatisch aus Companion synchronisieren | Automatisch getestet | Alle 30 Sekunden lesender Abgleich außerhalb der Show. Neue Decks automatisch anlegen, unveränderte automatisch angelegte Geräte ohne Verweise nach zweimaligem Fehlen entfernen. 149 Tests, neun Browsergrößen und WKWebView bestanden. Karneval 2027 per GET geprüft, alle vier Einzelstatus stimmen mit der Liste überein, drei verbunden. Löschung nur mit Testdaten geprüft. |
| 1.1 Dock-Status unabhängig vom Stream Deck anzeigen | Automatisch getestet | Companion-Verbindungen erscheinen ausschließlich beim Stream Deck. Ein Dock ohne eigene Prüfung bleibt in der Geräteliste nicht konfiguriert. Regression mit simulierter Surface, 148 Tests und neun Browsergrößen bestanden. |
| 1.1 Companion-Lesetoken auf dem Mac privat speichern | Automatisch getestet | Die installierte Mac-App ersetzt die bisherige RAM-Lösung durch eine separate Klartextdatei pro Ursprung (0700/0600), mit lokalem Entfernen. Companion weiterhin nur per GET. 148 Tests, Prozesswechsel mit Testschlüssel, neun Browsergrößen und WKWebView bestanden. Echter Key muss einmal lokal eingegeben werden. |
| 1.1 MTC und ArtTimeCode nach Fortschritt und Phasenbedarf bewerten | Automatisch getestet | Anzeige und Alarme für dedizierte Timecode-Signale getrennt. 147 Tests und neun Browsergrößen bestanden. Erster Testlauf mit fehlendem Gerätetyp im Scheduler korrigiert. Liveprüfung in Aufbau bestanden. Zunächst beide unbekannt ohne Pakete, dann beide grün „Läuft“ bei 25 fps in einer isolierten Browseransicht der zwei Produktionseinträge mit echten Eingangsdaten. Art-Net passiv mitgelesen, MTC über CoreMIDI. Phasenwechsel nur simuliert. Installierte App neu gestartet, 46 Konfigurationen unverändert. |
| 1.1 Lokales Haupt-MacBook aus Geräteübersicht und Dashboard ausblenden | Automatisch getestet | Der Vorlageneintrag bleibt für Abhängigkeiten erhalten. 45 sichtbare Geräte, MacBook Licht weiterhin aufgeführt. 145 Python-Tests und neun Browsergrößen bestanden. |
| 1.1 ArtTimeCode-Sender von lokalen Broadcast-Zielen trennen | Automatisch getestet | Art-Net-Suche wertet lokale Broadcast-Ziele und vorhandene StageWatch-Sockets aus. Absenderprüfung bleibt strikt. 145 Tests einschließlich 25-fps-Broadcast bestanden. |
| 1.1 Companion-Lesetoken nur im Server-Arbeitsspeicher halten | Automatisch getestet | Keychain-Zugriff und Token aus Umgebungsvariablen entfernt. Nach dem Neustart Lesetoken erneut eingeben. 144 Tests bestanden. |
| 1.1 Multiview als App und NDIMultiview als Prozess erkennen | Automatisch getestet | Multiview in App-Erkennung, Vorlage, Geräteeditor und Systemüberwachung vereinheitlicht. NDI-Sender separat belassen. 144 Python-Tests und neun Browsergrößen bestanden. |
| 1.1 NDI-Namen beim Produktionsaustausch erhalten | Automatisch getestet | Signalzuordnungen und Grenzen der passiven Erkennung dokumentiert. Export-Rundlauf, Teilbefunde und 143 Tests bestanden. Livevergleich bei laufender Timeline und Surface-Freigabe noch ausstehend. |
| 1.1 Companion-Lesetoken im Schlüsselbund und automatische Surface-Zuordnung | Automatisch getestet | Origin-gebundener GET-Test und eindeutige Stream-Deck-Zuordnung, Dock ohne IP als indirekter Teilbefund. 143 Tests und neun Browsergrößen bestanden. Erfolgreicher Hardwareabruf mit Lesetoken ausstehend. |
| 1.1 Laufenden MIDI- und Art-Net-Timecode passiv erkennen | Automatisch getestet | Eindeutige laufende Signale ergänzen leere Zuordnungen. Bestehende Empfänger werden im Server wiederverwendet, belegte Ports bleiben unangetastet. 141 Tests bestanden. |
| 1.1 NDI-Sender über Bonjour ohne Videostream erkennen | Automatisch getestet | NDI-Quelle anhand eindeutiger Ankündigungen zuordnen oder im Editor wählen. Keine Aussage über Bildfluss. 140 Tests bestanden. |
| 1.1 Super Timecode Converter | Automatisch getestet | Kompatible Prozessnamen und korrigierte Vorlage. 139 Python-Tests bestanden. |
| 1.1 Automatische Prüfauswahl | Automatisch getestet | Modellwechsel, Companion-Quelle und manuelle Korrektur in Chrome bestanden. Erster Lauf prüfte ein verstecktes Feld statt der Checkbox, Test korrigiert. Hardwareabnahme separat. |
| 1.1 Geräteeditor und Infozeile | Automatisch getestet | Abstand beim Scrollen, Dialogebene, Prüfungsraster und Demo-Bedingung bei 820 und 1440 Pixeln geprüft. |
| 1.1 Companion-Betriebsstatus | Automatisch getestet | 138 Tests, Frontend und nativer Test bestanden. Sony live bestätigt, positiver Hisense-Fall simuliert. |
| 0.3 | Abgeschlossen | 32 Tests, bisheriger Hauptzweig 4f14aa7 |
| 0.4 | In Bearbeitung | Aktivierungsgrenze, Alarmierung |
| 0.5 bis 0.10 | In Bearbeitung | Geräte- und Systemadapter separat prüfen |
| 0.11 bis 0.14 | Offen | Betriebssicherheit, App, Oberfläche und Lasttest |
| 1.0 | Blockiert | Hardwareabnahme und ausdrückliche Freigabe fehlen |
| Produktionsfreigabe | Automatisch getestet | Schema 4, Aktivierung und Demo-Isolation mit separatem Regressionstest |
| 0.4.0 | Automatisch getestet | Lokale Alarmtöne und Testalarme, Eskalation, quittierbare Dialoge und Verbindungswarnung |
| 0.5.0 | Automatisch getestet | Mac-Messwerte, Prozessauswahl, Verläufe und Grenzwerte |
| 0.6.0 | Automatisch getestet | M4250 SNMP-GET mit Profilbindung, Portzähler und Topologie |
| 0.7.0 | Automatisch getestet | ATEM und Sony über Companion mit Recording-Übersicht und belastbaren REC-Regeln |
| 0.11.0 · Zugriff | Automatisch getestet | Lokale Ersteinrichtung, Konten, Rollen und Sitzungen für HTTP und WebSocket |
| 0.9.0 | Automatisch getestet | QLab-Lesezugriff, passive Zeitquellen und optionaler grandMA3-Heartbeat |
| 0.11.0 · Datenbank | Automatisch getestet | SQLite-Sicherungen mit Integritätsprüfung, Rotation und geschützter Wiederherstellung |
| 0.8.0 | Automatisch getestet | Magewell, BirdDog und lokale Multiview-Diagnose ohne NDI-Abonnement |
| 0.10.0 | Automatisch getestet | Shure QLXD4 und Midas M32R mit lesender Diagnose und Funkübersicht |
| 0.12.0 | Automatisch getestet | Native arm64-Menüleiste, gebündelter Server, DMG- und ZIP-Build samt Smoke-Test |
| 0.11.0 · Selbstüberwachung | Automatisch getestet | Prüfschleifen überwachen, Datenbanksperren erkennen und Diagnose ohne Rohdaten exportieren |
| 0.11.0 · Produktionstransfer | Automatisch getestet | Versionierte Produktionsexporte, Duplikate und validierter Import mit neuen Referenzen |
| 0.14.0 · Prüfplanung | Automatisch getestet | Unabhängige Gerätejobs, begrenzte parallele Abfragen, Backoff und WebSocket-Cache |
| 0.13.0 · Dashboard | Automatisch getestet | 18 Widget-Typen, Layouts je Produktion, Sperre und Netzwerkdurchsatz |
| 0.14.0 · Fehlerszenarien | Automatisch getestet | Simulierte Ausfälle, konkurrierende Quittierungen und wiederholte Phasenwechsel |
| 0.13.0 · Monitor | Automatisch getestet | Gruppierte Navigation, Monitorbetrieb und responsive Browserprüfung mit Serverausfall |
| 0.12.0 · Mac-CI | Automatisch getestet | Python 3.12 aus dem verfügbaren arm64-Runnerbestand auswählen |
| Dokumentation · Betrieb | Automatisch getestet | Schnellstart, Benutzerhandbuch, Alarm- und Bedienhinweise mit geprüften Verweisen |
| Dokumentation · Hardware | Automatisch getestet | Gerätematrix und zwölfstufiger Ablauf für die erste Hardwareabnahme |
| 0.13.0 · Browser-CI | Automatisch getestet | Playwright-Prüfung auf unterstütztem Ubuntu 24.04 ausführen |
| 0.14.0 · Lastmessung | Automatisch getestet | Automatisierbarer Dauertest und zwei Messreihen bis 500 Objekte mit drei Browserclients |
| 0.4.0 · Alarmdialog | Automatisch getestet | Geräteansicht direkt im kritischen Dialog ohne Überlagerung des Editors |
| 0.14.0 · Robustheit | Automatisch getestet | Ungültige Zahlen isolieren, älteren Verlauf abrufen und unquittierte kritische Fälle erhalten |
| Dokumentation · Architektur | Automatisch getestet | Betrieb, Migrationsweg, technische Entscheidungen und Anweisungen zur Fortsetzung aktualisieren |
| 1.0.0-rc.1 | Automatisch getestet | Kandidatenversion für die Abnahme nach 112 Tests und erfolgreichem Frontend-Build |
| Browserprüfung | Abgeschlossen | Sieben Größen, Menüziele, Widget-Persistenz, Vorlage und Serverstopp. Fehler bei Menüabdeckung und doppelter Phasenleiste behoben |
| Mac-Build | Automatisch getestet | Workflow 52168569346 und lokaler Smoke-Test mit ad hoc signiertem Paket erfolgreich |
| Dokumentation und Übergabe | Abgeschlossen | [Bericht und Einzelnachweise](ABSCHLUSSBERICHT.md), [Entwurf PR 1](https://github.com/Wiwaltill/StageWatch/pull/1) |
| 1.0.0-rc.1 | Hardwaretest ausstehend | 112 Tests, Typprüfung, Build, Browser- und Lastmessungen abgeschlossen. Mac- und Browser-CI für 01e931c erfolgreich |
| 1.0.0 | Blockiert | Erst nach dokumentierter Generalprobe, Hardwareabnahme und ausdrücklicher Freigabe des Benutzers |

## 1.1.0-rc.1 · Desktop

| Arbeitspaket | Stand und Nachweise |
| --- | --- |
| Desktopauftrag und Ausgangsstand für 1.1 sichern | Basis, Architektur, Vorarbeiten und Desktopauftrag geprüft und neuen Auftrag im Wortlaut übernommen. |
| FOH-Messreihen und getrennte Demo-Signale bereitstellen | RX und TX je Zeitpunkt summiert, Lücken erhalten, getrennte Demo-Quellen für Recording, Timecode und Kurven sowie begrenzte Historie geprüft. |
| Dashboard nach Variante A und horizontale Navigation umsetzen | Vier Statusfilter, Live-Widgets, Diagramme, Seiten, Desktop-Brücke und fensterbezogene Layoutauswahl ergänzt. Browserprüfung auf neun Größen einschließlich korrigierter iPad-Navigation bestanden. |
| Menüleistenstatus und zentrale lokale Alarmierung integrieren | SQLite-Prüfung, privater Statuskanal, Popover, stille Mitteilungen und eine gemeinsame Audioausgabe. Sechs Python-Tests und verdeckter AppKit-Test bestanden. |
| Lokale WKWebView-Fenster und Wiederherstellung ergänzen | Mehrere Fenster, Navigation, Anmeldung, Wiederöffnung und Serverausfall in isoliertem WebKit mit Quellserver geprüft. Minimieren, Aufwachen und WebKit-Abbruch als Delegate-Ereignisse simuliert. |
| Dock-App mit nativen Menüs und sechs Einstellungsbereichen bauen | Swift-Build und isolierte AppKit-Tests vorbereitet. Erster Paketlauf erreichte die Architekturprüfung. Argumentfolge für lipo korrigiert, arm64 verifiziert. |
| Dashboardhöhe bei Alarmen und 4K ohne nachträgliche Größenmessung berechnen | Push-CI meldete einmal eine abgeschnittene Diagrammfläche bei 3840 × 2160. Der flexible Container berechnet die verfügbare Höhe direkt, der Test prüft den fertig gezeichneten Frame. Alle neun Browsergrößen lokal erneut bestanden. |
| AppKit-Beendigung nach Serverabsturz absichern und Updatetest aufnehmen | Die modale Beenden-Schleife erhielt die Rückmeldung des Servers zuvor zu spät. Testlauf vom 1.0-Paket auf 1.1 mit separatem Konto und 46 Vorlagenobjekten, echtem Testserverabsturz und sauberem Ende bestanden. Stummschaltung, Eskalation und Wiederholung ohne Tonausgabe geprüft. |
| Dashboardbearbeitung und gleichzeitige Tablet-Anzeige prüfen | Der Menüpunkt öffnet die Layoutbearbeitung, minimierte Fenster pausieren die Layoutabfrage. Ein zweiter Touch-Client mit Anzeigerolle übernahm das gespeicherte Layout ohne Bearbeitungsrechte. |
| Mac-Handbuch und Updateanleitung für 1.1 ins Paket aufnehmen | Bedienung, Mehrfenster, Alarmton, Server, Datenübernahme und Rückkehr zum vorherigen Paket beschrieben. |
| Apple-Silicon-Paket auf macOS 26 prüfen | Nach längerer Warteschlange auf macOS 15 die Paketprüfung auf macOS 26 arm64 gelegt. Zielversion bleibt macOS 13. Lokal 122 Python-Tests und Frontend-Build bestanden. |
| Finder-Icon im komprimierten DMG erhalten und Volume prüfen | Die Kennzeichnung des Quellordners wurde beim Erstellen des Images verworfen. Icon jetzt am gemounteten Testvolume gesetzt, Kennzeichnung und Signatur nach der Kompression schreibgeschützt geprüft. |
| Desktoparchitektur, Bildschirmprüfung und Lastprotokoll dokumentieren | Gemeinsame Architektur, native Alarmwege, Testaufbau, Abnahmeschritte und 240 Sekunden Browserlast dokumentiert. Lokales Paket ab 7ac15ab einschließlich DMG-Icon und aktualisiertem Lebenszyklustest verifiziert. |
| 1.1.0-rc.1 mit Screenshots und Paketnachweisen übergeben | Mac-Paket, 122 Python-Tests, Frontend, Browser, AppKit, WKWebView, Update und Wiederanlauf bestanden. [Mac-Build](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622), [Push-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315684) und [PR-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52183319787) für den Paketstand erfolgreich. |
| Anmeldung korrigiert | Formular innerhalb der Karte, Regressionstests für Chrome und WKWebView ergänzt. |
| Angemeldet bleiben | 30 Tage optional, serverseitiger Widerruf, Neustart und Ablauf getestet. 123 Python-Tests und Chrome bestanden. |
| Hinweisleiste unter dem Menü | Oberer Abstand folgt dem Seitenrand. Vollbild und Ansichten ohne Hinweis bleiben unverändert. |
| Menü, Titelzeile, Hinweisleiste und Statuskarten verkleinert. | Frontend-Build, 123 Python-Tests und Browserprüfung in neun Größen bestanden. |
| Kompakte Geräteliste mit Fehlerpriorität, Schnellerfassung und Vorschlägen für nummerierte Serien ergänzt. | Frontend-Build, 123 Python-Tests und Browserprüfung in neun Größen bestanden. |
| Lokales Update 1b12acb | 123 Tests, Mac-Paket und Neustart bestanden. Frontend-Dateien identisch, SQLite geprüft. Update-Ablauf in AGENTS.md festgelegt. |
| Automatische Einrichtung | Lokale Mac-Prozesse werden separat vom Betriebszustand erkannt. Fünf laufende Anwendungen im Abgleich gefunden. |
| Automatische Einrichtung | Automatische Einrichtung für aktive Produktionen mit GET-Abgleich und lokaler Speicherung ergänzt. 128 Tests und Browserprüfung bestanden. |
| Lokaler Abgleich c02078f | Update, Datensicherung, neun Änderungen und Neustart geprüft. Zweite Vorschau ohne weitere Änderungen. GitHub-Prüfungen für Push und PR erfolgreich, Mac-Paket lokal bestanden. |
| Automatische Einrichtung | Fehlende Netzwerkantworten im Einrichtungsdialog live und getrennt von Zuordnungen anzeigen. 128 Tests und neun Browsergrößen bestanden. |
| Automatische Netzwerke | Zwei parallele IPv4-Netze lokal zugeordnet. 131 Tests, Build und neun Browsergrößen bestanden. |
| Geräteerkennung | Aktuelle Teilbefunde für Mac-Prozesse, Ping und Kommunikation in Dashboard und Geräteansicht anzeigen. Betriebsbewertung bleibt getrennt. |
| Geräteerkennung | Lokale Netzsuche mit eindeutigem Namens- oder MAC-Abgleich und optionaler Wiederholung je Minute ergänzt. 135 Python-Tests, Statusprüfung, Frontend-Build und neun Browsergrößen bestanden. |
| Navigation und Dialoge | Scrollposition und Ebenen mit Infozeile im Geräteeditor bei 820 und 1440 Pixeln überprüft. 135 Python-Tests, Frontend-Build und neun Browsergrößen bestanden. |

- Topologie nur noch unter Netzwerk. Alte Fenster-ID 16 führt zu Netzwerk. Als Nächstes MAC-Abgleich und gemeinsame Tests.

- MAC-Bindungen folgen eindeutigen freien IPs und erkannten Switchports. 194 Tests, Frontend, Browser in neun Größen und WKWebView bestanden. Physischer Portwechsel und DHCP-Wechsel noch offen.

- SNMPv3 und Magewell verwenden bei hinterlegter MAC ein geräte- und produktionsgebundenes Profil mit passiver Zielprüfung. 197 Tests und Frontend bestanden. Echter DHCP-Wechsel noch offen.

- Die aktive Netzsuche lernt fehlende Geräte-MACs aus aktuellen Prüfungen und eindeutigen lokalen Nachbareinträgen. Bestehende Bindungen bleiben erhalten. 198 Tests und Frontend-Build bestanden. Hardwaretest mit bislang ausgeschalteten Decodern ausstehend.

- Netzwerk erstellt die Topologie automatisch aus Portdaten, MAC-Zuordnungen und LLDP. Beide parallelen Switch-Verbindungen im lokalen Live-Abgleich bestätigt. 198 Tests und WKWebView bestanden. Physisches Umstecken bleibt offen.

- Grafischer Netzwerkbaum mit getrennten Kabeln für beidseitige LLDP-Portpaare und Geräteästen mit PoE. 198 Tests bestanden. Live-Darstellung bei 390, 820, 1080 und 1440 Pixeln geprüft. Physisches Umstecken weiterhin offen.

- Netzwerkbaum im Browser mit isolierten Daten bei neun Größen und nativer WKWebView-Test bestanden. Live-Daten separat im lokalen Browser geprüft.

- Der Netzwerkbaum zeigt Stream Decks unter den zugeordneten Network Docks mit eigenem Companion-Status. Zwei Zuordnungen lesend bestätigt. 198 Tests, Browser in neun Größen und WKWebView bestanden. Physischer Dockwechsel noch offen.

- macOS-Durchsatz aus vollständigen Link-Zählern. Die Zeitachse wächst nach dem Start, echte Ausfälle bleiben als Lücke sichtbar. 199 Tests bestanden.

- Technische M4250-Felder aus der Standardmaske entfernt. Bei Bedarf unter den weiteren Optionen aufklappen. Browser an neun Größen und WKWebView bestanden.

- Mac-Vergleich über 168,7 Sekunden mit 34 Messpunkten. Beim 32-Bit-Überlauf nach 122,7 Sekunden lieferte die neue Messung weiterhin 228,74 Mbit/s TX. Nach dem ersten Basiswert kein fehlender TX-Wert.

- Dashboard zeigt standardmäßig die letzte Minute für CPU und Netzwerk. Eigene Mac-Auswahl unter Darstellung. Längere Systemverläufe unverändert.

- 200 Tests bestanden, inklusive sechs Stunden simulierter Messpunkte mit rollendem Minutenfenster. Browser in neun Größen und nativer WKWebView-Test bestanden.

| M4250 mit mehreren VLAN-Adressen | Automatisch und live getestet | 201 Tests, Frontend, WKWebView und Paket bestanden. Sandbox blockierte zunächst Testport und SNMP, außerhalb erfolgreich. Beide Switches mit je zwölf Ports verbunden. |
| grandMA3 XML | Paket getestet | XML und Lua identisch nach Dekodierung. 202 Tests und Frontend bestanden. Import und OSC-Livetest ausstehend. |

| Licht-Agent 0.1.0 | Hardwaretest ausstehend | 205 Tests nach Korrektur des fehlenden Testgewerks, Frontend, Browser an neun Größen, WKWebView, Paket und Swift-Python-Loopback bestanden. Universelles DMG und Signatur geprüft. Haupt-App aktualisiert, Dateien, DB-Integrität und Empfangssocket verifiziert. Licht-Mac, Key, Autostart und Langzeitbetrieb noch offen. |
| Große ARP-Tabellen | Live geprüft | 206 Tests, Frontend, WKWebView und Paket bestanden. Über 12.900 Einträge, zweimal beide M4250 über SNMP und Magewell per API bestätigt. Anzeigelogik mit Livewerten geprüft. HDMI-Ausgang ohne Verbindung. |
| Licht-Agent 0.2.0 | Paket geprüft | 207 Tests, Frontend, Swift und UDP-Loopback bestanden. Erster Test las zu früh, jetzt poll mit Zeitlimit. DMG ad hoc signiert. Langzeitbetrieb offen. |
| Verknüpfung Licht-Mac | Lokal geprüft | Nach Korrektur des DB-Zugriffs im Test 208 Tests, Frontend, Browser an neun Größen, WKWebView und Paket bestanden. Installation und UDP-Port geprüft. Echte Hardwareabnahme ausstehend. |

## Licht-Agent 0.3.0 und MA System Monitor

- Gemeinsamer Swift-Leser für Agent und Desktop, gefilterte SWA2-Diagnosen und Übergabe vom Desktop bei SWA2. Keine Lua-Abhängigkeit.
- Live über den Haupt-Mac mit grandMA3 Terminal 2.5.1.1 erfolgreich gelesen. Anmeldung, Show-Ladeereignis, Parameterzahl, Hardware und Sprünge im Protokoll erkannt. Kein Beleg für Showdateiname, aktuelle Rolle oder tatsächliche Ausgabe.
- Swift-Tests, Loopback, Universal-DMG mit Signaturprüfung, 210 Python-Tests, Frontend-Build, Browser in neun Größen und WKWebView bestanden. Lokaler Leser auf separatem Licht-Mac, reale Übergabe und Langzeitbetrieb noch offen.

## MA-Net3 · Showfile und Sessionverkehr

- Passiver Empfänger für grandMA3 onPC 2.5.1.1 auf dem Haupt-Mac. Standardbasis und Sessionindex 0. Keine Änderung des Agenten. Empfang vom Licht-Mac im Betrieb bestätigt, beide Gruppen nach Desktop-Update am Server gebunden.
- Zunächst Steuerzeichen im Test fälschlich als leerer Name akzeptiert, Parser korrigiert. Browserfixture um fehlende Adressen ergänzt und Socket-Erzeugung im Test unterbunden. Danach 212 Python-Tests, Frontend, Browser an neun Größen, WKWebView und Paketbau bestanden.
- Showwechsel und unabhängige Empfangsausfälle simuliert. Physische Ausfälle, andere Versionen, andere Sitzungsgruppen und Langzeitbetrieb offen. Die Rolle der Station wird nicht abgeleitet.
- Anzeige mit real empfangenen Daten und passender Gerätekonfiguration im isolierten Browser bei 1440, 820 und 390 Pixeln geprüft. Kein Zugriff auf das angemeldete native Fenster.

## ATEM · direkte Überwachung beider Bildmischer

- Pro aktiver Ziel-IP eine UDP-Sitzung, Handshake und ACK. Name und Adresse optional über die Einrichtung mit Companion-Lesetoken. Keine automatische Änderung der produktiven Gerätedaten beim Update.
- Simulierte Zustandsdaten für beide M/E, ISO, Medium, Stopp, Fehler, Duplikate und Paketverlust. 215 Python-Tests, Node-Prüfung der Statusanzeige, Frontend mit Node 22, Chrome in neun Größen sowie verdeckter WKWebView-Test bestanden. Das erste Starten der Browser- und nativen Tests in der Sandbox scheiterte am lokalen Port. Wiederholung außerhalb der Sandbox mit temporären Daten erfolgreich.
- Live-Abgleich von Companion-Import, Firmware, gleichzeitigen Clients, PGM/PVW, REC, SSD und Ausfallverhalten offen. Keine realen ATEM-Prüfungen ausgelöst.
- Vollständiger macOS-Build inklusive Upgrade, eingebettetem WKWebView-Test, Signatur, DMG und ZIP bestanden. Bei Phase 0 gesichert, installiert und regulär neu gestartet. App, einzelner Server, lokale HTTP-Antwort, ausgelieferte Dateien, Datenbankintegrität und beide Produktionsbestände geprüft. Die zwei bestehenden Geräte benötigen einmalig die IP-Zuordnung.

### ATEM · lesender Hardwaretest

- Companion-GET für die Verbindungen mit vorhandenem Lesetoken ergab HTTP 403. Beide Zieladressen anhand der zugeordneten Labels aus der lokalen Companion-Konfiguration schreibgeschützt ermittelt. Keine produktiven Einstellungen geändert.
- Direkter StageWatch-Adapter mit temporärem Datenpfad, ohne Companion-Messwerte. Constellation über 10,2 s mit 301 Datagrammen, 57 Quellen und PGM/PVW beider M/E. SDI Pro ISO über 10,0 s mit 270 Datagrammen, 19 Quellen und PGM/PVW. Beide Sitzungen durchgehend stabil und anschließend geschlossen.
- ISO-Modus aktiv, kein Medium gemeldet, Zähler null, REC unbekannt, Restdauer nicht verfügbar. Keine Schalt- oder Aufnahmebefehle. Bildnachweis, Umschalten, SSD mit REC, Wiederverbindung und Langzeitbetrieb weiterhin offen.

## Online-Zähler der Menüleiste

- Gemeinsame Anzeigeentscheidung in backend/online.py nach Geräte-, Abhängigkeits- und Phasenbewertung. WebSocket liefert dashboardOnline, der lokale Status verwendet dieselbe Funktion.
- 217 Python-Tests, Node-Anzeigetests, Frontend-Build, Browser in neun Größen, WKWebView und Paketprüfung bestanden. Installation gesichert, aktualisiert und neu gestartet. Datenbank und ausgelieferte Dateien geprüft.
- Beide Serverausgaben im selben Zyklus nach dem Start für die aktive reale Produktion identisch. Keine gleichzeitige Sichtprüfung beider Fenster. Kurzzeitige Unterschiede bei Statuswechseln bleiben wegen der unterschiedlichen Aktualisierungsintervalle möglich.

## Gesamtstatus nach Erwartungsmatrix

- Menüleiste verwendet offene Meldungen einschließlich Warnungen und Eskalationen. Pflichtanforderungen separat geprüft. Online-Zahl und Alarmversand bleiben unabhängig. Native Checkboxgruppen für Darstellung und Alarmierung.
- 218 Python-Tests, Browser in neun Größen, WKWebView, AppKit-Statusfälle und Paketbau bestanden. SwiftUI-Darstellung verdeckt gerendert. AppKit-Popover mit gespeicherten Aufbau-Regeln und offenen Meldungen ohne Live-Gerätemesswerte geprüft. App gesichert, installiert und neu gestartet. Datenbank, Frontend und Aufbau-Regeln nach Neustart geprüft. Reale Phasenwechsel nicht ausgelöst.

## QLab 5 · lokaler View-Passcode

- Aktiver realer Workspace auf 127.0.0.1, eigener OSC-String für die Anmeldung vor den bestehenden Leseabfragen. Private Datei mit Modus 0600 außerhalb von SQLite. Bindung an Produktion, Gerät, Port, Workspace-Auswahl und beobachtete ID. Nach Ablehnung ersetzt eine Sperrmarkierung den Code. Keine QLab-Berechtigungen geändert.
- Zuerst zwei fehlerhafte Testannahmen zu Thread-Zugriff und Reihenfolge der Playhead-Abfragen korrigiert. 220 Python-Tests und Frontend-Build bestanden. Beim ersten Chrome-Durchlauf funktionierte der Editor, danach falscher DELETE-Pfad in der Testbereinigung. Korrigierter Durchlauf mit neun Größen und temporärer Datenbank erfolgreich. QLab im Editor mit Test-Workspace simuliert. Verdeckter WKWebView-Test bestanden.
- Ausstehend sind ein eigener vierstelliger View-Code in QLab und der reale Vergleich von Cue-Liste, laufenden Cues und Playhead. Kein produktiver Passcode im Test verwendet.
- macOS-Paket mit paralleler Änderung am Warnungszähler bestanden, inklusive Signatur, Upgrade, eingebettetem Server, DMG und ZIP. In Phase 0 nach privater Sicherung installiert. App, einzelner Server, lokale HTTP-Antwort, ausgelieferte Dateien, Datenbankintegrität und beide Produktionsbestände geprüft.

## Warnungszähler in der Menüleiste

- AppKit prüft den Wechsel von null auf eine Warnung und zurück inklusive Symbol. 220 Python-Tests und Frontend-Build auf dem aktuellen Stand bestanden. Menüleistencode beider Builds verglichen und Installation des gemeinsamen Pakets bestätigt. Kein weiterer Neustart erforderlich.

## QLab · OSC-Erfolgsantwort

- Bisher nur exakt `ok` akzeptiert. Das installierte Companion-Modul erkennt auch `ok:`. Die konkrete Antwort der früheren Sitzung ist nicht protokolliert. Der lokale Sperrvermerk enthält keinen Code. Einmalige Neueingabe nach Update erforderlich.
- Auch `ok:` mit optionalem Zusatz lässt die folgenden Leseabfragen zu. Unklare Antworten pausieren die Anmeldung getrennt von badpass und denied. 220 Python-Tests, Frontend, Chrome an neun Größen und verdeckter WKWebView-Test bestanden. Authentifizierung simuliert. Abgleich mit realem View-Code noch offen.

## Fehlerzähler in der Menüleiste

- Aktive Produktion, offene Stufe error aus der Phasenbewertung. AppKit prüft Einzelanzeige, Kombination, Abwahl und Rückkehr auf null. SwiftUI verdeckt geprüft. 220 Python-Tests, Frontend, WKWebView und Paketbau bestanden. Gemeinsames Update mit QLab verifiziert, kein zweiter Neustart.

## QLab 5.6.6 · Playhead-Zuordnung

- Lokale Anmeldung erfolgreich. Die Prüfung lief zunächst beim Playhead in eine Zeitüberschreitung. Die OSC-Antwort trägt den Playhead-Pfad, die JSON-Adresse die aufgelöste Cue-Nummer. Nur bei gleichem Workspace, passender Nummer und Eigenschaft zuordnen. Bei Wechsel zwischen den Abfragen keinen fremden Namen übernehmen.
- Korrigierter Adapter live geprüft. Eine laufende Cue ohne Nummer, aktive Liste ohne Nummer und Playhead mit Nummer und Name stimmen mit den direkten Antworten überein. Kein Steuerbefehl. Keine persönlichen Showdaten im Testbestand.
- Stand ef7864c separat geprüft. 222 Python-Tests, Frontend, Chrome an neun Größen, WKWebView und macOS-Paket bestanden. Bei Phase 0 gesichert und installiert. Server, ausgelieferte Dateien, Datenbank und Produktion geprüft. Die Kommunikationsmeldung wurde als erholt geschlossen. Keine Sichtprüfung im angemeldeten Fenster.

## Betroffene Geräte im Menüleistenfenster

- Die private Statusverbindung liefert Gerätenamen und gefilterte Kategorien ausschließlich für offene Warnungen, Fehler und kritische Störungen. Die Benachrichtigungs- und Tonlisten bleiben getrennt. Maximal vier Zeilen gleichzeitig, darüber scrollen.
- 222 Python-Tests, Frontend, WKWebView und Paketbau bestanden. AppKit mit synthetischen Störungen und zehn Einträgen geprüft. Beim ersten erweiterten Test war der Fehlerzähler der leeren Testproduktion nicht zurückgesetzt. Testdaten korrigiert und erneut bestanden.
- App gesichert, installiert und nach Aufbau-Prüfung gestartet. Datenbank, Produktionsbestand und Frontend geprüft. Das verdeckte Popover blieb bei reinen Hinweisen ohne Liste. Keine realen Alarme ausgelöst.

## Abstände bei grandMA3 und QLab

- Lange Namen und beide MA-Bereiche sowie QLab-Passcode mit Testdaten geprüft. Die erste feste Spaltenbreite brach den Beispielnamen ungünstig um. Nach Umstellung auf inhaltsabhängige Spalten bestand auch der Einzeilentest bei 1440 Pixeln.
- 229 Python-Tests, Frontend, Browser in neun Größen, WKWebView und Paketbau bestanden. Nach Sicherung in Aufbau installiert, neu gestartet und ausgelieferte Dateien sowie Datenbank geprüft.

## Integrationen und Eingabemasken

- Responsives Raster für Adapter, Zugänge und Gerätefelder. Browser prüft Spalten und Überlauf bei 390, 820 und 1440 Pixeln.
- Frontend, 229 Python-Tests, Browserlauf in neun Größen, WKWebView und Paketbau bestanden. Testdaten ohne Hardwareabfrage. Beide aktiven Produktionen im Aufbau. Nach Sicherung installiert, neu gestartet, ausgelieferte Dateien und Datenbank geprüft.

## Dashboard · fünf Minuten als Standard

- CPU- und Netzwerkdiagramme starten ohne gespeicherte Auswahl in der Mac-App und im Browser mit fünf Minuten. Eine Minute bleibt wählbar. Systemperformance unverändert.
- Frontend und 229 Python-Tests bestanden. Erster Browserlauf zeigte fünf Minuten, erwartete im Titel noch eine Minute. Nach Korrektur der Testvorgabe neun Größen erfolgreich. WKWebView, App-Lebenszyklus, Signatur, ZIP und DMG geprüft.
- In Phase 0 nach privater Sicherung installiert. App, einzelner Server, lokale HTTP-Antwort, ausgelieferte Dateien, Datenbankintegrität, Produktionsbestände und gespeicherter Wert 5 nach Neustart bestätigt.

## Native Mac-Einstellungen

- Sechs Reiter mit flexiblen Gruppen und direkt beschrifteten Checkboxen. Separater Swift-Test nach MainActor-Korrektur am Testprogramm in 660 × 440, 820 × 620 und 1060 × 540 Punkten mit simulierten Schnittstellen. Tab-Texte in den Offscreen-Aufnahmen nicht lesbar.
- Erster Browserlauf vor Zusammenführung mit 7a12252 fand den QLab-Passcode nicht. Aktueller Stand mit 7a12252 bestand neun Browsergrößen, 229 Python-Tests, Frontend, WKWebView und Paketbau. Nach Sicherung in Aufbau installiert, neu gestartet und Serverdateien und Datenbank geprüft.

## Entwicklung auf main

Die Stände 0c22b5d und 6c4e18c sind in `main` enthalten. Nach Prüfung der Historie wurden beide Entwicklungsbranches lokal und auf GitHub entfernt. Künftige Änderungen gehen direkt auf `main`.

## Licht-Agent 0.4 und Systemperformance

- SWA3 erweitert den bestehenden UDP-Heartbeat. Der Versand bleibt an Statusänderungen, Wiederholung und Intervall gekoppelt. Der Vergleich nutzt die vorhandene Systemabfrage. Keine neuen Netzwerkziele, Schreibbefehle oder Verlaufsspeicherung.
- Swift-Zählertest, Heartbeat-Test, Swift-Python-Loopback, Signatur und DMG-Prüfung bestanden. Hauptanwendung mit 231 Python-Tests, Frontend, WKWebView und neun Browsergrößen geprüft. Vergleich im Browser mit simulierten Licht-Mac-Werten bei 390, 820, 1440 und 2560 Pixeln getestet.
- Hardwareabnahme offen. Auf dem Licht-Mac Agent 0.4 außerhalb der Show installieren und Erfassung des gewählten grandMA3-Prozesses sowie Ablauf bei ausbleibendem Heartbeat bestätigen.
- Haupt-Mac nach Aufbauprüfung und Sicherung aktualisiert. Pakettest, Neustart, lokale HTTP-Antwort, Dateivergleich und SQLite-Integrität bestanden. Bestehende Agentenverknüpfungen lesend bestätigt.

## Schallpegel Schorsch · Audio

- Prozess und aktuelle Messpunkte aus lokalem Protokoll v1 lesend bestätigt. 232 Python-Tests, Frontend, Browserlauf in neun Größen, WKWebView und Pakettest bestanden. Zusätzlicher Test mit laufender App und isoliertem Server bei 390, 820 und 1440 Pixeln.
- In Aufbau gesichert und aktualisiert. Nur lokale StageWatch-Produktion ergänzt, SQLite und Serverdateien geprüft. Beide Show-Regeln mit gespeicherter Gerätekonfiguration ohne Phasenwechsel erfüllt. Ende und veraltete Messpunkte nur mit Testdaten geprüft.

## Show-Modus und Agent 0.5.0

- Automatischer Leerlaufschutz für Mac und Display bei Einlass, Show, Pause und Showende. Rückmeldung über private Statusleitung und UDP-Antwort nur an anfragende Agenten. Keine Befehle an Veranstaltungstechnik.
- Erstlauf mit alter Feldliste des internen Statusvertrags fehlgeschlagen. Nach Ergänzung 234 Python-Tests, Frontend, Browser in neun Größen, WKWebView, AppKit, Server- und Pakettests bestanden. Sechs Sekunden lokaler IOKit-Test mit pmset bestätigten beide Sperren, Halten ohne Antwort und Freigabe. Zusätzlicher Swift-Python-Loopback mit simulierten Phasen bestätigt Einschalten und Freigabe.
- Haupt-App in Aufbau nach Sicherung aktualisiert. HTTP-Dateien, laufender Server, SQLite und alle sieben Phasenzuordnungen geprüft. Zusätzliche Health-Anfrage ohne Anmeldung lieferte 401. Lichtnetz-Adresse am Haupt-Mac nicht verfügbar, daher kein gebundener Agentenport. Agent-Installation und Live-Abnahme auf dem Licht-Mac offen. Keine Betriebsphase geändert.
