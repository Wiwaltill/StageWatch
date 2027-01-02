# StageWatch fortsetzen · 1.1.0-rc.1

**Entwicklungsbranch** `main` · Direkt auf `main` weiterarbeiten. [Originaler Masterauftrag](MASTER_DEVELOPMENT_TASK.md) · [Desktopauftrag](DESKTOP_DEVELOPMENT_TASK.md) · [Paketprotokoll](IMPLEMENTATION_STATUS.md) · [Bericht 1.0](ABSCHLUSSBERICHT.md).

## Aktueller Entwicklungsstand

- Einheitliche VLAN-Badges mit Nummer, Name und T oder U bei jeder Bildschirmbreite.
- Einzeilige VLAN-Badges in Topologie und Portdetails. Bei wenig Platz zeigt der Netzwerkbaum T und U.
- VLAN-Farben je ID in Topologie und Portdetails, auch für freie Anschlüsse. Die Farbpalette ist fest, die Mitgliedschaft stammt aus den laufenden Abfragen.
- Auto LAG in der Topologie für gegenseitig bestätigte Switch-Verbindungen. Die VLANs am Haupt-Mac und in den Portdetails bleiben sichtbar.
- M4250 mit LAG- und VLAN-Anzeige. Die lokale Historie je Port ersetzt alte automatische Gerätezuordnungen. Live geprüft sind zwei Haupt-Mac-Leitungen und die Trennung nach einem Gerätewechsel.
- Portwechsel eines Network Docks geprüft. Live bestätigte Belegung hat in beiden Portansichten Vorrang vor früheren automatischen Zuordnungen. Test in frontend/tests/port-move.tsx.
- Network Docks über Companion-ID und eindeutige Standort-IP übernehmen. Vollständige Portansicht inklusive getrennter Anschlüsse. Beim Hardwaretest MAC-Lernen und eindeutige Portbeobachtung im laufenden Betrieb prüfen.
- Die Produktionsliste kennzeichnet die im jeweiligen Fenster geöffnete Produktion mit türkisfarbenem Rahmen und „Geöffnet“. Der Überwachungsmodus bleibt separat sichtbar. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket f2417d8 geprüft. App war beendet, Gastport geschlossen. Phase Aufbau per SQLite lesend bestätigt. Nach Sicherung installiert und gestartet. Prozesse, Server, Dateien, SQLite und 49 Geräte geprüft. Keine bekannten Fehler der Markierung. Nächster Schritt ist die Kontrolle der laufenden GitHub Actions.

- Ohne Priorisierung sortiert das Dashboard alle Geräte alphabetisch mit natürlicher Zahlenfolge. Der Produktionswechsel erfolgt auf allen Seiten über **Produktion → Produktionen → Öffnen**. Das Auswahlfeld in der Kopfzeile entfällt. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket 0169649 im Aufbau nach Sicherung installiert und neu gestartet. Prozesse, Server, ausgelieferte Dateien, Datenbankintegrität und Produktion mit 49 Geräten geprüft. Nächster Schritt ist die Kontrolle der laufenden GitHub Actions. Keine bekannten Fehler dieser Änderung.

- Dashboard sortiert innerhalb der Prioritätsgruppen nach deutschem Gerätenamen mit natürlicher Zahlenfolge. Technische Fehler bleiben phasenunabhängig sichtbar. Produktionsauswahl nur auf den übrigen Seiten. Frontend, 261 Tests, Chrome in neun Größen und WKWebView bestanden. Paket ace0e95 nach Sicherung im Aufbau installiert und neu gestartet. Prozesse, Server, Frontend-Dateien, SQLite und 49 Geräte geprüft. GitHub-Prüfungen bei Abnahme noch offen. Nächster Schritt ist die Kontrolle der CI-Ergebnisse. Keine bekannten Fehler der Sortierung.

- Licht-Mac mit aktualisiertem Agenten passiv geprüft. Adressabgleich und Statusantwort funktionieren. Die Empfangsadresse wird beim Speichern automatisch ermittelt. Ein echter DHCP-Wechsel bleibt offen.
- Deaktivierte Companion-Module melden eine Warnung. Keine Variablenabfragen bis zur erneuten Aktivierung. Eine vom aktiven Modul gemeldete Trennung bleibt ein Fehler.
- Aktueller main-Stand inklusive Licht-Agent-Änderungen. 259 Tests, Frontend, WKWebView und neun Chrome-Größen bestanden. Die erste gemeinsame Browserprüfung hatte noch das Adressfeld aus dem Zwischenstand angezeigt. Nach Neubau bestanden. Paket e4e5b7b vollständig gebaut, signaturgeprüft, nach privater Sicherung im Abbau installiert und neu gestartet. App, Server, ausgelieferte Dateien und SQLite-Integrität geprüft. Live-Abgleich von 49 Geräten, 18 online nach Dashboardlogik. Ein deaktiviertes Modul meldet jetzt Warnung statt Fehler. Kein externer Schreibzugriff. GitHub-Prüfungen des App-Stands bei Abnahme noch offen. Nächster Schritt ist der Hardwaretest der nicht antwortenden Geräte bei Wiederaufbau.

