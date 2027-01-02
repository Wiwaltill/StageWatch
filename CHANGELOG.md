# Änderungsprotokoll

## Unveröffentlicht

- Einheitliche Kurzform für VLANs in Topologie, Portdetails und Tooltips, beispielsweise „40 · Art-Net · T“.
- Einzeilige VLAN-Badges und kompaktere freie Ports im Netzwerkbaum.
- Farbige VLAN-Markierungen in Topologie und Portdetails bleiben auch bei getrennten Ports sichtbar.
- Bestätigte LAG-Verbindungen zwischen Switches zeigen im Netzwerkbaum „Auto LAG“. Die VLAN-Liste bleibt in den Portdetails verfügbar.
- LAG, Haupt-Mac-Adapter und VLANs mit Tagging in Topologie und Portdetails anzeigen. Getrennte Ports merken sich je Switch nur das zuletzt bestätigte Gerät.
- Eine bestätigte neue Portbelegung verdrängt frühere automatische Zuordnungen in Netzwerkbaum und Portübersicht. Stream Decks bleiben auch bei mehreren Einträgen am Port sichtbar.
- Alle zwölf M4250-Ports in der Topologie anzeigen. Elgato Network Docks per Companion-ID als nummerierte Netzwerkgeräte übernehmen und unveränderte Altimporte mit derselben Geräte-ID aktualisieren.
- Die Produktionsliste kennzeichnet die im jeweiligen Fenster geöffnete Produktion mit türkisfarbenem Rahmen und „Geöffnet“. Der Überwachungsmodus bleibt separat sichtbar.

- Ohne Priorisierung sortiert das Dashboard alle Geräte alphabetisch mit natürlicher Zahlenfolge. Der Produktionswechsel erfolgt auf allen Seiten über **Produktion → Produktionen → Öffnen**. Das Auswahlfeld in der Kopfzeile entfällt.

- Dashboard sortiert innerhalb der Prioritätsgruppen nach deutschem Gerätenamen mit natürlicher Zahlenfolge. Technische Fehler bleiben phasenunabhängig sichtbar. Produktionsauswahl nur auf den übrigen Seiten.

- StageWatch wählt die lokale Empfangsadresse des Licht-Agenten automatisch. Die manuelle Eingabe liegt unter den weiteren Geräteoptionen.
- Deaktivierte Companion-Module melden eine Warnung. Keine Variablenabfragen bis zur erneuten Aktivierung. Eine vom aktiven Modul gemeldete Trennung bleibt ein Fehler.

- Verknüpfte grandMA3- und DMX-Key-Geräte übernehmen Sender- und Empfangsadresse vom Licht-Mac. Die Adressen werden nur am Rechner bearbeitet. Der System Monitor kommt ausschließlich vom Agenten. Agent 0.1 und 0.2 (SWA1) werden nicht mehr unterstützt.

- Show-Timer und Companion werten gültige Einträge unabhängig von lückenhaften Nachbarn aus. Fehlende Zusatzwerte bei Sony, Hisense, Shure, IEM, BirdDog und M4250 lassen bestätigte Verbindungen bestehen. Unbekannter HF-Status bestätigt keine Freigabe. Fehlender Pflichtportstatus warnt, bestätigter Linkverlust bleibt ein Fehler.

- Licht-Agent 0.7.0 und Haupt-App zeigen bei neuen Kopplungen fünf Zeichen zum Vergleich an. Vorhandene Kopplungen aus 0.6 bleiben gültig.

- QLab OSC erkennt unnummerierte Cues über /cue_id/. Fehlende Playhead-Daten lassen die bestätigte Kommunikation und die Liste laufender Cues bestehen.

- Licht-Agent 0.6.0 und Haupt-Mac finden sich nach einmaliger Kopplung bei geänderten IPv4-Adressen im selben Lichtnetz wieder. Feste Zieladresse weiterhin möglich.

- QR-Direktansicht über HTTP ohne Zertifikat. Ausschließlich lesend, auch mit Sitzungscookie. „Anmelden“ wechselt vor der Eingabe zu HTTPS.

