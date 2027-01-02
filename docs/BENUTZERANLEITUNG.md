# StageWatch im Showbetrieb

Für den Einstieg den [Schnellstart](SCHNELLSTART.md) verwenden. Die [erste Geräteprobe](FIRST_REAL_WORLD_TEST.md) beschreibt den Ablauf mit realer Technik. Die technische Leitung entscheidet über den Einsatz anhand der [Abnahme](ABNAHME.md).

## Arbeitsfenster auf dem Mac

Beim Start öffnet StageWatch ein eigenes Fenster. Am Haupt-Mac zuerst lokal anmelden. Die App startet den Server und prüft die Datenbank. Die Signalkurve links oben öffnet das Dashboard. Die vier Menüs teilen die Bedienung auf.

| Bereich | Häufige Aufgaben |
| --- | --- |
| Übersicht · ⌘1 | Dashboard, Systemcheck, Störungen und Ereignisprotokoll |
| Monitoring · ⌘2 | Systemperformance, Netzwerk und Topologie, Recording, Video und NDI, Audio und Funk, Licht und Timecode, Signalwege |
| Produktion · ⌘3 | Produktionen, Geräte, Betriebsphasen, Erwartungsmatrix, Checklisten und Integrationen |
| System · ⌘4 | Konto, Benutzerverwaltung, Sicherungen, Diagnose und Versionsinfo |

Mit **⌘N** oder dem Pfeilsymbol neben der Überschrift die Ansicht in einem eigenen Fenster öffnen. Das Fenster kann eine andere Seite oder ein anderes gespeichertes Layout anzeigen. **Fenster** listet die geöffneten Ansichten. **Ansicht → Im Vordergrund halten umschalten** nur bewusst für ein geeignetes Display wählen. Mit **⌃⌘F** in Vollbild wechseln. Der Monitoring-Modus blendet die Bedienleisten aus. Rotation erfolgt nur nach Aktivierung.

**⌘W** schließt das Fenster. Im Standardbetrieb läuft der Server für die anderen Arbeitsplätze und die Alarmierung weiter. Per Dock oder Menüleistensymbol das Fenster wieder öffnen. **⌘Q** beendet auch die Überwachung. Bei aktiver Show oder unklarem Status verlangt StageWatch eine Bestätigung. Beim Neustart bleibt die zuletzt verwendete Ansicht erhalten, Vollbild und Vordergrund müssen bewusst erneut gewählt werden.

**⌘,** öffnet die Mac-Einstellungen. Unter **Allgemein** Start und Wiederherstellung festlegen. Unter **Darstellung** Skalierung, Dichte, Dashboard-Diagramme und Statuszeile wählen. CPU und Netzwerk zeigen standardmäßig die letzten fünf Minuten. Eine gespeicherte Zeitwahl bleibt erhalten. Ein Klick auf die Kurven öffnet die Systemperformance mit eigener Zeitwahl. **Alarmierung** enthält die systemweiten Einstellungen dieser Installation. **Netzwerk** zeigt Schnittstellen, TLS und den iPad-QR-Code bei aktiver Freigabe. **Daten** zeigt den Speicherort und die Aufbewahrung der komprimierten Systemmessungen im Arbeitsspeicher. **Erweitert** enthält Serveraktionen, Diagnose und den Zugang zu den Sicherungen. Für Konten und produktionsbezogene Daten gelten die Serverrollen.

Ein Klick auf die Signalkurve in der macOS-Menüleiste zeigt die ausgewählte Produktion, den Zustand des Servers und die bestätigten Aufnahmen im Verhältnis zum Bedarf der Phase. Die kritische Gesamtzahl berücksichtigt alle aktiven realen Produktionen. Solange keine reale Produktion aktiv ist, sind Demo-Meldungen möglich. Mit Rechtsklick das Servermenü öffnen.

Im Menüleistenfenster stehen offene kritische Störungen, Fehler und Warnungen der ausgewählten aktiven Produktion. Die Liste zeigt Gerät, Kategorie und gegebenenfalls „Quittiert“. Ab fünf Einträgen scrollen. Bei abgeschnittenen Namen oder Kategorien den Mauszeiger über den Text halten. Hinweise erscheinen hier nicht. Bei fehlender Verbindung werden die Meldungen ausgeblendet. Die Checkboxen für die Zähler ändern die Liste nicht.

Der Gesamtstatus sowie die Zähler für Warnungen und Fehler verwenden die offenen Meldungen der Phasenbewertung einschließlich Verzögerung und Eskalation. Quittierte und stummgeschaltete Meldungen bleiben bis zur Behebung sichtbar. Hinweise setzen den Gesamtstatus nicht auf Fehler. Offene Pflichtanforderungen ohne höherwertige Meldung ergeben „Unvollständig“. „Keine Alarme“ kann auch dann erscheinen, wenn optionale Geräte ausgeschaltet sind. Die Online-Zahl bleibt unabhängig davon. Unter Darstellung → Menüleiste steuern die Checkboxen nur die Anzeige. „Fehler“ ist standardmäßig aktiviert. Fehler und Warnungen der ausgewählten aktiven Produktion erscheinen erst ab dem ersten offenen Eintrag. Kritische Störungen werden separat gezählt.

### Alarmierung ohne Fokuswechsel

Unter **Einstellungen → Alarmierung** native Mitteilungen, Dock-Aufmerksamkeit und Ton einzeln aktivieren. Der Ton ist anfangs ausgeschaltet. Erst das Audio-Routing prüfen. Ein Mac-Prozess spielt die lokalen Signale für alle Fenster ab. Browser auf anderen Arbeitsplätzen geben Töne nach ihrer jeweiligen Freigabe aus. Ein Klick auf eine Mitteilung öffnet die betreffende Störung, gegebenenfalls nach Anmeldung. Für einen Test im Zahnradmenü **Alarme und Test** aufrufen, einen Test wählen und wieder beenden. Ein freigeschalteter Testton kann auch in einer stillen Phase hörbar sein.