- Verknüpfte grandMA3- und DMX-Key-Geräte übernehmen Sender- und Empfangsadresse vom Licht-Mac. Die Adressen werden nur am Rechner bearbeitet. Der System Monitor kommt ausschließlich vom Agenten. Agent 0.1 und 0.2 (SWA1) werden nicht mehr unterstützt. 258 Tests und Frontend-Build bestanden. Hardwareabnahme offen.

- Show-Timer und Companion werten gültige Einträge unabhängig von lückenhaften Nachbarn aus. Fehlende Zusatzwerte bei Sony, Hisense, Shure, IEM, BirdDog und M4250 lassen bestätigte Verbindungen bestehen. Unbekannter HF-Status bestätigt keine Freigabe. Fehlender Pflichtportstatus warnt, bestätigter Linkverlust bleibt ein Fehler.
- Stand 70d555f auf main. Erster Testlauf mit gesperrtem HTTPS-Testport, danach isolierter Paketstand mit 259 bestandenen Tests, Frontend-Build, neun Chrome-Größen und WKWebView geprüft. Durch e4e5b7b ergänzt und abgenommen, siehe oben. Kein bekannter Testfehler offen. Hardwareabnahme für nicht erreichbare Geräte ausstehend. Keine NDI-Empfänger gestartet.

- Licht-Agent 0.7.0 und Haupt-App zeigen bei neuen Kopplungen fünf Zeichen zum Vergleich an. Vorhandene Kopplungen aus 0.6 bleiben gültig. [Einrichtung](LIGHT_AGENT.md). 253 Python-Tests, Frontend, Chrome in neun Größen, Swift/Python-Loopback mit Kurzcode und UDP sowie universelle Agent-DMG bestanden. Echte Neukopplung und Agent-Update auf dem Licht-Mac offen. Bestehende Kopplung nicht lösen.

- QLab OSC erkennt unnummerierte Cues über /cue_id/. Fehlende Playhead-Daten lassen die bestätigte Kommunikation und die Liste laufender Cues bestehen.

- Licht-Agent 0.6.0 und Haupt-Mac finden sich nach einmaliger Kopplung bei geänderten IPv4-Adressen im selben Lichtnetz wieder. Feste Zieladresse weiterhin möglich. [Einrichtung](LIGHT_AGENT.md). 251 Tests mit lokalem Testport bestanden, vorher HTTPS-Bindung in der Sandbox gesperrt. Swift/Python-Loopback, simulierte Adresswechsel, Signatur und universelle Agent-DMG geprüft. Chrome in neun Größen mit Kopplung im Entwurf und WKWebView bestanden. Der Browsertest wartet vor der QLab-Abfrage auf die erste simulierte Beobachtung. Echte Zwei-Mac-Probe offen.

- QR-Direktansicht über HTTP ohne Zertifikat. Ausschließlich lesend, auch mit Sitzungscookie. „Anmelden“ wechselt vor der Eingabe zu HTTPS.

- „Fernzugriff aktivieren“ öffnet eine eigene HTTPS-Gastansicht auf allen Netzwerkschnittstellen. „Anmelden“ wechselt zu den Kontorechten. Zertifikatsexport und QR-Codes unter Einstellungen → Netzwerk.

- Produktionsaustausch mit Historie akzeptiert die Systemereignisse für LACP und lokale IPv4-Wechsel. Adapterbindungen bleiben lokal. Der zusätzliche Exportversuch zeigte eine veraltete Prüfung der Systemnummern. Nach Korrektur 244 Tests einschließlich HTTP-Rückimport und Frontend-Build bestanden. Erstes Paket nicht ausrollen. Nachfolger mit korrigierter Historie verwenden. GitHub-Prüfungen des Zwischenstands 9564700 gestartet.

- Automatischer IPv4-Abgleich am Haupt-Mac für aktive reale Produktionen. Getrennte Zuordnung von Adaptern, LAG und VLANs mit Ereignisprotokoll. [System](SYSTEM.md) beschreibt Grenzen und Abnahme. 243 Tests und Frontend bestanden. Adresswechsel von WLAN und Art-Net an einer flüchtigen Datenkopie simuliert, nur betroffene Felder aktualisiert. Kein echter DHCP-Wechsel. Hardwareprobe offen.