- „Fernzugriff aktivieren“ öffnet eine eigene HTTPS-Gastansicht auf allen Netzwerkschnittstellen. „Anmelden“ wechselt zu den Kontorechten. Zertifikatsexport und QR-Codes unter Einstellungen → Netzwerk.

- Produktionsaustausch mit Historie akzeptiert die Systemereignisse für LACP und lokale IPv4-Wechsel. Adapterbindungen bleiben lokal.

- Automatischer IPv4-Abgleich am Haupt-Mac für aktive reale Produktionen. Getrennte Zuordnung von Adaptern, LAG und VLANs mit Ereignisprotokoll.

- LACP am Haupt-Mac überwacht bond0 im Sekundentakt. Bei Verlust der Redundanz warnt StageWatch, bei Totalausfall folgt ein kritischer Alarm. Siehe [System](docs/SYSTEM.md).

- Menüleistenfenster und App-Dialoge schließen bei Außenklick. Escape schließt den obersten Dialog. Kritische Meldungen bleiben über „Alarm öffnen“ erreichbar.

- Das Menüleistenfenster zeigt den Wachschutz für Haupt-Mac und Licht-Mac getrennt über die vorhandenen Statusmeldungen.

- „Alle quittieren“ erfasst alle noch unquittierten aktiven Meldungen der ausgewählten Produktion einschließlich Informationen, Folgefehlern und stummgeschalteten Meldungen.

- Mehrfaches Quittieren derselben Störung erhält den ersten Zeitstempel. Die geschlossene Menüleiste bereitet die Geräteliste erst beim Öffnen auf.

- Show-Modus für Haupt-Mac und Licht-Agent 0.5.0 mit automatischem Wachschutz für Rechner und Display von Einlass bis einschließlich Showende und lokaler manueller Auswahl.

- Schallpegel Schorsch wird als lokale Audio-App erkannt. „Audio und Funk“ zeigt App-Status und den letzten gespeicherten Messpunkt getrennt. In der Show prüft die Erwartungsmatrix die Aktualität des Messprotokolls.

- Agent 0.4 liefert Systemwerte und den Ressourcenverbrauch der ausgewählten App im bestehenden Heartbeat. Die Systemperformance vergleicht Haupt- und Licht-Mac.

- Desktopentwicklung bis 6c4e18c vollständig in `main` übernommen. Beide früheren Entwicklungsbranches lokal und auf GitHub entfernt.

- Alle sechs macOS-Einstellungen nutzen flexible Spalten und gruppierte Optionen. Das Fenster merkt sich Größe und Position. Checkboxen stehen direkt neben ihrem Text.

- Integrationen nutzen je nach Fensterbreite eine bis vier Spalten. Geräteeditor, Companion, Show-Timer, Magewell, SNMP und Widget-Einstellungen erhalten mehr Platz für Felder und Beschriftungen.

- MA-Net3 und System Monitor mit umlaufendem Innenabstand und gestapelten Werten in schmalen Karten. Der QLab-Passcodebereich trennt Eingabe, Aktionen und Rückmeldung.

- ATEM ISO erkennt kombinierte Datenträgerzustände. Eine aktive, aufzeichnende SSD erscheint als „Aufnahme“.

- Das Menüleistenfenster zeigt die betroffenen Geräte der ausgewählten Produktion nach Schweregrad mit Kategorie und Quittierungsstatus. Leere Listen bleiben verborgen.

- QLab 5.6.6 liefert bei Playhead-Abfragen die konkrete Cue-Nummer in der JSON-Adresse. Die Live-Anzeige ordnet sie der OSC-Antwort zu und zeigt laufende Cues ohne Nummer ohne führendes Trennzeichen.

- ATEM ISO zeigt bei laufendem REC eine fortlaufende geschätzte Dauer. Wiederholte Abrufe ohne neue Zeitmeldung verschieben die Startzeit nicht mehr.

- Separater Fehlerzähler in der macOS-Menüleiste für offene, phasenbewertete Fehler der ausgewählten aktiven Produktion. Standardmäßig aktiv, bei null ausgeblendet.

- QLab-Anmeldung akzeptiert auch die OSC-Erfolgsantwort `ok:`. Unklare Antworten werden getrennt von einer Ablehnung angezeigt. Bei einer alten Sperre den View-Code einmal neu speichern.