## Offene Integrationen

Unter **Produktion → Integrationen → Noch einzurichten** stehen in jeder realen Produktion Geräte ohne Prüfung und Prüfungen mit fehlenden Pflichtangaben. Ein Klick öffnet das Gerät. Pro Integration steht die Anzahl offener Geräte daneben. Die Übersicht prüft die Konfiguration. Ob ein Gerät antwortet oder eine Leseberechtigung gültig ist, zeigt das Monitoring. Die Adressen bleiben pro Produktion getrennt.

Die Karneval-Vorlage und die automatische Einrichtung bereiten bei eindeutigen Namen Shure QLXD4, Netgear M4250 mit Ping, MacBook Licht mit Ping und grandMA3 onPC und DMX-Key mit dem [StageWatch Agent](LIGHT_AGENT.md) vor. Geräte ohne Adresse bleiben inaktiv. Die Netzsuche darf eindeutige Bonjour- oder MAC-Treffer übernehmen. Für den Switch genügt zunächst die IP für Ping. SNMP benötigt zusätzlich zwölf Portindizes und ein lokales Leseprofil. Für den Agenten sind Sender und Empfangsadresse nötig. Nur für die optionale Sequenz- und Cue-Anzeige wird ein OSC-Export benötigt.

## Geräte schnell finden und anlegen

Unter **Produktion → Geräte** stehen Fehler zuerst. **Auffällig** filtert die Liste. Die Suche findet Namen, IP-Adressen, Gewerke und Standorte. **Technische Ansicht** öffnet die Gruppierung, Netzzuordnung und getrennten Zustände für Netzwerk, Kommunikation, Betrieb und Signal.

Unter **Gerät hinzufügen** den Modellnamen eintragen, etwa „Shure QLXD4 3“. Der Editor schlägt die Empfängerprüfung vor und zeigt die zugehörigen Felder. Bei nummerierten Serien übernimmt er Gewerk und Standort, sofern diese eindeutig sind. Adressen und Instanzlabels werden nie aus der Nummer abgeleitet. Sony Alpha und Hisense laufen über Companion. Bei BirdDog und Magewell zwischen Geräte-API und Companion wählen.

**Automatisch** kennzeichnet einen Vorschlag für ein Gerät ohne gespeicherte Prüfung. Für ein unbekanntes Netzwerkgerät mit IPv4-Adresse wird Ping vorgeschlagen. Das bestätigt nur die Erreichbarkeit. **Eingerichtet** zeigt die gespeicherte Auswahl, auch beim Umbenennen. Fehlende Adressen oder Instanzen ergänzen. Unter **Manuell auswählen** lassen sich Prüfungen ergänzen oder abwählen. Erst **Speichern** übernimmt Änderungen. Im Entwurf bleiben Abfragen aus. Weitere Einstellungen finden sich unter **Meldungen, Wartung und weitere Optionen**.

## Produktion und Arbeitsplatz vorbereiten

Die Produktion oben auswählen. Die Ansicht merkt sich die Auswahl lokal. **Öffnen** wechselt die Ansicht. Über den Zustand unter **Produktionen** legt ein Administrator fest, welche Produktionen der Server tatsächlich überwacht.

| Zustand | Wirkung |
| --- | --- |
| Entwurf | Aufbau und Konfiguration ohne Geräteabfragen |
| Aktiv | Die freigegebenen Prüfungen laufen serverseitig, auch wenn ein Browser geschlossen ist. |
| Pausiert | Laufende Überwachung ausgesetzt, Konfiguration erhalten |
| Archiviert | Keine Geräteabfragen, bisherige Produktion bleibt gespeichert |
| Demo | Simulierte Geräte, keine Abfragen der eingetragenen Geräteadressen. Der Mac unter System ist der echte StageWatch-Server. |

Mehrere reale Produktionen können parallel aktiv sein. Vor dem Aktivieren alle Ziele und mögliche Doppelabfragen prüfen. Das Öffnen einer anderen Produktion pausiert die bisherige Überwachung nicht. Die Alarmanzeige eines Browsers bezieht sich auf seine ausgewählte Produktion.

Unter **Produktionen → Neue Produktion** einen Namen und bei Bedarf **Karneval 2027 · 46 Objekte** wählen. Die Vorlage enthält Geräte, Anwendungen und Signalquellen. Viele Einträge benötigen erst eine konkrete Prüfung und Zuordnung. Für weitere Veranstaltungen eine bestehende Produktion [kopieren oder als JSON übertragen](TRANSFER.md). Archivieren erhält den Bestand. Zum Löschen müssen zuerst die Geräte entfernt werden. Die letzte Produktion bleibt bestehen.

Das erste Administratorkonto am Haupt-Mac einrichten. Administratoren konfigurieren die Produktion und sichern Daten. Operatoren können unter anderem Störungen quittieren, Betriebsphasen wechseln und Systemchecks bearbeiten. Die Rolle Anzeige dient dem Beobachten. Für eine dauerhafte Anzeige muss ein berechtigter Bedienplatz erreichbar sein. Vor der Generalprobe die [Anmeldung am iPad](ZUGRIFF.md) und die erneute Anmeldung nach Serverneustart oder Sitzungsablauf prüfen.

## Dashboard lesen