- LACP am Haupt-Mac überwacht bond0 im Sekundentakt. Bei Verlust der Redundanz warnt StageWatch, bei Totalausfall folgt ein kritischer Alarm. Siehe [System](SYSTEM.md). 238 Tests, Frontend und isolierter WKWebView-Test bestanden. Paketbau samt Signatur, Upgrade, WKWebView und DMG bestanden. Lokal nach privater Sicherung installiert. Prozesse, Startseite, Frontend, Datenbankintegrität und Produktion geprüft. Health-API ohne Anmeldung 401. Installierte App meldete en33 inaktiv und schloss nach 9 s bei 2/2 automatisch. Abbau ohne Ton. Isolierter Zeitversuch nach Korrektur des Row/Tupel-Vergleichs: 0,90 s bis Warnung, 1,01 s bis kritisch, 1,00 s bis Schließung (jeweils ab simuliertem Zustandswechsel, ohne Oberfläche). Kontrollierte Hardwareabnahme mit Ton bleibt offen. CI für 3ad4059: [StageWatch](https://github.com/Wiwaltill/StageWatch/actions/runs/52641678820) fehlgeschlagen beim Außenklick wie auf dda63c5, [macOS](https://github.com/Wiwaltill/StageWatch/actions/runs/52641678868) bestanden.

- Der Browsertest wartet vor dem Außenklick auf das Ende der automatischen Einrichtung. Der erste lokale Lauf scheiterte später beim simulierten QLab-Passcode. Wiederholung nach Anpassung in Chrome in neun Größen bestanden, 238 Python-Tests und Frontend erneut grün. Keine App-Änderung.

- Menüleistenfenster und App-Dialoge schließen bei Außenklick. Escape schließt den obersten Dialog. Kritische Meldungen bleiben über „Alarm öffnen“ erreichbar.

- Das Menüleistenfenster zeigt den Wachschutz für Haupt-Mac und Licht-Mac getrennt über die vorhandenen Statusmeldungen.

- „Alle quittieren“ erfasst alle noch unquittierten aktiven Meldungen der ausgewählten Produktion einschließlich Informationen, Folgefehlern und stummgeschalteten Meldungen.

- Mehrfaches Quittieren derselben Störung erhält den ersten Zeitstempel. Die geschlossene Menüleiste bereitet die Geräteliste erst beim Öffnen auf.

- Show-Modus für Haupt-Mac und Licht-Agent 0.5.0 mit automatischem Wachschutz für Rechner und Display von Einlass bis einschließlich Showende und lokaler manueller Auswahl.

- Schallpegel Schorsch wird als lokale Audio-App erkannt. „Audio und Funk“ zeigt App-Status und den letzten gespeicherten Messpunkt getrennt. In der Show prüft die Erwartungsmatrix die Aktualität des Messprotokolls.

- Agent 0.4 liefert Systemwerte und den Ressourcenverbrauch der ausgewählten App im bestehenden Heartbeat. Die Systemperformance vergleicht Haupt- und Licht-Mac.

- Alle sechs macOS-Einstellungen nutzen flexible Spalten und gruppierte Optionen. Das Fenster merkt sich Größe und Position. Checkboxen stehen direkt neben ihrem Text.

- Integrationen nutzen je nach Fensterbreite eine bis vier Spalten. Geräteeditor, Companion, Show-Timer, Magewell, SNMP und Widget-Einstellungen erhalten mehr Platz für Felder und Beschriftungen.

- MA-Net3 und System Monitor mit umlaufendem Innenabstand und gestapelten Werten in schmalen Karten. Der QLab-Passcodebereich trennt Eingabe, Aktionen und Rückmeldung.

- ATEM ISO meldete für die T9 während REC den Datenträgerwert 12. Mac-Paket installiert und neu gestartet. Der Decoder bestätigte mit einer weiteren passiv empfangenen Meldung „Aufnahme“.

- Das Menüleistenfenster zeigt die betroffenen Geräte der ausgewählten Produktion nach Schweregrad mit Kategorie und Quittierungsstatus. Leere Listen bleiben verborgen.

- QLab-View-Zugriff und Cue-Daten direkt bestätigt. Die Playhead-Antwort nennt in JSON die Cue-Nummer. Noch offen sind der Sichtvergleich im angemeldeten Fenster und Cue-Wechsel im Betrieb.

- ATEM ISO schätzt die Dauer zwischen Zeitmeldungen. Lokal installiert und neu gestartet. Am Mischer noch laufende Aufnahme beim Verbinden, STOP und erneuten Start abgleichen.

- Separater Fehlerzähler in der macOS-Menüleiste für offene, phasenbewertete Fehler der ausgewählten aktiven Produktion. Standardmäßig aktiv, bei null ausgeblendet.

- QLab akzeptiert jetzt auch `ok:` im Verbindungsdialog. Der bisherige Sperrvermerk enthält keinen Code. Nach dem Update den View-Code im Gerät einmal neu speichern und die Cue-Anzeige am realen Workspace prüfen.

- Die macOS-Menüleiste zeigt den Warnungszähler erst ab einer offenen Warnung. Das Symbol und andere ausgewählte Anzeigen bleiben sichtbar.

- QLab 5 auf demselben Mac unterstützt einen eigenen View-Passcode. In der Geräteverwaltung den erkannten Workspace kontrollieren und den vierstelligen Code separat speichern. [Anleitung](SHOW.md#qlab-passcode-für-den-lokalen-mac). Anmeldung und Cue-Abgleich am realen Workspace stehen noch aus.

- Menüleiste bewertet offene Phasenmeldungen und Pflichtregeln. Optionale Geräte allein lösen keinen roten Gesamtstatus aus. Checkboxen für Menüleiste und Alarmtöne stehen direkt vor dem Text.

- Menüleiste und Dashboard verwenden dieselbe serverseitige Online-Zählung für laufende Anwendungen, verbundene Module, NDI und den Stage Router. Die technische Betriebsbewertung bleibt getrennt.

- Beide ATEM-Prüfungen arbeiten direkt über UDP 9910. Bei bisherigen Einträgen ohne IP einmal außerhalb der Show **Automatische Einrichtung starten** oder die IP manuell ergänzen. Keine Companion-Livewerte. [Einrichtung und Abnahme](RECORDING.md). Beide Modelle direkt erreicht, PGM/PVW empfangen. Beim ISO kein Medium. Companion-API verweigerte den Import (403). Adresszuordnung, Aufnahme- und Ausfalltest offen.

- MA-Net3 zeigt Showfile und Sessionverkehr am grandMA3-Agentengerät. Empfang über zwei Standardgruppen auf dem Haupt-Mac, ohne Lua. [Einrichtung](LIGHT_AGENT.md#ma-net3-auf-dem-haupt-mac)

- Licht-Agent 0.3.0 wertet den grandMA3 System Monitor ohne Lua aus. Für ältere Agenten kann die Desktop-App am Haupt-Mac mitlesen.

- Eine Verknüpfung am Licht-Mac legt grandMA3 und DMX-Key als abhängige Geräte an oder aktualisiert ihre Agent-Adressen.

- Licht-Agent 0.2.0 sendet bei Statuswechsel und mit wählbarem Lebenszeichen (2, 30 oder 60 Sekunden). Empfänger unterstützt weiterhin 0.1.0.

- Große ARP-Tabellen werden zeilenweise gelesen. Die MAC-Prüfung für Magewell und M4250 behält nur relevante Einträge und prüft auch Konflikte am Tabellenende. Bei Abbruch oder Zeitüberschreitung bleibt der Zugang gesperrt.

- StageWatch Agent 0.1.0 als separate macOS-App mit optionalem Anmeldestart, Prozess- und USB-Prüfung über UDP 9031. Kein Lua für diese Prüfungen erforderlich.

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


Nach Änderungen an der Anwendung auf Tills Mac den [lokalen Update-Ablauf](../AGENTS.md#automatisches-lokales-update-auf-tills-mac) automatisch durchführen.

Die im Paketprotokoll unter 1.1 aufgeführten Schritte bauen auf dem vollständigen RC 1.0 mit Schema 4 auf. Keine Zusammenführung, Veröffentlichung oder Freigabe für eine Vorstellung. Der [Desktopbericht](DESKTOP_REPORT.md) enthält Aufnahmen, Ergebnisse, lokale Prüfsummen und die offenen Bereiche. Paketstand 7ac15ab als [Actions-Artefakt](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622/artifacts/18005407574) verfügbar. Dieses Paket liegt vor der Korrektur des Anmeldeformulars. Der [Entwurf PR 2](https://github.com/Wiwaltill/StageWatch/pull/2) bleibt offen.

## Zuletzt abgeschlossene Aufgabe

- QLab-Playhead nach Cue-ID zugeordnet und Zeitlimit isoliert.

- QR-Direktzugang und HTTPS-Wechsel getestet.

- HTTPS-Gastansicht und Anmeldung über den zusätzlichen Listener umgesetzt.

- Außenklick und Escape für Popups umgesetzt.

- Wachschutzanzeige im Menüleistenfenster ergänzt.

- Sammelquittierung getestet und installiert. Einlass und lokaler Wachschutz nach Neustart bestätigt.

- Quittierung und Menüleistenaufwand überarbeitet. 234 Tests, Frontend und WKWebView bestanden.

- Show-Modus für Haupt-Mac und Licht-Agent 0.5.0 mit automatischem Wachschutz für Rechner und Display von Einlass bis einschließlich Showende und lokaler manueller Auswahl.

- Schallpegel Schorsch wird als lokale Audio-App erkannt. „Audio und Funk“ zeigt App-Status und den letzten gespeicherten Messpunkt getrennt. In der Show prüft die Erwartungsmatrix die Aktualität des Messprotokolls.

- Agent 0.4 liefert Systemwerte und den Ressourcenverbrauch der ausgewählten App im bestehenden Heartbeat. Die Systemperformance vergleicht Haupt- und Licht-Mac.

- Desktopentwicklung bis 6c4e18c vollständig in `main` übernommen. Beide früheren Entwicklungsbranches lokal und auf GitHub entfernt.

- Alle sechs macOS-Einstellungen nutzen flexible Spalten und gruppierte Optionen. Das Fenster merkt sich Größe und Position. Checkboxen stehen direkt neben ihrem Text.

- Integrationen nutzen je nach Fensterbreite eine bis vier Spalten. Geräteeditor, Companion, Show-Timer, Magewell, SNMP und Widget-Einstellungen erhalten mehr Platz für Felder und Beschriftungen.

- MA-Net3 und System Monitor mit umlaufendem Innenabstand und gestapelten Werten in schmalen Karten. Der QLab-Passcodebereich trennt Eingabe, Aktionen und Rückmeldung.

- Das Menüleistenfenster zeigt die betroffenen Geräte der ausgewählten Produktion nach Schweregrad mit Kategorie und Quittierungsstatus. Leere Listen bleiben verborgen.

- Separater Fehlerzähler in der macOS-Menüleiste für offene, phasenbewertete Fehler der ausgewählten aktiven Produktion. Standardmäßig aktiv, bei null ausgeblendet.

- Die macOS-Menüleiste zeigt den Warnungszähler erst ab einer offenen Warnung. Das Symbol und andere ausgewählte Anzeigen bleiben sichtbar.

- Menüleiste bewertet offene Phasenmeldungen und Pflichtregeln. Optionale Geräte allein lösen keinen roten Gesamtstatus aus. Checkboxen für Menüleiste und Alarmtöne stehen direkt vor dem Text.

- Menüleiste und Dashboard verwenden dieselbe serverseitige Online-Zählung für laufende Anwendungen, verbundene Module, NDI und den Stage Router. Die technische Betriebsbewertung bleibt getrennt.

- MA-Net3 zeigt Showfile und Sessionverkehr am grandMA3-Agentengerät. Empfang über zwei Standardgruppen auf dem Haupt-Mac, ohne Lua. [Einrichtung](LIGHT_AGENT.md#ma-net3-auf-dem-haupt-mac)

- Licht-Agent 0.3.0 wertet den grandMA3 System Monitor ohne Lua aus. Für ältere Agenten kann die Desktop-App am Haupt-Mac mitlesen.

- Agent 0.2.0 mit Statuswechseln und Intervallen paketiert. Automatische Verknüpfung am Rechner getestet, Haupt-App installiert und Empfangssocket verifiziert. Laufende Produktion nicht umkonfiguriert.

- ARP-Lesen für große Tabellen korrigiert, App gesichert und aktualisiert. Beide M4250 und Magewell HDMI 1 nach Neustart lesend bestätigt. Die verbleibende Warnung betrifft den vom Decoder als unverbunden gemeldeten Ausgang.

- Licht-Agent und Empfänger installiert bzw. paketiert. Haupt-App gesichert, aktualisiert, neu gestartet und UDP-Bindung geprüft. Agent nur als DMG gebaut. [Anleitung](LIGHT_AGENT.md).

- grandMA3 onPC 2.5.1.1 · [StageWatch.xml](grandma3/StageWatch.xml) enthält den OSC-Sender vollständig. Kein separater Lua-Import nötig.

M4250-MAC-Prüfung bei VLANs korrigiert und installiert. Nach Neustart beide Switches über Ping und SNMPv3 geprüft. Je zwölf Ports und grüne Anzeige per Frontendlogik bestätigt, keine Sichtprüfung im angemeldeten Fenster.

## Aktuell bearbeitete Aufgabe

QR-Direktzugriff isoliert geprüft. Am echten iPad zuerst ohne Zertifikat testen. HTTPS-Vertrauen nur zum Bearbeiten erforderlich.

Wachschutz bei Einlass auf beiden Macs bestätigt. Update im Testbetrieb mit Freigabe installiert. Beobachtung des gemeldeten Hängers offen.

Menüleistenstatus und Checkboxen geprüft. Nächste Abnahme bei regulärem Phasenwechsel mit individuell verpflichtenden Geräten. Kein automatischer Wechsel.

MA-Net3 mit grandMA3 onPC 2.5.1.1 geprüft. Sessionrolle bleibt offen. Frühere OSC-Integration bleibt optional. Keine Installation oder Änderungen auf dem Lichtsystem durch Codex.

## Konkret nächste Schritte

Auf einem echten iPad das Zertifikatsvertrauen, den QR-Code im Techniknetz sowie den Wechsel Gast → Admin → Gast testen. Freigabe nur auf ausdrücklichen Wunsch einschalten.

Menüleistenfenster mit Klick in StageWatch und in eine andere App am Mac prüfen.

Beim nächsten regulären Wechsel auf Einlass die Reaktionszeit prüfen.

Agent 0.5 bei Einlass, Showende und Abbau bestätigt. Beim nächsten Test die beiden Menüleistenwerte vergleichen. Kein automatischer Phasenwechsel.

- Bei verbundenem HDMI-Ziel erneut den Ausgangsstatus prüfen. Kein zusätzlicher NDI-Empfänger.

- Agent 0.3.0 auf dem separaten Licht-Mac manuell installieren und Übergabe vom Desktop-Leser prüfen, danach und App sowie USB-Gerät zuordnen. In einer Testumgebung getrennte Ausfälle, Hintergrundbetrieb und optionalen Anmeldestart prüfen. Keine DMX-Freigabe aus der USB-Präsenz ableiten.

- Beim nächsten realen Erstkontakt die Zuordnung und nach einem DHCP-Wechsel die weitere Nutzung der Geräteprofile prüfen.

1. AGENTS.md und die oben verlinkten Dokumente lesen, Arbeitsbaum und Verlauf prüfen. Die nächste Aufgabe anhand des Desktopauftrags fortsetzen.
2. Python 3.12 und Node 22 nach README einrichten. Für Versuche immer eine temporäre STAGEWATCH_DB oder das isolierte Paketprüfprogramm verwenden. Tests immer getrennt von der Installation durchführen. Lokale Updates nach AGENTS.md. Abfragen der Veranstaltungstechnik ausschließlich lesend im freigegebenen Umfang. Pro Arbeitspaket getrennt committen, beide Protokolle aktualisieren.
3. Vor Push `python -m pytest -q` und `npm run build --prefix frontend` ausführen. [Browserprüfung](MONITOR.md), [Mac-Paket](INSTALLATION_MACOS.md) und Actions kontrollieren. [Abnahme](ABNAHME.md) und [Dauerlast](LASTTEST.md) separat im Wartungsfenster.

## Offene Fehler

Kurzer Hänger beim Einlass gemeldet, Ursache offen. Kein passender macOS-Hangbericht gefunden.

[Grenzen der Integrationen](KNOWN_LIMITATIONS.md) gelten weiter. Keine positiven Betriebsannahmen aus Ping, Prozesslauf oder Quellenauswahl ableiten. Einzelne Bedienfelder für eingeschränkte Rollen bleiben sichtbar, der Server prüft Schreibrechte.

## Ausstehende Tests

[Hardwareabnahme](HARDWARE_VALIDATION.md) einschließlich iPad über TLS mit WLAN-Wechsel, Monitorwechsel, Ruhezustand und Energieversorgung, Gatekeeper, reale Geräte, parallele Showprogramme, Audio-Routing und Generalprobe. Browsergrößen ersetzen keine physische Prüfung.

## Blockierte Funktionen

Developer-ID-Signierung und Apple-Notarisierung benötigen eigene Zugangsdaten. Einzelne Switch-, Funk-, Clock-, grandMA3- und ISO-Angaben benötigen echte Quellen. [Multiview-Auftrag](external-integrations/NDI-Multiview.md). Die Freigabe setzt Abnahme und ausdrückliche Zustimmung voraus.

## Privater Bestand

Die bisherige Installation speichert unter Application Support, getrennt vom ignorierten Verzeichnis data. Der frühere Karneval-Export mit 46 Objekten und neun Zuordnungen enthält Netzdetails und bleibt privat. Bei einem Update Datenordner beibehalten, keinen erneuten Import auslösen. Für Tests Demo und Karneval-Vorlage verwenden.

## Frühere Übergaben bis 77f6c56

### Abgeschlossene Arbeiten

- Dashboard-Diagramme starten ohne gespeicherte Zeitwahl mit fünf Minuten. Eine Minute bleibt auswählbar.

- Netzwerkverlauf und Switch-Editor. Reale Messung über eine 32-Bit-Grenze ohne Ausfall der neuen Rate bestätigt.

- Stream Decks als dritte Ebene im Netzwerkbaum. Bei einem geplanten Wechsel die Zuordnung nach dem nächsten Companion-Abgleich prüfen.

- Netzwerkbaum mit grafischer Anzeige paralleler Switch-Verbindungen. Nächste Hardwareprüfung bei einem geplanten Kabelwechsel.

- Automatische Netzwerktopologie mit beidseitig bestätigten LLDP-Portpaaren, separaten Abhängigkeiten und aktueller PoE-Anzeige.

- Automatische MAC-Erfassung beim ersten eindeutigen Direktkontakt. Keine zusätzlichen Geräteabfragen.

- Netgear M4250-10G2F-PoE+ zeigt portgenaue Leistung, LLDP-Nachbarn und eindeutige Gerätezuordnungen anhand der Switch- und ARP-Tabellen.

- Netgear M4250 unterstützt SNMPv3 mit SHA512 und Encryption None über den eingebetteten PySNMP-Client. Bestehende SHA-1-Profile bleiben lesbar.

- Netgear M4250 unterstützt lokale SNMPv3-Leseprofile mit SHA ohne Verschlüsselung unter Integrationen. Eindeutige Portnamen können die zwölf physischen Anschlüsse automatisch zuordnen.

- Sennheiser SR IEM G4 unterstützt direkte Statusabfragen. Dashboard und Audioübersicht zeigen Frequenz, Modus und HF-Stummschaltung.

- BirdDog PLAY erscheint bei bestätigtem NDI-Empfang grün. Der Signalweg zeigt für PLAY keinen HDMI-Status. Magewell behält die Ausgangsprüfung.

- Signalwege zeigen den gemeldeten Decoderausgang ohne zusätzliche Bildbestätigung. Die Zielzuordnung bleibt erhalten.

- Direkt abgefragte Magewell-Decoder werden bei verbundener NDI-Quelle, gültigen Videodaten und verbundenem oder aktivem Ausgang grün. Warnungen und Fehler behalten Vorrang. Der Signalweg trennt den Anschluss von der Sichtprüfung.

- Magewell Pro Convert unterstützt lokale Zugangsdaten je Decoder unter Integrationen und erneuert abgelaufene Sitzungen für lesende Statusabfragen.

- BirdDog PLAY erkennt die kurzen Statusfelder für Verbindung, Auflösung, Bildrate und Bitrate. Quellen werden ohne eigenen NDI-Empfänger zugeordnet. Magewell-Signalprüfung bei geschützter API weiterhin offen.
- Aktuelle Modulverbindungen beider ATEM-Adapter und weiterer Integrationen erscheinen grün und zählen im Dashboard als online. Betriebszustand, Signal und Aufnahme bleiben getrennt. Warnungen und Fehler haben Vorrang. Live-Test des verbundenen SDI Pro ISO offen.
- Breitere Eingabemasken, getrennte Aktionsleisten, flexible Feldgruppen und mehr Platz in Alarmen und der automatischen Einrichtung. Bei sehr niedrigen Fenstern scrollen die Leisten mit. Sichtprüfung auf einem realen iPad offen.
- Erwartungsmatrix mit getrennten Werkzeugen, Hinweisen und gleich breiten Phasen. Flexible Spalten für Betriebsphasen, Checklisten, Produktionen, Switches und Systemperformance. Arbeitsfläche auch über 2160 px. Browser und WKWebView geprüft.
- Alle fünf Systemseiten nutzen die Fensterbreite. Ab 800 px stehen zwei Spalten bereit, die Diagnose zeigt ab 1160 px drei Gruppen und darunter die Lesefehler je Adapter. Browser und WKWebView geprüft.
- Integrationen zeigen offene Geräte in gleich breiten Karten mit separaten Hinweisen und mehr Abstand zwischen den Abschnitten. Browser und WKWebView geprüft.
- Licht und Timecode sowie Audio und Funk erhalten umlaufende Innenabstände. Die Timecode-Ziffern passen sich der Kartenbreite an. Eine fehlende Art-Net-Adresse erscheint als Strich. Browser und WKWebView geprüft.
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
- Anzeige und Alarme für dedizierte Timecode-Signale getrennt. 147 Tests und neun Browsergrößen bestanden. Erster Testlauf mit fehlendem Gerätetyp im Scheduler korrigiert. Liveprüfung in Aufbau bestanden. Zunächst beide unbekannt ohne Pakete, dann beide grün „Läuft“ bei 25 fps in einer isolierten Browseransicht der zwei Produktionseinträge mit echten Eingangsdaten. Art-Net passiv mitgelesen, MTC über CoreMIDI. Phasenwechsel nur simuliert. Installierte App neu gestartet, 46 Konfigurationen unverändert.
- Der Vorlageneintrag bleibt für Abhängigkeiten erhalten. 45 sichtbare Geräte, MacBook Licht weiterhin aufgeführt. 145 Python-Tests und neun Browsergrößen bestanden.
- Art-Net-Suche wertet lokale Broadcast-Ziele und vorhandene StageWatch-Sockets aus. Absenderprüfung bleibt strikt. 145 Tests einschließlich 25-fps-Broadcast bestanden.
- Keychain-Zugriff und Token aus Umgebungsvariablen entfernt. Nach dem Neustart Lesetoken erneut eingeben. 144 Tests bestanden.
- Multiview in App-Erkennung, Vorlage, Geräteeditor und Systemüberwachung vereinheitlicht. NDI-Sender separat belassen. 144 Python-Tests und neun Browsergrößen bestanden.
- Signalzuordnungen und Grenzen der passiven Erkennung dokumentiert. Export-Rundlauf, Teilbefunde und 143 Tests bestanden. Livevergleich bei laufender Timeline und Surface-Freigabe noch ausstehend.
- Origin-gebundener GET-Test und eindeutige Stream-Deck-Zuordnung, Dock ohne IP als indirekter Teilbefund. 143 Tests und neun Browsergrößen bestanden. Erfolgreicher Hardwareabruf mit Lesetoken ausstehend.
- Eindeutige laufende Signale ergänzen leere Zuordnungen. Bestehende Empfänger werden im Server wiederverwendet, belegte Ports bleiben unangetastet. 141 Tests bestanden.
- NDI-Quelle anhand eindeutiger Ankündigungen zuordnen oder im Editor wählen. Keine Aussage über Bildfluss. 140 Tests bestanden.
- Super Timecode Converter in Vorlage, Art-Net-Quelle und Prozessanzeige einheitlich benennen. Alte Vorlagennamen werden bei der Anzeige berücksichtigt. Originalaufträge unverändert belassen.
- Geräteeditor wählt Prüfungen anhand von Profil, Modellname und Adresse vor. Gespeicherte Prüfungen haben Vorrang. Nur passende Felder erscheinen, die manuelle Auswahl bleibt verfügbar. Regeln unter frontend/src/deviceChecks.ts, Tests unter bench/browser.py. Keine automatische Bestandsmigration.
- Infozeile beim Scrollen oben und unten mit Abstand anzeigen. Geräteprüfungen im responsiven Raster ausrichten und die einzelne Null neben dem TCP-Port entfernen. Bei Änderungen im Geräteeditor die Browseraufnahmen banner, popup und checks vergleichen.
- Sony und Hisense können über Companion bei aktueller, vollständiger Kommunikation und bestätigtem Betrieb grün werden. Die direkte Netzwerkerreichbarkeit bleibt ungeprüft. Lesender Abgleich aller 46 Einträge abgeschlossen. BirdDog-Modulstatus und fehlende Client-Zuordnungen weiter prüfen.
- Navigation bleibt beim Scrollen oben. Dialoge überdecken die Infozeile und sperren das Scrollen im Hintergrund.
- Lokale Netzsuche mit eindeutigem Namens- oder MAC-Abgleich und optionaler Wiederholung je Minute ergänzt. 135 Python-Tests, Statusprüfung, Frontend-Build und neun Browsergrößen bestanden.
- Aktuelle Teilbefunde für Mac-Prozesse, Ping und Kommunikation in Dashboard und Geräteansicht anzeigen. Betriebsbewertung bleibt getrennt.
- Aktive IPv4-Netze automatisch erkennen, Ping und TCP über Systemrouten führen und die manuelle Netzwerkseite entfernen.
- Fehlende Netzwerkantworten im Einrichtungsdialog live und getrennt von Zuordnungen anzeigen. 128 Tests und neun Browsergrößen bestanden.
- Automatische Einrichtung für aktive Produktionen mit GET-Abgleich und lokaler Speicherung ergänzt. 128 Tests und Browserprüfung bestanden.
- Lokale Mac-Prozesse werden separat vom Betriebszustand erkannt. Fünf laufende Anwendungen im Abgleich gefunden.

Für Karneval 2027 wurden neun Geräte mit der Automatik eingerichtet oder auf präzisere Prüfungen umgestellt. Der Abgleich nach dem Speichern ergab keine weiteren eindeutigen Änderungen. Konkrete Adressen und private Konfiguration bleiben lokal. Keine Steuerbefehle senden.

Kompakte Geräteliste mit Fehlerpriorität, Schnellerfassung und Vorschlägen für nummerierte Serien ergänzt.

Menü, Titelzeile, Hinweisleiste und Statuskarten verkleinert.

Abstand zwischen Menü und Hinweisleiste an die Seitenränder angepasst. Option „Angemeldet bleiben“ für 30 Tage ergänzt. Anmeldeformular auf Kartenbreite begrenzt und Layoutprüfungen ergänzt. Vorher 1.1.0-rc.1 mit Screenshots und Paketnachweisen übergeben – Mac-Paket, 122 Python-Tests, Frontend, Browser, AppKit, WKWebView, Update und Wiederanlauf bestanden. [Mac-Build](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315622), [Push-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52183315684) und [PR-CI](https://github.com/Wiwaltill/StageWatch/actions/runs/52183319787) für den Paketstand erfolgreich.

### Damaliger Arbeitsstand

Beide M4250 mit SHA512/authNoPriv live gelesen. Je zwölf eindeutige Portnamen und Empfangszähler bestätigt. PoE-Gruppe 1 und Portbelegung live geprüft. Offen bleibt die Identität an Switch 2 Port 8. Bei einem späteren Umstecken die Live-Zuordnung prüfen.

IEM-G4-Adapter mit Sender getestet. Weitere Firmwarevarianten und reale HF-Stummschaltung bei Gelegenheit prüfen. Pegel benötigen ein Abonnement und bleiben deaktiviert.

Magewell HDMI 1 mit Live-Daten geprüft. Nächste Schritte sind die Hardwaretests für HDMI 2 und SDI, sobald verfügbar. Ausgangsstatus der SDI-Firmware prüfen. Einen Bildstatus am Ziel erst bei einer passenden Zielgeräteintegration wieder vorsehen.

Nach Anschluss der Timer-Clients und mit passender Companion-Lesefreigabe erneut abgleichen. Netzwerkmeldungen und Signalquellen am Gerät verifizieren. Nächste Phase ist die Hardwareabnahme im abgestimmten Wartungsfenster. Hierzu [H3](HARDWARE_VALIDATION.md) mit dem M3 Max, den vorgesehenen Ausgaben und einem echten iPad abarbeiten. Der bisherige Mac-Bestand bleibt unverändert.

### Nachtrag Show-Modus
Haupt-App installiert und geprüft. Beim Update war die konfigurierte Lichtnetz-Schnittstelle nicht verfügbar. Lichtnetz und Rückmeldung inzwischen bei Einlass bestätigt. Bis zur ersten bestätigten Wachmeldung bei Bedarf lokal „Immer wach“ wählen.