- Die macOS-Menüleiste zeigt den Warnungszähler erst ab einer offenen Warnung. Das Symbol und andere ausgewählte Anzeigen bleiben sichtbar.

- In der Geräteverwaltung einen eigenen QLab-Passcode mit View-Rechten für den lokalen Workspace speichern und entfernen. [Anleitung](docs/SHOW.md#qlab-passcode-für-den-lokalen-mac)

- Menüleiste bewertet offene Phasenmeldungen und Pflichtregeln. Optionale Geräte allein lösen keinen roten Gesamtstatus aus. Checkboxen für Menüleiste und Alarmtöne stehen direkt vor dem Text.

- Menüleiste und Dashboard verwenden dieselbe serverseitige Online-Zählung für laufende Anwendungen, verbundene Module, NDI und den Stage Router. Die technische Betriebsbewertung bleibt getrennt.

- Beide ATEMs direkt über UDP überwachen. Die automatische Einrichtung kann Name und IPv4-Adresse aus Companion übernehmen. Für bestehende Einträge ohne Adresse einmal einrichten. [Anleitung](docs/RECORDING.md)

- MA-Net3 zeigt Showfile und Sessionverkehr am grandMA3-Agentengerät. Empfang über zwei Standardgruppen auf dem Haupt-Mac, ohne Lua. [Einrichtung](docs/LIGHT_AGENT.md#ma-net3-auf-dem-haupt-mac)

- Licht-Agent 0.3.0 wertet den grandMA3 System Monitor ohne Lua aus. Für ältere Agenten kann die Desktop-App am Haupt-Mac mitlesen.

- Eine Verknüpfung am Licht-Mac legt grandMA3 und DMX-Key als abhängige Geräte an oder aktualisiert ihre Agent-Adressen.

- Licht-Agent 0.2.0 sendet bei Statuswechsel und mit wählbarem Lebenszeichen (2, 30 oder 60 Sekunden). Empfänger unterstützt weiterhin 0.1.0.

- Große ARP-Tabellen werden zeilenweise gelesen. Die MAC-Prüfung für Magewell und M4250 behält nur relevante Einträge und prüft auch Konflikte am Tabellenende. Bei Abbruch oder Zeitüberschreitung bleibt der Zugang gesperrt.

- StageWatch Agent 0.1.0 als separate macOS-App mit optionalem Anmeldestart, Prozess- und USB-Prüfung über UDP 9031. Kein Lua für diese Prüfungen erforderlich.

- grandMA3 onPC 2.5.1.1 · [StageWatch.xml](docs/grandma3/StageWatch.xml) enthält den OSC-Sender vollständig. Kein separater Lua-Import nötig.

- M4250 akzeptiert dieselbe MAC in weiteren VLAN-Netzen, wenn die Management-IP eindeutig zur hinterlegten MAC gehört. Bei weiteren Treffern im Management-Subnetz bleibt der SNMP-Zugang gesperrt. Automatischer IP-Wechsel und Magewell bleiben unverändert.

- CPU und Netzwerk im Dashboard zeigen standardmäßig die letzten fünf Minuten. Gespeicherte Mac-Einstellungen und die Zeitwahl der Systemperformance bleiben erhalten.

- Technische M4250-Felder aus der Standardmaske entfernt. Bei Bedarf unter den weiteren Optionen aufklappen. Browser an neun Größen und WKWebView bestanden.

- macOS-Durchsatz aus vollständigen Link-Zählern. Die Zeitachse wächst nach dem Start, echte Ausfälle bleiben als Lücke sichtbar. 199 Tests bestanden.

- Der Netzwerkbaum zeigt Stream Decks unter den zugeordneten Network Docks mit eigenem Companion-Status. Zwei Zuordnungen lesend bestätigt. 198 Tests, Browser in neun Größen und WKWebView bestanden. Physischer Dockwechsel noch offen.

- Grafischer Netzwerkbaum mit getrennten Kabeln für beidseitige LLDP-Portpaare und Geräteästen mit PoE. 198 Tests bestanden. Live-Darstellung bei 390, 820, 1080 und 1440 Pixeln geprüft. Physisches Umstecken weiterhin offen.

- Netzwerk erstellt die Topologie automatisch aus Portdaten, MAC-Zuordnungen und LLDP. Beide parallelen Switch-Verbindungen im lokalen Live-Abgleich bestätigt. 198 Tests und WKWebView bestanden. Physisches Umstecken bleibt offen.

- Die aktive Netzsuche lernt fehlende Geräte-MACs aus aktuellen Prüfungen und eindeutigen lokalen Nachbareinträgen. Bestehende Bindungen bleiben erhalten. 198 Tests und Frontend-Build bestanden. Hardwaretest mit bislang ausgeschalteten Decodern ausstehend.

- SNMPv3 und Magewell verwenden bei hinterlegter MAC ein geräte- und produktionsgebundenes Profil mit passiver Zielprüfung. 197 Tests und Frontend bestanden. Echter DHCP-Wechsel noch offen.

- MAC-Bindungen folgen eindeutigen freien IPs und erkannten Switchports. 194 Tests, Frontend, Browser in neun Größen und WKWebView bestanden. Physischer Portwechsel und DHCP-Wechsel noch offen.

- Topologie nur noch unter Netzwerk. Alte Fenster-ID 16 führt zu Netzwerk.

- Netgear M4250-10G2F-PoE+ zeigt portgenaue Leistung, LLDP-Nachbarn und eindeutige Gerätezuordnungen anhand der Switch- und ARP-Tabellen.

- Netgear M4250 unterstützt SNMPv3 mit SHA512 und Encryption None über den eingebetteten PySNMP-Client. Bestehende SHA-1-Profile bleiben lesbar.

- Netgear M4250 unterstützt lokale SNMPv3-Leseprofile mit SHA ohne Verschlüsselung unter Integrationen. Eindeutige Portnamen können die zwölf physischen Anschlüsse automatisch zuordnen.

- Sennheiser SR IEM G4 unterstützt direkte Statusabfragen. Dashboard und Audioübersicht zeigen Frequenz, Modus und HF-Stummschaltung.

- BirdDog PLAY erscheint bei bestätigtem NDI-Empfang grün. Der Signalweg zeigt für PLAY keinen HDMI-Status. Magewell behält die Ausgangsprüfung.

- Signalwege zeigen den gemeldeten Decoderausgang ohne zusätzliche Bildbestätigung. Die Zielzuordnung bleibt erhalten.

- Direkt abgefragte Magewell-Decoder werden bei verbundener NDI-Quelle, gültigen Videodaten und verbundenem oder aktivem Ausgang grün. Warnungen und Fehler behalten Vorrang. Der Signalweg trennt den Anschluss von der Sichtprüfung.

- Magewell Pro Convert unterstützt lokale Zugangsdaten je Decoder unter Integrationen und erneuert abgelaufene Sitzungen für lesende Statusabfragen.

- BirdDog PLAY erkennt die kurzen Statusfelder für Verbindung, Auflösung, Bildrate und Bitrate. Quellen werden ohne eigenen NDI-Empfänger zugeordnet.
- Aktuelle Modulverbindungen beider ATEM-Adapter und weiterer Integrationen erscheinen grün und zählen im Dashboard als online. Betriebszustand, Signal und Aufnahme bleiben getrennt. Warnungen und Fehler haben Vorrang.
- Breitere Eingabemasken, getrennte Aktionsleisten, flexible Feldgruppen und mehr Platz in Alarmen und der automatischen Einrichtung. Bei sehr niedrigen Fenstern scrollen die Leisten mit.
- Erwartungsmatrix mit getrennten Werkzeugen, Hinweisen und gleich breiten Phasen. Flexible Spalten für Betriebsphasen, Checklisten, Produktionen, Switches und Systemperformance. Arbeitsfläche auch über 2160 px.
- Alle fünf Systemseiten nutzen die Fensterbreite. Ab 800 px stehen zwei Spalten bereit, die Diagnose zeigt ab 1160 px drei Gruppen und darunter die Lesefehler je Adapter.
- Integrationen zeigen offene Geräte in gleich breiten Karten mit separaten Hinweisen und mehr Abstand zwischen den Abschnitten.
- Licht und Timecode sowie Audio und Funk erhalten umlaufende Innenabstände. Die Timecode-Ziffern passen sich der Kartenbreite an. Eine fehlende Art-Net-Adresse erscheint als Strich.
- Integrationen zeigen fehlende Angaben pro Gerät mit direktem Einstieg in die Bearbeitung. 171 Tests, neun Browsergrößen und WKWebView bestanden. Keine Übernahme von IPs zwischen Produktionen.
- Vorlage und Einrichtung bereiten QLXD4, M4250, Licht-Mac und passives grandMA3 OSC vor. Keine angenommene USB-Verbindung. Nach Korrektur eines Importzyklus 171 Tests bestanden. Hardwareabnahme offen.
- Automatische Vorgaben werten Mac-Prozesse und NDI-Ankündigungen direkt aus und prüfen Decoder und Multiview im Systemcheck und in der Show auf Signal. Eigene Regeln bleiben vorrangig. 170 Tests, neun Browsergrößen und WKWebView bestanden.
- Die Erwartungsmatrix nutzt den Gerätebestand der Geräteübersicht ohne Suchfilter. Gelöschte Geräte entfallen auch aus Auswahl und Bearbeitung. Hinzufügen und Löschen bei geöffneter Matrix im Browser getestet. 160 Tests, neun Browsergrößen und WKWebView bestanden.
- Ein aktueller erfolgreicher Ping des Swissonic Stage Routers zählt in der Online-Kachel und im Filter. Die Beschriftung „Erreichbar“ bleibt erhalten. 160 Tests, JS-Tests, neun Browsergrößen und WKWebView bestanden.
- Direkte Decoderantworten ordnen aktuelle Quellen und Empfangsstatus getrennt vom Plan zu. 160 Tests, neun Browsergrößen und WKWebView bestanden. Simulierter Quellenwechsel mit Planabweichung im Browser bestätigt. Alle fünf realen Decoder beim Test offline, Hardwareabnahme offen.
- Direkte Decoderprüfung mit getrenntem Ping, API- und Signalstatus. 158 Tests, JS-Anzeige, neun Browsergrößen und WKWebView bestanden. Fünf Decoder in Karneval-Produktionskopie eingerichtet und lesend geprüft. Alle offline, positive Hardwareabnahme offen.
- Sichtbare NDI-Namen zählen grün zu Online, fehlende rot zu Fehler. Bei ausgefallener Suche bleibt der Status unbekannt. 155 Tests, JS-Anzeigetests, neun Browsergrößen und WKWebView bestanden. Alle drei Karneval-Quellen passiv gefunden. Offline mit Testdaten geprüft.
- Show Timer · erscheint vor Clientnamen in der Anzeige. Originalnamen bleiben für Bearbeitung und Synchronisation erhalten. 154 Tests, JS-Tests, neun Browsergrößen und WKWebView bestanden.
- Statuspunkt und Text verwenden dieselbe grüne Kategorie wie die Online-Kachel. Browser prüft beide Farben. 154 Tests, neun Browsergrößen und WKWebView bestanden.
- Online-Zähler und Filter berücksichtigen Läuft, Modul verbunden und Verbunden. Technischer Status bleibt separat. 154 Tests, JS-Tests, neun Browsergrößen, WKWebView und Pakettest bestanden. Lokales Update einschließlich Framevergleich installiert und Neustart geprüft.
- Laufend geschätzte Abweichung und direkter Vergleich der angezeigten Endframes für eindeutige Paare gleicher Gruppe und Rate. 154 Tests, JS-Vergleichstests, neun Browsergrößen und WKWebView bestanden. Simulierter MTC-Vorsprung von einem Frame im Dashboard bestätigt.
- FOH und Widget zeigen bei unterbrochenem MTC oder ArtTimeCode den letzten empfangenen Frame mit Quelle und Phasenwarnung. 154 Tests, WKWebView und neun Browsergrößen bestanden. Simulierter MTC-Stopp im Dashboard bestätigt, keine Zeitgeber gesteuert.
- Standortvariablen per GET auswerten, bei eindeutigen Paaren Dock-Verknüpfungen nachführen und bei Local lösen. 154 Tests, neun Browsergrößen und WKWebView bestanden. In der Produktionskopie zwei korrigierte Zuordnungen und das Entfernen des unbenutzten dritten Docks geprüft.
- Löschmeldung nennt alle blockierenden Geräte mit Beziehungsart sowie Netzwerkreferenzen. 18 API- und Adaptertests bestanden.
- Modellfilter entfernt, getrennte Surfaces explizit als offline anzeigen. 152 Tests, Status-Anzeigetest, neun Browsergrößen und WKWebView bestanden. In der Produktionskopie alle acht Surface-Zuordnungen und Einzelstatus über GET bestätigt, fünf verbunden. Keine zusätzlichen NDI-Streams.
- Displayliste per lokalem GET alle 15 Sekunden außerhalb der Show abgleichen. Nur bestätigte Löschungen automatisch verwalteter unveränderter Displays ohne Verweise übernehmen. 152 Tests, Anzeigeprüfung, neun Browsergrößen und WKWebView bestanden. Karneval 2027 meldet derzeit keine Displays. Offline und Löschen mit Testdaten geprüft, Hardwareprobe offen.
- Alle 30 Sekunden lesender Abgleich außerhalb der Show. Neue Decks automatisch anlegen, unveränderte automatisch angelegte Geräte ohne Verweise nach zweimaligem Fehlen entfernen. 149 Tests, neun Browsergrößen und WKWebView bestanden. Karneval 2027 per GET geprüft, alle vier Einzelstatus stimmen mit der Liste überein, drei verbunden. Löschung nur mit Testdaten geprüft.
- Companion-Verbindungen erscheinen ausschließlich beim Stream Deck. Ein Dock ohne eigene Prüfung bleibt in der Geräteliste nicht konfiguriert. Regression mit simulierter Surface, 148 Tests und neun Browsergrößen bestanden.
- Die installierte Mac-App ersetzt die bisherige RAM-Lösung durch eine separate Klartextdatei pro Ursprung (0700/0600), mit lokalem Entfernen. Companion weiterhin nur per GET. 148 Tests, Prozesswechsel mit Testschlüssel, neun Browsergrößen und WKWebView bestanden. Echter Key muss einmal lokal eingegeben werden.
- Anzeige und Alarme für dedizierte Timecode-Signale getrennt. 147 Tests und neun Browsergrößen bestanden. Erster Testlauf mit fehlendem Gerätetyp im Scheduler korrigiert. Liveprüfung in Aufbau vorgesehen.
- Der Vorlageneintrag bleibt für Abhängigkeiten erhalten. 45 sichtbare Geräte, MacBook Licht weiterhin aufgeführt. 145 Python-Tests und neun Browsergrößen bestanden.
- Art-Net-Suche wertet lokale Broadcast-Ziele und vorhandene StageWatch-Sockets aus. Absenderprüfung bleibt strikt. 145 Tests einschließlich 25-fps-Broadcast bestanden.
- Keychain-Zugriff und Token aus Umgebungsvariablen entfernt. Nach dem Neustart Lesetoken erneut eingeben. 144 Tests bestanden.
- Multiview in App-Erkennung, Vorlage, Geräteeditor und Systemüberwachung vereinheitlicht. NDI-Sender separat belassen. 144 Python-Tests und neun Browsergrößen bestanden.
- Signalzuordnungen und Grenzen der passiven Erkennung dokumentiert. Export-Rundlauf, Teilbefunde und 143 Tests bestanden. Livevergleich bei laufender Timeline und Surface-Freigabe noch ausstehend.
- Origin-gebundener GET-Test und eindeutige Stream-Deck-Zuordnung, Dock ohne IP als indirekter Teilbefund. 143 Tests und neun Browsergrößen bestanden. Erfolgreicher Hardwareabruf mit Lesetoken ausstehend.
- Eindeutige laufende Signale ergänzen leere Zuordnungen. Bestehende Empfänger werden im Server wiederverwendet, belegte Ports bleiben unangetastet. 141 Tests bestanden.
- NDI-Quelle anhand eindeutiger Ankündigungen zuordnen oder im Editor wählen. Keine Aussage über Bildfluss. 140 Tests bestanden.
- Super Timecode Converter in Vorlage, Art-Net-Quelle und Prozessanzeige einheitlich benennen. Alte Vorlagennamen werden bei der Anzeige berücksichtigt.
- Geräteeditor wählt Prüfungen anhand von Profil, Modellname und Adresse vor. Gespeicherte Prüfungen haben Vorrang. Nur passende Felder erscheinen, die manuelle Auswahl bleibt verfügbar.
- Infozeile beim Scrollen oben und unten mit Abstand anzeigen. Geräteprüfungen im responsiven Raster ausrichten und die einzelne Null neben dem TCP-Port entfernen.
- Sony und Hisense können über Companion bei aktueller, vollständiger Kommunikation und bestätigtem Betrieb grün werden. Die direkte Netzwerkerreichbarkeit bleibt ungeprüft.
- Navigation bleibt beim Scrollen oben. Dialoge überdecken die Infozeile und sperren das Scrollen im Hintergrund.
- Lokale Netzsuche mit eindeutigem Namens- oder MAC-Abgleich und optionaler Wiederholung je Minute ergänzt. 135 Python-Tests, Statusprüfung, Frontend-Build und neun Browsergrößen bestanden.
- Aktuelle Teilbefunde für Mac-Prozesse, Ping und Kommunikation in Dashboard und Geräteansicht anzeigen. Betriebsbewertung bleibt getrennt.
- Aktive IPv4-Netze automatisch erkennen, Ping und TCP über Systemrouten führen und die manuelle Netzwerkseite entfernen.
- Fehlende Netzwerkantworten im Einrichtungsdialog live und getrennt von Zuordnungen anzeigen. 128 Tests und neun Browsergrößen bestanden.
- Automatische Einrichtung für aktive Produktionen mit GET-Abgleich und lokaler Speicherung ergänzt. 128 Tests und Browserprüfung bestanden.
- Lokale Mac-Prozesse werden separat vom Betriebszustand erkannt. Fünf laufende Anwendungen im Abgleich gefunden.
- Kompakte Geräteliste mit Fehlerpriorität, Schnellerfassung und Vorschlägen für nummerierte Serien ergänzt.
- Menü, Titelzeile, Hinweisleiste und Statuskarten verkleinert.
- Hinweisleisten unter dem Menü erhalten oben denselben Abstand wie seitlich.
- Optional 30 Tage angemeldet bleiben, auch über Serverneustarts hinweg.
- Anmeldung und Ersteinrichtung ohne abgeschnittene Felder und doppelten Rahmen.

## 1.1.0-rc.1 · macOS-Desktop

- Dock-App mit AppKit-Menüs, WKWebView, getrennten Fensteransichten, Positionswiederherstellung, Vollbild und optionalem Hintergrundbetrieb.
- Standarddashboard nach Variante A mit Statusfiltern, kompakter Geräteliste, Recording, Timecode, CPU- und Netzkurven. Neue horizontale Navigation, Layoutbearbeitung und Zugang zu den bisherigen Fachansichten im gemeinsamen React-Client.
- Native Statusübersicht, zentrale lokale Alarmtöne, optionale stille Mitteilungen und Dock-Badge. Sechs Einstellungsbereiche. Überwachung im gemeinsamen Server, unverändertes SQLite-Schema 4 und bestehender iPad-Zugriff.
- Apple-Silicon-Paket mit neuer Signalkurve, eingebettetem Handbuch und isolierten Tests für WebKit, Alarmplanung, Datenübernahme, Absturz und Beenden. Ad-hoc-Teststand ohne Freigabe für eine Vorstellung.

## 1.0.0-rc.1 · Kandidat für die Abnahme

Teststand auf dem Entwicklungsbranch. Hardwarefreigabe, Apple-Notarisierung und Dauerprüfung stehen aus. Die folgenden Versionen bezeichnen Arbeitspakete. Einzelne Pakete wurden parallel integriert.

### 0.14.0

- Unabhängige Gerätejobs mit Zeitgrenzen und wachsendem Abstand bei Ausfällen, gemeinsamer WebSocket-Cache und begrenzte Live-Historie mit Nachladen. Fehlertests und Lastmessung für bis zu 500 Objekte und drei Browser.

### 0.13.0

- Gruppierte Navigation, achtzehn Widget-Typen und mehrere sperrbare Layouts je Produktion. Monitorbetrieb mit optionaler Rotation, Wake Lock und automatisierten Browserprüfungen.

### 0.12.0

- Native Menüleisten-App für Apple Silicon, eingebettetes Backend und lokale Weboberfläche, QR-Code und optionale TLS-Bindung. Eigener GitHub-Workflow für App, DMG und ZIP.

### 0.11.0

- Lokale Konten, drei Rollen, Sitzungskontrolle für HTTP und WebSockets. Diagnoseexport und Überwachung der Prüfschleifen.
- Verifizierte Sicherungen und Wiederherstellung, Produktion als Vorlage duplizieren, versionierter Import und Export.

### 0.10.0

- Shure QLXD4 über TCP-GET und Midas M32R über lesende OSC-Abfragen.

### 0.9.0

- QLab-Leseabfragen, ArtTimeCode, CoreMIDI, Quellenvergleich und optionale grandMA3-Rückmeldung.

### 0.8.0

- Magewell- und BirdDog-Diagnose, manuelle Sichtprüfung und opt-in Multiview-Metadaten.

### 0.7.0

- ATEM und ATEM ISO über bestehende Companion-Instanzen. Gemeinsame Recording-Anzeige mit Sony und Phasenprüfung.

### 0.6.0

- M4250 mit SNMP-Leseprofil, Portstatus und editierbarer Topologie.

### 0.5.0

- Mac- und Prozessmessungen mit Verlauf und konfigurierbaren Grenzen.

### 0.4.0

- Alarmdialog, Eskalation, lokale akustische Freigabe und Alarmtest. Schema 4 mit expliziter Produktionsaktivierung. Bestehende reale Produktionen werden beim Update zu Entwürfen.

## 0.3.0 – 27.12.2026

- Sieben editierbare Phasen pro Produktion mit Vorschau, Bestätigung und Wechselprotokoll.
- Erwartungsmatrix mit Vererbung, Mehrfachauswahl, Vorabregeln und Prioritäten.
- Serverseitige Alarmbewertung mit Übergangszeit, Verzögerungen, Quittierung und zeitlich begrenzter Unterdrückung.
- Prüfläufe mit automatischen Ergebnissen, manuellen Checklisten, unveränderlicher Abschlusshistorie und PDF-Export.
- Zusätzliche Demo-Szenarien und überarbeitete Auswertung der Companion-Kategorien good, warning und error.
- Datenbankmigration auf Version 3 mit Sicherung. Neue Python-Abhängigkeiten vor dem Start installieren.

## 0.2.0 – 27.12.2026

- Produktionsvorlage „Karneval 2027“ mit 46 Objekten, neun Objekttypen, mehreren Prüfungen, Signalketten und zyklusfreien Abhängigkeiten.
- Lesende Companion-, Sony-, Hisense-, Stream-Deck- und Show-Timer-Abfragen mit konfigurierbaren Zuordnungen.
- VLAN-Verwaltung, Ping-Referenz, Quelladresse und Switch-Port-Dokumentation.
- Gruppierte Ansichten, Recording-, NDI- und Timecode-Übersicht, Zeitstempel und Erkennung veralteter Messungen.
- SQLite-Migration mit Sicherung, gebündelte HTTP-Abfragen, reduzierte WebSocket-Nachrichten und zusätzliche Tests.

## 0.1.0 – 27.12.2026

- Deutsches Live-Dashboard mit fünf Statusfarben, Filtern, Vollbild und Verbindungsüberwachung.
- Produktions- und Geräteverwaltung mit Gewerken, Standorten, Abhängigkeiten und Wartung.
- Ping, TCP und simulierte Geräte mit getrennten Messwerten für Netz, Kommunikation und Betrieb.
- SQLite-Protokoll mit Dauer, Quittierung und konfigurierbaren Dashboard-Meldungen.
- Automatisierte Backend-Tests, TypeScript-Prüfung, Produktionsbuild und GitHub Actions.