Die vier Karten filtern die Tabelle. **Online** zählt auch aktuelle Befunde **Läuft**, **Modul verbunden** und **Verbunden**. Statuspunkt und Statustext dieser Einträge sind im Dashboard grün. Die Zeile zeigt weiterhin den konkreten Befund. NDI-Quellen zählen bei sichtbarem Bonjour-Namen als online, fehlende Quellen als offline (rot). Beim Swissonic Stage Router mit reiner Ping-Prüfung zählt **Erreichbar** grün zu **Online**. Für andere Geräte reichen Ping und TCP allein dafür nicht aus. Warnungen und Fehler haben Vorrang. **Gesamt** enthält auch unbekannte, veraltete, nicht konfigurierte und gewartete Geräte. Jeder Eintrag wird nur einmal gezählt. Bei aktiver Priorisierung stehen kritische Meldungen vor technischen Fehlern, Warnungen und den übrigen Geräten. Jede Gruppe ist alphabetisch sortiert, etwa Kamera 2 vor Kamera 10. Technische Fehler bleiben auch im Aufbau und Abbau sichtbar. Bei ausgeschalteter Priorisierung ist die gesamte Liste alphabetisch sortiert. Zum Wechseln unter **Produktion → Produktionen** bei der gewünschten Produktion **Öffnen** wählen. Die türkis umrandete Karte mit **Geöffnet** zeigt die Auswahl dieses Fensters. **Aktiv** bezeichnet die laufende Überwachung. Die Überschriften öffnen die Fachansichten. Ein Strich steht für einen fehlenden Befund. Bei der Aufnahme auf Bestätigung, geschätzte Zeit (≈) und Quelle achten. Der Timecode zeigt den gemessenen Stand mit Quelle und Framerate. Empfang und Fortschritt getrennt prüfen.

Wenn kein aktueller Timecode mehr eintrifft, zeigen Dashboard und Timecode-Widget den zuletzt empfangenen Frame mit Quelle und **Letzter Stand**. Bei mehreren Quellen hat ein laufendes Signal Vorrang. Nach dem Ende aller Quellen zählt der jüngste Empfangszeitpunkt. **Signalverlust** bleibt bei erwartetem Signal sichtbar. Der letzte Wert belegt den Empfang, nicht die Ursache des Stopps. Ohne gespeicherten Frame im Empfänger, etwa nach einem Serverneustart, bleibt die Anzeige leer.

Im Standarddashboard steht **Δ** für MTC minus Art-Net in Frames. Während beide laufen, berücksichtigt **Δ ≈** den Zeitunterschied zwischen den Empfängen. Nach dem Stopp beider Quellen vergleicht **Δ** die beiden zuletzt angezeigten Framepositionen direkt, ohne die Laufzeitkorrektur der MIDI-Quarter-Frames. **Δ 0 F** bedeutet gleiche letzte Position. **Δ +1 F** bedeutet MTC einen Frame voraus. Ab einem Frame Abstand wird die Abweichung gelb. Mit dem Mauszeiger über der Zahl sind beide Zeitwerte sichtbar. Gleiche Endstände allein bestätigen keinen gleichzeitigen Stopp. Ohne eindeutiges Paar derselben Gruppe und Bildrate oder bei unzuverlässiger laufender Messung entfällt die Angabe.

Die CPU- und Netzkurven zeigen in aktiven realen Produktionen die Messungen des Server-Mac. Empfang und Versand werden am selben Messzeitpunkt addiert. Die Standardkurven der Demo sind simuliert. **Monitoring → Systemperformance** zeigt den realen Host. Ein Klick auf den farbigen Phasennamen öffnet die Phasenauswahl einschließlich der Wechselvorschau. Die Glocke öffnet Störungen. Das Ereignisprotokoll fasst die jüngsten Phasenwechsel, Prüfläufe und Störungsverläufe zusammen.

Mit dem Layoutsymbol neben **Dashboard** die Layoutleiste einblenden. Als Administrator **Layout bearbeiten** wählen. Nur bei sichtbarem Bearbeitungsrahmen lassen sich Widgets hinzufügen, anordnen, verbreitern oder entfernen. **Als Kopie** dupliziert ein Layout unter einem neuen Namen. **Zurücksetzen** und **Speichern** stellen das Standarddashboard wieder her. Sperre und gespeicherte Definitionen gelten für die gesamte Produktion.

Oben Produktion, Betriebsphase, Uhrzeit und Serververbindung kontrollieren. Für den festen Bildschirm die gewünschten [Widgets und Layouts](WIDGETS.md) speichern und das Layout sperren. Vollbild und Lesbarkeit am Aufstellort prüfen. Bei Verbindungsverlust keine Entscheidungen auf Basis des letzten angezeigten grünen Zustands treffen.

Die Geräteliste lässt sich nach Gewerk, Standort oder Netzwerk gruppieren. Suche und Filter grenzen die Liste ein. Für einen konkreten Befund die Gerätezeile und die letzte Messung öffnen. Die technische Bewertung ist von der Erwartung für die aktuelle Phase getrennt.

| Technische Ebene | Was der Befund belegt |
| --- | --- |
| Netzwerk | Eine passende Antwort auf dem eingerichteten Weg, beispielsweise ICMP |
| Kommunikation | Die geprüfte Protokollverbindung oder ein entsprechender Modulstatus |
| Betrieb | Der vom Adapter tatsächlich unterstützte Gerätezustand |
| Signal | Ein gesonderter Befund über Eingang, Sendefortschritt oder Datenfluss am jeweiligen Messpunkt |

Ein erfolgreicher Ping allein ergibt keinen vollständigen Betriebsnachweis. Ein verbundener Companion und ein ausgewählter Eingang lassen Aufnahme und Bild offen. Bei indirekten Messungen kann der Zeitstempel den Abruf beim Modul bezeichnen. Die jeweilige Anleitung beschreibt die Zeitbasis.

| Kennzeichnung | Bedeutung |
| --- | --- |
| Grün | Funktionsfähig gemäß den unterstützten Prüfungen |
| Gelb | Warnung |
| Rot | Fehler, darunter ein möglicher Ausfall |
| Grau | Unbekannt, veraltet, unvollständig oder ohne konfigurierte Prüfung |
| Blau | Wartungsmodus mit ausgesetzten Prüfungen |

**Nicht erfüllt** bedeutet eine gemessene Abweichung. **Nicht überprüfbar** bedeutet fehlende belastbare Werte für die Regel. **Keine Anforderung** bedeutet, dass in dieser Phase keine wirksame Pflicht besteht. **Folgefehler** verweist auf eine mögliche übergeordnete Ursache. Bei **Veraltet** den Messzeitpunkt, den Adapter und die [Serverdiagnose](DIAGNOSE.md) prüfen.

## Geräte, Netze und Abhängigkeiten

Bei einem DHCP-Wechsel aktualisiert StageWatch in aktiven realen Produktionen eindeutig erkannte lokale IPv4-Verweise automatisch. Unter **Ereignisprotokoll** stehen alte und neue Adresse. Feste Sendeziele am Licht-Mac und den Companion-Lesezugang separat prüfen. [Zuordnung und Grenzen](SYSTEM.md#wechsel-der-lokalen-ipv4-adresse)

1. Alle am Server verfügbaren IPv4-Verbindungen können parallel genutzt werden. Das Betriebssystem wählt die Route zu jedem hinterlegten Ziel. StageWatch liest die aktiven Schnittstellen im normalen Fünf-Sekunden-Takt und verändert keine VLANs, Netzwerkeinstellungen oder Routen.
2. Unter **Geräte → Technische Ansicht → Nach Netzwerk** zeigt StageWatch das spezifischste lokal passende Subnetz. Bei identischen Subnetzen an mehreren Schnittstellen bleibt der Adaptername offen. „Automatische Route“ bedeutet, dass es keine direkte lokale Zuordnung gibt. Eine Gruppierung beweist keine Erreichbarkeit. Frühere Gruppen, VLANs und Netzreferenzen bleiben für Bestandsproduktionen erhalten. Alte Quell-IP-Vorgaben werden für Ping und TCP ignoriert.
3. Über **Gerät hinzufügen** oder die Gerätezeile Namen, Typ, Gewerk, Standort und bei Bedarf die Zieladresse pflegen. Die passende Prüfung auswählen. Bei TCP muss der konkrete freigegebene Dienstport stimmen. Das Gerät zunächst einzeln kontrollieren, dann Abhängigkeiten setzen.
4. **Switch**, **Port am Switch**, **Signalquelle** und weitere Abhängigkeiten nur für bekannte Verbindungen setzen. Als Signalquelle sind Netzwerkstreams und Timecode-Signale wählbar. Zyklen sind unzulässig. Vor dem Entfernen eines Geräts Verweise anderer Geräte und Netzreferenzen lösen.
5. Im Wartungsfall den **Wartungsmodus** für den betroffenen Eintrag aktivieren. Nach den Arbeiten wieder deaktivieren und eine neue Prüfung abwarten. Die Einstellung **Dashboard-Meldungen** steuert die Hervorhebung. Sie ersetzt keine Wartung.
6. Bei einer **aktiven** Produktion wirken gespeicherte Änderungen auf die folgenden Prüfungen. Bei umfangreichem Umbau die Produktion vorher pausieren. Bestehende Überwachung und Alarmfolgen mit den Gewerken abstimmen.

### Integrationen einrichten

| Aufgabe | Einrichtung und Gegenprobe |
| --- | --- |
| Bitfocus Companion | Unter Produktion → Integrationen Server-IPv4 und HTTP-Port eintragen. Das Instanzlabel exakt aus Companion übernehmen. Bei generischen Modulen je Zeile Schlüssel und Variablenname mit Gleichheitszeichen verbinden. Nur nachgewiesene Werte verwenden. |
| Sony und Hisense | Ausschließlich das passende Companion-Modul zuordnen. Bei Sony aktuellen Kamerawert und REC-Rückmeldung prüfen. Beim TV gewünschten Eingang als Name oder ID eintragen und das Bild selbst prüfen. |
| Stream Deck und Docks | Einmalig [Companion-Lesefreigabe](SCHNITTSTELLEN.md) einrichten. StageWatch übernimmt Surfaces und ordnet verbundene Elgato-Decks über die Standortvariable ihrem Dock zu. |
| Show-Timer | Lokalen HTTP-Port auf dem Haupt-Mac eintragen. Displays erscheinen automatisch, auch ohne manuelle Client-ID. StageWatch stellt dem Namen „Show Timer · “ voran. Im Bearbeitungsfeld bleibt der Originalname erhalten. Offline bleibt sichtbar. Im lokalen Standardbetrieb übernimmt StageWatch bestätigte Löschungen automatisch für unveränderte, selbst angelegte Displays ohne Verweise. |
| Haupt-Mac | Unter [System](SYSTEM.md) CPU, Speicher, Datenträger, Prozesse, Netz und Verläufe prüfen. Prozessnamen und Grenzen je Produktion bestätigen. |
| Netgear und Topologie | [M4250 und Topologie](SWITCHES.md) beschreibt das lokale SNMP-Profil, physische Portzuordnung und Sollports. |
| ATEM und Recording | [Recording](RECORDING.md) erläutert M/E-Auswahl, direkte ATEM-Verbindungen und optionalen IP-Import aus Companion, REC-Soll, Restzeiten und Grenzen des ISO-Nachweises. |
| Decoder und NDI | [Signalwege](VIDEO.md) beschreibt Magewell, BirdDog, vorhandene Multiview-Diagnose und manuelle Bildkontrolle. |
| QLab, grandMA3 und Timecode | [Licht und Timecode](SHOW.md) erklärt OSC-Zugriff, lokale Ports, Eingangsauswahl, Konflikte und Messgrenzen. |
| Funk und Mischpult | [Audio](AUDIO.md) beschreibt QLX-D, Batteriefelder, M32R, ausgewählte Kanäle und die Gegenprobe mit den vorhandenen Bedienprogrammen. |

Keine Kennwörter, Tokens oder Community-Strings in Namen, Freitext, Adressfelder oder Variablenzuordnungen schreiben. Bei unklarer Zuordnung die Prüfung zunächst weglassen und die fehlende Bestätigung als manuellen Punkt führen.

## Betriebsphasen wechseln

Im Phasenstreifen stehen Symbol, Name, Dauer und Startzeit. Pfeile wählen benachbarte Phasen in der gespeicherten Reihenfolge. Das Menü öffnet die Vorschau jeder Zielphase. Neue Anforderungen, kritische Blocker und wegfallende Meldungen prüfen. **Wechsel ausdrücklich bestätigen** übernimmt das neue Soll. **Schließen** verwirft den Wechsel. Der Wechsel löst keine Gerätesteuerung aus. Nach einem Neustart bleibt die aktive Phase erhalten.

Unter **Betriebsphasen** Name, Reihenfolge, Symbol, Farbe, Beschreibung, Standardverhalten, Alarmstufe, Ton und Verzögerungen bearbeiten. Änderungen speichern. Den gewünschten Start mit ★ markieren. Erst **Zur Startphase** und die anschließende Bestätigung wechseln den laufenden Betrieb. Vor dem Löschen einer aktiven oder als Start markierten Phase eine andere auswählen. Prüfpunkte neu zuordnen.

| Eingebaute Phase | Orientierung bei unveränderten Regeln |
| --- | --- |
| Aufbau | Geräte weitgehend optional, technische Abweichungen informativ |
| Systemcheck | Verfügbare Verbindungen und Betriebsbereitschaft prüfen |
| Einlass | Aufnahmebereitschaft und vorgesehene Eingänge prüfen |
| Show | Aufzeichnung und verfügbare Signalnachweise fordern |
| Pause | Infrastruktur und Aufzeichnung weiter überwachen, QLXD der Vorlage optional |
| Showende | Ende der Aufnahmen und Abschlusskontrolle prüfen |
| Abbau | Technische Befunde als Information erhalten |

Die Betriebsphase **Pause** kann weiterhin Aufnahmen verlangen. Der Produktionszustand **Pausiert** stoppt die Überwachung. **Timecode-Bedarf** schaltet die bedingte Regel „Timecode bei Bedarf“ für die Produktion ein oder aus. Die Regel benötigt einen unterstützten Zeitcode-Empfänger oder eine geeignete boolesche Modulvariable. Ohne laufenden Zeitcode eine bedingte Anforderung erst dann einschalten, wenn tatsächlich Fortschritt erwartet wird.

## Erwartungen

**Automatisch** kennzeichnet Vorgaben, die StageWatch aus den eingerichteten Prüfungen und dem Standardverhalten der Phase ableitet. Änderungen und neue Geräte gehen sofort ein. „Keine Prüfung“ bedeutet, dass zuerst eine Geräteprüfung eingerichtet werden muss.

- Aufbau und Abbau sind optional. Ab dem Systemcheck prüft StageWatch je nach Gerät beispielsweise Ping, Verbindung, laufenden Mac-Prozess oder NDI-Ankündigung. Eine Ankündigung bestätigt keinen Bildfluss.
- Im Systemcheck und in der Show zählt bei BirdDog und Magewell auch der Signalempfang, bei NDI-Multiview die Signalausgabe.
- Recorder sollen vor der Show bereit sein, in Show und Pause aufnehmen und am Showende gestoppt sein. Die Vorabprüfung für die Show verlangt Bereitschaft.
- Timecode wird bei Bedarf erwartet. Shure QLXD4 ist in der Pause optional.

Über **Erwartungsmatrix** die Matrix öffnen. Spalten sind Phasen. Zeilen nach Gewerk oder Standort gruppieren und über Suche oder Gruppenfilter eingrenzen. Einzelne oder alle sichtbaren Zeilen auswählen. Eine Zelle der Auswahl öffnen. Im Panel zwischen Objekt, Gewerk, Phase und allgemeinen Regeln wählen. Für die Vorabprüfung die entsprechende Option markieren.

Pro Ebene ersetzt eine eigene Liste den geerbten Satz. Objektregeln haben Vorrang vor Gewerks-, Phasen- und allgemeinen Regeln. Fehlt auf einer Ebene eine Vorabregel, gilt dort die Betriebsregel. Ohne eigene Regeln gelten die eingebauten Vorgaben. Gruppenregeln setzen die nötigen Fähigkeiten voraus. Bei Mehrfachauswahl stehen gemeinsame Fähigkeiten zur Verfügung. ★ kennzeichnet Objektregeln. „Keine Vorgabe“ setzt die Liste bewusst leer. „Zurücksetzen“ entfernt die Überschreibung.

Über „Kopieren“ oder „Liste kopieren“ eine Regel oder Liste zwischenspeichern, das Panel schließen, Ziel öffnen und einfügen. Beim Kopieren einer Phase bleiben Ziel-ID und Name erhalten. Für numerische Grenzen Einheiten und fehlende Werte beachten. Ein Akkustand in Balken und eine Prozentangabe sind verschiedene Messwerte. Für ein Gerät mit bestätigtem REC, aber ohne messbare Aufnahmebereitschaft vor der Show eine passende manuelle Kontrollaufgabe vorsehen.

## Systemcheck

1. **Systemcheck** öffnen und die Zielphase wählen. Die aktive Betriebsphase bleibt unverändert. **Vorabprüfung starten** bewertet die jüngsten verfügbaren Messwerte. Für Sony wird vor der Show standardmäßig Bereitschaft und während der Show laufende Aufnahme erwartet.
2. Ergebnisse filtern, Zeitstempel prüfen und bei Bedarf **Abweichungen neu prüfen** wählen. Das verwendet die jüngsten Ergebnisse der regulären Prüfschleife und die gespeicherten Regeln des Laufs. Bereits bestandene Ergebnisse bleiben auf dem vorherigen Stand. Für eine vollständige aktuelle Prüfung einen neuen Lauf starten.
3. Unter **Betriebsphasen → Manuelle Prüfpunkte** Vorlagen mit Beschreibung, Verantwortlichen, Priorität und Zielphasen pflegen. Jeder Lauf erhält eigene offene Punkte. Status und Kommentar pro Punkt bestätigen. Überspringen erfordert eine Begründung. Die Karnevalsvorlage enthält 26 Vorabpunkte für Systemcheck, Einlass und Show sowie einen zusätzlichen Abschlussprüfpunkt.
4. Sobald alle manuellen Punkte bearbeitet sind, den Lauf abschließen. Abschluss dokumentiert den Befund. Offene Abweichungen und die Entscheidung der technischen Leitung gesondert festhalten.
5. Unter **Historie und laufende Checks** abgeschlossene Läufe ansehen, als PDF sichern oder eine neue Prüfung mit den aktuellen Regeln starten. Bei parallelen Änderungen **Neu laden** verwenden. PDF und Kommentare können interne Angaben enthalten.

## Störungen und Übergabe

Bei einer Störung nach der [Alarmanleitung](ALARME.md) vorgehen. Die Quittierung bestätigt die Kenntnisnahme. Technische Fehler bleiben bis zur Erholung sichtbar. Bei einem Phasenwechsel werden bisherige Meldungen mit Vermerk beendet und die Anforderungen neu bewertet. Beendete kritische Meldungen gegebenenfalls im Dialog nachträglich quittieren.

Nach Showende Aufnahmeabschluss, Dateibestand und Datensicherung durch die zuständigen Gewerke bestätigen lassen. Den abschließenden Systemcheck speichern, verbleibende Vorfälle mit Zeit und Ursache dokumentieren und die Produktion nach Ende der Überwachung pausieren oder archivieren. Eine [Datenbanksicherung](SICHERUNG.md) anlegen, prüfen und getrennt vom Haupt-Mac aufbewahren. Vor einem Update Wiederherstellung und lokale Zugangsdaten einplanen.

## Automatisch einrichten

Am Server-Mac als Administrator **Produktion → Geräte → Automatisch einrichten** öffnen. Bei einer aktiven realen Produktion außerhalb der Show startet **Automatische Einrichtung starten** den Abgleich. Der Lauf ist manuell ausgelöst und speichert eindeutige Treffer direkt in StageWatch. Bei neuen Clients erneut ausführen. Die Ergebnisgruppen lassen sich aufklappen. „Keine Netzwerkantwort“ zeigt aktuelle Netzwerkfehler aus der laufenden Überwachung. Diese Geräte wechseln bei Erholung wieder in ihre ursprüngliche Gruppe. Ein Klick öffnet den Geräteeintrag.

- Bei gespeicherten Serverdaten übernimmt StageWatch neue Displays alle 15 Sekunden außerhalb der Show. Bei aktiver Integration verschwinden unzugeordnete Vorlagen für iPad 1–3 und Apple TV aus der Geräteliste. Eine fehlende Meldung in einer gültigen Liste gilt als offline. Bei einem Serverfehler steht der Prüfungsfehler im Vordergrund. Die Statusüberwachung läuft auch während der Show. Stream Decks benötigen die [Companion-Lesefreigabe](SCHNITTSTELLEN.md). Keine Zugangsdaten ins Geräteformular eingeben.
- Bei beiden ATEMs vor der ersten Nutzung die IPv4-Adresse eintragen oder über **Automatische Einrichtung starten** aus Companion übernehmen. Dafür braucht der unter **Companion-Surfaces** gespeicherte Lesetoken auch Lesezugriff auf Verbindungen. Nach dem Import überwacht StageWatch beide Mischer direkt über UDP 9910. Je Mischer einen freien Clientplatz einplanen.
- Eindeutige generische ATEM- und BirdDog-Module der Vorlage ohne eigene Variablen oder Optionen erhalten die passende Spezialprüfung. BirdDog bleibt dabei auf Companion beschränkt. Keine direkten Sony- oder Hisense-Abfragen.
- Bekannte Show-Anwendungen des Haupt-MacBooks können die Prüfung Mac-Prozess erhalten. Sie erkennt einen laufenden Prozess, keine funktionierende Ausgabe. Der Swissonic Stage Router und nummerierte Elgato Network Docks erhalten bei eindeutiger privater Adresse in einem lokal angeschlossenen Netz eine Ping-Prüfung. Das Netz wird nicht durchsucht.
- Ein Eintrag mit Prüfung ist kein Betriebsnachweis. Das Ergebnis ist eine Momentaufnahme. Den Live-Status und fehlende Werte in der Geräteliste prüfen. Bei unklarer Zuordnung die Geräteanzeige und Verkabelung heranziehen. Die Einrichtung schaltet keine Produktion aktiv und verändert keine Phasen.

## Netzsuche und Teilbefunde

Unter **Produktion → Geräte → Automatisch einrichten** prüft der einmalige Abgleich auch die aktiven IPv4-Netze des Server-Macs. Mit **Netzsuche jede Minute** sucht StageWatch zusätzlich im Hintergrund, solange die gewählte reale Produktion aktiv und außerhalb der Show ist. Die Einstellung gilt nur für diese Produktion. Abschalten beendet die Suche, vorhandene Zuordnungen bleiben bestehen. Die bereits gespeicherten Prüfungen laufen nach den bisherigen Regeln weiter.

Der Mac liest seinen lokalen ARP-Zwischenspeicher und fragt über Bonjour nach angekündigten HTTP-, HTTPS-, Blackmagic- und Shure-Diensten. Keine Adressbereiche oder Ports werden durchprobiert. Die Zahl der Nachbareinträge ist kein Geräte- oder Online-Zähler. Unbekannte, stumme oder über Router angeschlossene Geräte müssen gegebenenfalls manuell eingerichtet werden.

- Bei Netzwerkgeräten und Rechnern mit leerer IP kann StageWatch einen eindeutig passenden Bonjour-Gerätenamen oder Hostnamen zuordnen. Nummern bleiben relevant. Vorhandene Adressen ohne MAC-Bindung, eigene Adapter, Geräte in Wartung und indirekte Companion-Ziele bleiben geschützt.
- **Erster Kontakt**. Die minütliche Netzsuche speichert eine fehlende MAC lokal, wenn IP und MAC eindeutig sind und die passende Direktprüfung höchstens 30 Sekunden alt ist. Bei Magewell genügt ohne hinterlegten Zugang auch die API-Antwort „Anmeldung erforderlich“. Der Decoder gilt dadurch noch nicht als betriebsbereit. Bei reinen Erreichbarkeitsprüfungen reicht ein erfolgreicher Ping oder TCP-Verbindungsaufbau. Bestehende IP-Profile für SNMPv3 und Magewell wechseln nur nach erfolgreicher Kommunikation mit dem passenden Adapter zur MAC-Bindung. Eine manuell geleerte Bindung bleibt von der Automatik ausgenommen. Für USB-Geräte, virtuelle Quellen und reine Companion-Zuordnungen wird keine MAC abgeleitet.
- Alternativ im Gerät unter **Meldungen, Wartung und weitere Optionen → MAC-Adresse für die Netzsuche** die am Gerät bestätigte MAC-Adresse eintragen. Sie hat Vorrang. Bei widersprüchlichen Treffern wird nichts übernommen. Die MAC-Adresse bleibt in der lokalen Datenbank und ihren Sicherungen, der Produktionsexport enthält sie nicht.
- Neue Treffer erhalten eine Ping-Prüfung. Bei aktiver Netzsuche prüft StageWatch etwa jede Minute außerhalb der Show die lokale Nachbartabelle. Eine gebundene MAC kann eine bestehende Adresse bei Ping, TCP, M4250, Magewell, BirdDog, Netzwerk-Docks und unterstützten Audiogeräten aktualisieren. Nur eine eindeutige, freie IP wird übernommen. Bis der Mac die neue Adresse kennt und alte Einträge abgelaufen sind, bleibt die bisherige IP eingestellt. Prüfungen bleiben erhalten. SNMPv3 und Magewell behalten MAC-gebundene Zugänge beim IP-Wechsel. Vor der Nutzung muss die lokale Nachbartabelle genau diese IP und MAC eindeutig bestätigen. Ohne hinterlegte MAC bleibt der Zugang IP-gebunden. Vor manuellem Hinterlegen der MAC alte IP-Profile entfernen und anschließend neu speichern. MAC-Adressen sind im lokalen Netz nachahmbar. Die Portanzeige folgt eindeutigen Switch-Meldungen auch ohne IP-Wechsel. Manuell festgelegte Ports bleiben erhalten. Namen und MAC-Adressen sind Zuordnungshilfen und kein Identitätsnachweis. Die Automatik nur in vertrauenswürdigen Techniknetzen einschalten.
- Grüne Angaben **Modul verbunden** und **Verbunden** zeigen eine aktuelle Kommunikationsbestätigung, auch bei beiden ATEM-Modellen. Warnungen und Fehler haben Vorrang. Die Verbindungsanzeige und die türkis dargestellten Einzelmessungen **Läuft** und **Erreichbar** sind Teilbefunde. Sie zählen nicht als bestätigter Gesamtbetrieb. **Keine Ping-Antwort** kann auch eine gesperrte ICMP-Antwort oder veraltete Zieladresse bedeuten.

### Stream Decks und Network Docks

Elgato Network Docks erhalten beim Import eine freie Nummer und erscheinen als Netzwerkgeräte. StageWatch ergänzt die IP-Adresse für Ping, wenn Companion eine eindeutige private Adresse in einem direkt angeschlossenen Netz meldet. Bei aktivierter Netzwerkerkennung kann StageWatch anschließend die MAC-Adresse lernen. Eine eindeutige Switch-Beobachtung ordnet das Dock dem Port zu. Bei unveränderten automatischen Importen bleibt die Geräte-ID auch bei der Umstellung einer bisherigen Companion-Oberfläche erhalten. Manuelle Änderungen bleiben geschützt.

In der lokalen Mac-App als Administrator unter **Produktion → Integrationen → Companion und Show-Timer konfigurieren** die Adresse speichern. Bei aktiver Produktion außerhalb der Show **Companion-Surfaces** öffnen. Einen ausschließlich leseberechtigten Token eingeben und **Jetzt synchronisieren** wählen. Das funktioniert unabhängig vom allgemeinen Speichern. Bei leerem Feld wird der gespeicherte Zugang getestet. Für eine andere Adresse die Freigabe erneut hinterlegen. Nicht über ein fremdes Netzwerk verwenden, die Verbindung zu Companion nutzt HTTP. Die installierte App speichert ihn unter `~/Library/Application Support/StageWatch-Credentials/` außerhalb der StageWatch-Sicherungen. Die Datei enthält Klartext und ist über macOS-Dateirechte geschützt (Ordner 0700, Datei 0600). Programme unter demselben Benutzerkonto können sie lesen. Ein neuer erfolgreich getesteter Key ersetzt den alten. **Lokalen Key entfernen** gilt für alle Produktionen derselben Adresse und desselben Ports. Vor einem Adresswechsel bei Bedarf entfernen. Die Freigabe in Companion bleibt bestehen.

Die aktive reale Produktion gleicht bei hinterlegtem Lesetoken alle 30 Sekunden alle Companion-Surfaces über ihre ID ab. Während der Show oder bei unbekannter Phase pausieren Bestandsänderungen. Die laufende Statusprüfung bleibt davon unabhängig. Neue Surfaces erscheinen automatisch, auch wenn sie offline sind. Erst wenn die ID in zwei erfolgreichen periodischen Abrufen fehlt, entfernt StageWatch eine selbst angelegte, unveränderte Surface ohne Verweise. Vorlagen, manuelle Geräte und bearbeitete Einträge bleiben erhalten. Die Verwaltung gilt pro Produktion und Companion-Adresse und wird beim Produktionsexport nicht übertragen. Eine nur in StageWatch gelöschte Surface kann beim nächsten Abruf wieder erscheinen. Auch Network Docks, ScreenDecks und unbekannte Typen werden übernommen. Die Zuordnung erfolgt nach ID, unabhängig vom Modell.

Die Zuordnung berücksichtigt Namen und Modelle. Bei Mehrdeutigkeit oder schon belegter ID bleibt die bisherige Zuordnung erhalten. Im Geräteeditor **Surfaces laden** wählen und das passende Gerät auswählen. Die letzten Zeichen der ID unterscheiden gleich benannte Geräte. Ein Dock ohne eigene Prüfung bleibt **Nicht konfiguriert**. Der Verbindungsstatus des Stream Decks erscheint nur beim Deck. Eine eigene Dock-Surface bestätigt die Verbindung zu Companion. Die Surface-Liste belegt keinen physischen Signalweg zwischen Dock und Deck. Die direkte Ping-Prüfung bleibt optional und unabhängig.


### Dock-Abhängigkeiten

Bei **Jetzt synchronisieren** und alle 30 Sekunden außerhalb der Show prüft StageWatch die Standorte verbundener Elgato-Surfaces. Eine gemeinsame eindeutige IP-Adresse von Deck und Dock ersetzt die bisherige Dock-Abhängigkeit. Bei `Local` entfernt StageWatch die Dock-Abhängigkeit. Das kann auch manuell gesetzte Dock-Zuordnungen korrigieren. Andere Abhängigkeiten bleiben erhalten. Offline, bei Mehrdeutigkeit oder fehlender Standortfreigabe bleibt die bisherige Zuordnung bestehen.

Wenn ein Gerät noch verwendet wird, nennt die Löschmeldung die betroffenen Geräte und Netzwerke. Eine Abhängigkeit bearbeitest du beim angegebenen Gerät unter **Meldungen, Wartung und weitere Optionen → Abhängigkeiten**.

## Magewell-Zugänge

Als lokaler Administrator unter Produktion → Integrationen → Magewell · Zugangsdaten pro direkt geprüftem Decoder Benutzername und Passwort eintragen. Die IP vorher im Gerät prüfen. Speichern ist auch offline möglich. Erst die nächste aktive Abfrage zeigt im Gerät, ob der Zugang funktioniert. Bei abgelehnter Anmeldung beide Felder erneut ausfüllen und speichern. Vor Änderung der MAC oder Gerätelöschung den Zugang entfernen.

Nur in einem vertrauenswürdigen Netz einsetzen. Der vom Hersteller verlangte MD5-Wert ist wie ein Passwort nutzbar und wird über HTTP übertragen. Die Desktop-App speichert ihn mit dem Benutzernamen in einer privaten Datei außerhalb der Produktionsdaten. Möglichst ein Konto mit minimalen Rechten verwenden.

### QLab-Passcode für den lokalen Mac

1. Im QLab-Workspace unter **Workspace Settings → Network → OSC Access** einen eigenen vierstelligen Passcode für StageWatch anlegen. Nur **View** einschalten. **Edit**, **Control** und bestehende Freigaben unverändert lassen, für den neuen Code keine Steuer- oder Bearbeitungsrechte vergeben.
2. In StageWatch als lokaler Administrator unter **Geräteverwaltung → QLab → QLab 5 · OSC über TCP** die Prüfung **QLab OSC** mit `127.0.0.1` und dem QLab-Port (üblicherweise 53000) speichern. Bei mehreren offenen Workspaces den eindeutigen Namen oder die ID eintragen. Das Gerät muss in der aktiven realen Produktion außerhalb der Wartung sein.
3. Das gespeicherte Gerät öffnen, den angezeigten Workspace prüfen und bei Bedarf **Status aktualisieren** wählen. Vier Ziffern eingeben und **Passcode speichern** drücken. Diese Schaltfläche speichert sofort und unabhängig vom Geräteformular. Unter **Licht und Timecode** nach der nächsten Prüfung die Cue-Daten kontrollieren.
4. Bei ausdrücklicher Ablehnung den Code und das View-Recht prüfen. Bei unbestätigter Anmeldung nach dem Update den vorhandenen View-Code einmal neu speichern. In beiden Fällen pausieren automatische Anmeldeversuche bis zur erneuten Eingabe. Bei Wechsel des Workspaces die neue Zuordnung prüfen. **Passcode entfernen** löscht die lokale Zuordnung. Vor Änderung von Port oder Workspace-Vorgabe den bisherigen Code entfernen.

Die Desktop-App speichert den Code separat im privaten Zugangsdatenordner des Benutzers (Dateirechte 0600, unverschlüsselt). Er fehlt in Projekt, Export und Datenbanksicherung. Beim Start aus dem Quellcode bleibt er nur bis zum Serverneustart erhalten. Für entfernte QLab-Rechner steht die Passcode-Funktion wegen unverschlüsselter OSC-Übertragung nicht zur Verfügung.
